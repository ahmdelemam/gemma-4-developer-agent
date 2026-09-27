#!/usr/bin/env python3
"""Start vLLM + swegemma eval on Colab. Refuses Mac/CPU. Do not Kaggle-submit from here.

Mirrors the Kaggle scorer where it matters: budgets come from the submission's
eval_config.yaml, ADK compaction/cache use the scorer's values, and vLLM starts with
enable_thinking=True (the submission's include_thoughts decides per request).

Every finished task is written as one JSON bundle (trace, raw LLM calls, patch, test
output, gold patch) under <run dir>/tasks/ for the local debug page. Run dirs are
/content/results/runs/<RUN_ID> and, when RUNS_DIR is set (Drive), RUNS_DIR/<RUN_ID>.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import platform
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path("/content") if Path("/content/agent/agent.yaml").is_file() else Path(__file__).resolve().parents[1]
TEXT_LIMIT = 30_000


def write_progress(results: Path, payload: dict) -> None:
    results.mkdir(parents=True, exist_ok=True)
    path = results / "progress.json"
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())


def write_json(path: Path, payload: object) -> None:
    """Write via a temp file so a Drive sync never picks up a half-written file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_text(json.dumps(payload, indent=1, default=str), encoding="utf-8")
    os.replace(tmp, path)


def tool_count(result: object) -> int:
    raw = getattr(result, "tool_calls", None)
    if isinstance(raw, int) and not isinstance(raw, bool):
        return raw
    if isinstance(raw, (list, tuple)):
        return len(raw)
    return 0


def tail(text: str, limit: int = TEXT_LIMIT) -> str:
    text = text or ""
    return text if len(text) <= limit else f"[... {len(text) - limit} chars cut ...]\n" + text[-limit:]


def fetch_weights(handle: str) -> str:
    import kagglehub

    cache = Path.home() / ".cache" / "kagglehub" / "models" / "google" / "gemma-4"
    last: Exception | None = None
    for attempt in (1, 2):
        try:
            return kagglehub.model_download(handle)
        except Exception as exc:
            last = exc
            text = str(exc).lower()
            if attempt == 2 or ("checksum" not in text and "md5" not in text):
                raise
            if cache.exists():
                shutil.rmtree(cache)
            print("checksum mismatch, retrying weight download", flush=True)
    raise last if last else RuntimeError("weight download failed")


def load_eval_budget(sub: Path) -> dict:
    """Same four keys the Kaggle scorer reads from eval_config.yaml."""
    import yaml

    path = sub / "eval_config.yaml"
    data = yaml.safe_load(path.read_text()) if path.is_file() else {}
    ev = (data or {}).get("evaluation") or {}
    return {k: ev.get(k) for k in ("timeout_seconds", "max_tool_calls", "max_time_minutes", "max_turns")}


def config_snapshot(sub: Path) -> dict[str, str]:
    files = {}
    for p in sorted(sub.rglob("*")):
        if p.is_file() and p.suffix in (".yaml", ".yml", ".md", ".txt", ".py", ".json") and "variants" not in p.parts:
            try:
                files[p.relative_to(sub).as_posix()] = p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                files[p.relative_to(sub).as_posix()] = "<binary>"
    return files


class RawCapture:
    """LiteLLM callback that keeps every request/response the agent sends to vLLM.

    Messages are stored as a delta against the previous call (the unchanged prefix is
    kept by count) because every call repeats the whole history.
    """

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.calls: list[dict] = []
        self._last_messages: list = []
        self._last_tools: object = None

    def take(self) -> list[dict]:
        with self.lock:
            calls, self.calls = self.calls, []
            self._last_messages = []
            self._last_tools = None
            return calls

    @staticmethod
    def _plain(obj: object) -> object:
        try:
            return json.loads(json.dumps(obj, default=lambda o: getattr(o, "model_dump", lambda: str(o))()))
        except Exception:
            return str(obj)

    def record(self, kwargs: dict, response: object, start: object, end: object, error: str = "") -> None:
        messages = self._plain(kwargs.get("messages") or [])
        params = dict(kwargs.get("optional_params") or {})
        tools = self._plain(params.pop("tools", None))
        params = self._plain({k: v for k, v in params.items() if k != "api_key"})
        resp = None
        if response is not None:
            dump = getattr(response, "model_dump", None)
            resp = self._plain(dump() if callable(dump) else response)
        try:
            latency = round((end - start).total_seconds(), 3)
        except Exception:
            latency = None
        with self.lock:
            keep = 0
            for a, b in zip(self._last_messages, messages):
                if a != b:
                    break
                keep += 1
            entry = {
                "i": len(self.calls),
                "t_start": str(start),
                "latency_s": latency,
                "keep": keep,
                "append": messages[keep:],
                "n_messages": len(messages),
                "params": params,
                "response": resp,
                "error": error,
            }
            if tools != self._last_tools:
                entry["tools"] = tools
                self._last_tools = tools
            self._last_messages = messages
            self.calls.append(entry)


def install_raw_capture() -> RawCapture:
    import litellm
    from litellm.integrations.custom_logger import CustomLogger

    cap = RawCapture()

    class _Logger(CustomLogger):
        async def async_log_success_event(self, kwargs, response_obj, start_time, end_time):
            cap.record(kwargs, response_obj, start_time, end_time)

        async def async_log_failure_event(self, kwargs, response_obj, start_time, end_time):
            cap.record(kwargs, response_obj, start_time, end_time, error=str(kwargs.get("exception", ""))[:2000])

    litellm.callbacks = list(getattr(litellm, "callbacks", None) or []) + [_Logger()]
    return cap


def kaggle_context_configs() -> tuple[object | None, object | None]:
    """Compaction and context-cache values from the Kaggle scoring script (HARNESS_README 7.2)."""
    compaction = cache = None
    try:
        from google.adk.apps.app import EventsCompactionConfig

        wanted = {"compaction_interval": 5, "overlap_size": 2, "token_threshold": 14336, "event_retention_size": 5}
        fields = getattr(EventsCompactionConfig, "model_fields", None) or {}
        dropped = [k for k in wanted if fields and k not in fields]
        if dropped:
            print(f"WARNING: EventsCompactionConfig has no {dropped}", flush=True)
        compaction = EventsCompactionConfig(**{k: v for k, v in wanted.items() if k not in dropped})
    except Exception as exc:
        print(f"WARNING: compaction config unavailable: {exc}", flush=True)
    try:
        from google.adk.agents.context_cache_config import ContextCacheConfig

        cache = ContextCacheConfig(min_tokens=2048, ttl_seconds=1800, cache_intervals=10)
    except Exception as exc:
        print(f"WARNING: context cache config unavailable: {exc}", flush=True)
    return compaction, cache


def main() -> int:
    os.environ["LD_LIBRARY_PATH"] = "/usr/lib64-nvidia:" + os.environ.get("LD_LIBRARY_PATH", "")
    try:
        from dotenv import load_dotenv

        load_dotenv(ROOT / ".env", override=False)
    except ImportError:
        pass
    os.environ.setdefault("DATA_DIR", str(ROOT / "data"))
    os.environ.setdefault("SUBMISSION_DIR", str(ROOT / "agent"))
    os.environ.setdefault(
        "EVAL_TASK_IDS",
        "fastapi_15589,fastapi_15280,requests_7505,requests_7309,rich_4070,httpx_3672,rich_3675",
    )
    if shutil.which("nvidia-smi") is None:
        print("NO_CUDA: Colab L4/A100 only. ADC login first, then colab --auth=adc new -s gemma-eval --gpu L4")
        return 2

    sys.path.insert(0, str(ROOT / "src"))
    os.chdir(ROOT)

    data = Path(os.environ.get("DATA_DIR", str(ROOT / "data")))
    sub = Path(os.environ.get("SUBMISSION_DIR", str(ROOT / "agent")))
    results = Path(os.environ.get("RESULTS_DIR", "/content/results"))
    if sub.is_dir():
        for p in sub.rglob("._*"):
            try:
                p.unlink(missing_ok=True)
            except Exception:
                pass
    raw_ids = [x.strip() for x in os.environ.get("EVAL_TASK_IDS", "").split(",") if x.strip()]
    if not raw_ids or raw_ids == ["ALL"]:
        tasks_file = data / "tasks.jsonl"
        if tasks_file.is_file():
            ids = [json.loads(line)["instance_id"] for line in tasks_file.read_text().splitlines() if line.strip()]
        else:
            ids = ["fastapi_15589", "fastapi_15280", "requests_7505", "requests_7309", "rich_4070", "httpx_3672", "rich_3675"]
    else:
        ids = raw_ids
    progress = {
        "phase": "starting_vllm",
        "index": 0,
        "total": len(ids),
        "instance_id": "",
        "resolved_so_far": 0,
        "tasks": [],
        "resolution": "",
        "message": "loading",
        "run_id": os.environ.get("RUN_ID", ""),
    }
    write_progress(results, progress)
    probe = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True)
    if probe.returncode != 0:
        message = (probe.stderr or probe.stdout or "nvidia-smi failed").strip()[:500]
        progress.update(phase="error", message=message)
        write_progress(results, progress)
        print("NO_CUDA:", message)
        return 2

    try:
        handle = os.environ.get("GEMMA_KAGGLEHUB", "google/gemma-4/other/gemma-4-31b-it-qat-w4a16-ct")
        weights = os.environ.get("GEMMA_WEIGHTS", "")
        if not weights or not Path(weights).exists():
            progress["message"] = "downloading weights"
            write_progress(results, progress)
            weights = fetch_weights(handle)
            print("downloaded", weights)
        return _eval(data, sub, results, ids, progress, str(weights), probe.stdout.strip())
    except Exception as exc:
        import traceback

        traceback.print_exc()
        progress["phase"] = "error"
        progress["message"] = str(exc)[:500]
        write_progress(results, progress)
        print("EVAL_ERROR", progress["message"])
        return 1


def _eval(data: Path, sub: Path, results: Path, ids: list[str], progress: dict, weights: str, gpu_line: str) -> int:
    import asyncio

    import torch
    from adk_submission import VllmConfig, VllmServer
    from swegemma.config import EvalConfig, build_submission_limits
    from swegemma.evaluate import Evaluator
    from swegemma.models import load_tasks

    run_id = os.environ.get("RUN_ID") or dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    progress["run_id"] = run_id
    run_dirs = [results / "runs" / run_id]
    if os.environ.get("RUNS_DIR"):
        run_dirs.append(Path(os.environ["RUNS_DIR"]) / run_id)
    work = results / "work" / run_id  # swegemma's own artifacts (traces/, logs/, patches/)

    gpus = torch.cuda.device_count() if torch.cuda.is_available() else 1
    tp = 4 if gpus >= 4 else (2 if gpus >= 2 else 1)
    mem_gb = 0.0
    if torch.cuda.is_available():
        mem_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)
    # Host scoring is 4x L4 / 32k. One 22GB L4 OOMs 31B QAT. A100 40GB fits 32k with one sequence.
    if gpus >= 4:
        default_len, extra = "32768", []
    elif mem_gb >= 35:
        default_len, extra = "32768", ["--max-num-seqs", "1", "--limit-mm-per-prompt", '{"image":0}']
    else:
        default_len, extra = "4096", [
            "--enforce-eager", "--max-num-seqs", "1", "--limit-mm-per-prompt", '{"image":0}'
        ]
    max_len = int(os.environ.get("MAX_MODEL_LEN", default_len))
    gpu_mem = float(os.environ.get("GPU_MEMORY_UTILIZATION", "0.80"))
    print(f"gpus={gpus} tp={tp} mem_gb={mem_gb:.1f} max_model_len={max_len} gpu_mem={gpu_mem}")

    cfg = VllmConfig(
        model=str(weights),
        port=8000,
        host="127.0.0.1",
        tool_call_parser="gemma4",
        reasoning_parser="gemma4",
        # Kaggle's default. The submission's include_thoughts overrides it per request.
        default_chat_template_kwargs={"enable_thinking": True},
        max_model_len=max_len,
        gpu_memory_utilization=gpu_mem,
        extra_args=extra,
        enable_auto_tool_choice=True,
        enable_lora=False,
        tensor_parallel_size=tp,
        startup_timeout=60 * 20,
    )
    import socket
    _sock = socket.socket()
    _running = False
    try:
        _sock.connect(("127.0.0.1", 8000))
        _running = True
        _sock.close()
    except Exception:
        pass

    server = VllmServer(cfg, adapter_manifest=None)
    if not _running:
        progress["message"] = "starting vllm"
        write_progress(results, progress)
        server.start()
    else:
        print("vLLM already running on port 8000; connecting to existing instance", flush=True)
    progress["message"] = "vllm_ready"
    write_progress(results, progress)
    models = server.create_model_registry(
        aliases=["gemma-4-31b-it-qat-w4a16-ct"],
        model_prefix="openai/",
        api_key="EMPTY",
    )
    limits, gen = build_submission_limits()
    rows = {}
    for line in (data / "tasks.jsonl").read_text().splitlines():
        if line.strip():
            row = json.loads(line)
            rows[row["instance_id"]] = row
    tasks = [t for t in load_tasks(data / "tasks.jsonl") if t.instance_id in ids]
    if not tasks:
        progress.update(phase="error", message="no matching tasks")
        write_progress(results, progress)
        try:
            server.stop()
        except Exception:
            pass
        return 1

    budget = load_eval_budget(sub)
    compaction, cache = kaggle_context_configs()
    eval_cfg = EvalConfig(
        tasks_path=data / "tasks.jsonl",
        snapshots_dir=data / "snapshots",
        results_dir=work,
        submission_dir=sub,
        models=models,
        sandbox="subprocess",
        timeout_seconds=budget["timeout_seconds"],
        max_time_minutes=budget["max_time_minutes"],
        max_tool_calls=budget["max_tool_calls"],
        max_turns=budget["max_turns"],
        limits=limits,
        generation_constraints=gen,
        graph_dir=str(data / "graphs"),
        embeddings_dir=str(data / "embeddings"),
        wheels_dir=data / "wheels",
        verbose=True,
        task_ids=ids,
        enable_sandbox_testing=True,
        context_cache_config=cache,
        events_compaction_config=compaction,
    )

    # The subprocess sandbox does not put src/ layouts on PYTHONPATH the way Kaggle's
    # Docker editable install does. This corrects the local sandbox, not the agent.
    import swegemma.sandbox.subprocess as sw_sub
    _orig_build_env = sw_sub.build_sanitized_env

    def _patched_build_sanitized_env(*, work_dir, tmp_dir, extra_env=None):
        env = _orig_build_env(work_dir=work_dir, tmp_dir=tmp_dir, extra_env=extra_env)
        src_dir = Path(work_dir) / "src"
        if src_dir.is_dir():
            curr = env.get("PYTHONPATH", "")
            if str(src_dir) not in curr:
                env["PYTHONPATH"] = f"{src_dir}:{curr}" if curr else str(src_dir)
        return env

    sw_sub.build_sanitized_env = _patched_build_sanitized_env

    capture = install_raw_capture()
    versions = {}
    for mod in ("vllm", "swegemma", "adk_submission", "google.adk", "litellm", "torch"):
        try:
            versions[mod] = getattr(__import__(mod, fromlist=["__version__"]), "__version__", "?")
        except Exception:
            versions[mod] = "missing"
    manifest = {
        "run_id": run_id,
        "description": os.environ.get("RUN_DESC", ""),
        "label": os.environ.get("RUN_LABEL", ""),
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "status": "running",
        "task_ids": [t.instance_id for t in tasks],
        "budget": budget,
        "compaction": {"interval": 5, "overlap": 2, "token_threshold": 14336, "retention": 5} if compaction else None,
        "env": {
            "gpu": gpu_line,
            "max_model_len": max_len,
            "tp": tp,
            "python": platform.python_version(),
            "versions": versions,
            "sandbox": "subprocess",
        },
        "config": config_snapshot(sub),
        "results": [],
    }
    for d in run_dirs:
        write_json(d / "manifest.json", manifest)

    ev = Evaluator(eval_cfg)
    resolved = 0
    detailed_report = []
    for i, task in enumerate(tasks, 1):
        print(f"[{i}/{len(tasks)}] {task.instance_id}", flush=True)
        progress.update(
            phase="task",
            index=i,
            total=len(tasks),
            instance_id=task.instance_id,
            resolved_so_far=resolved,
            message="",
        )
        write_progress(results, progress)
        capture.take()
        t0 = time.time()
        crash = ""
        try:
            result = asyncio.run(ev.evaluate_task(task=task, task_index=i, total_tasks=len(tasks)))
        except Exception:
            import traceback

            result, crash = None, traceback.format_exc()
            print(crash, flush=True)
        wall = round(time.time() - t0, 1)
        ok = bool(getattr(result, "resolved", False))
        resolved += int(ok)
        patch = getattr(result, "agent_patch", "") or ""
        error_msg = (getattr(result, "error", "") or "") + (f"\nRUNNER CRASH\n{crash}" if crash else "")
        test_out = getattr(result, "test_output", "") or ""
        exit_code = getattr(result, "test_exit_code", -1)
        calls = tool_count(result)

        trace_path = Path(getattr(result, "trace_json_path", None) or work / "traces" / f"trace_{task.instance_id}.json")
        try:
            trace_data = json.loads(trace_path.read_text())
            try:
                from adk_eval_core.tracing.trace import SessionTrace

                trace_data = SessionTrace.from_dict(trace_data).to_dict(format="legacy")
            except Exception as exc:
                print(f"  trace kept as ATIF: {exc}", flush=True)
        except Exception as exc:
            trace_data = {"entries": [{"type": "error", "content": f"trace unavailable: {exc}"}]}
        log_path = work / "logs" / f"{task.instance_id}.log"
        agent_log = tail(log_path.read_text(errors="replace"), 60_000) if log_path.is_file() else ""

        row = rows.get(task.instance_id, {})
        summary = {
            "instance_id": task.instance_id,
            "repo": task.repo,
            "resolved": ok,
            "tool_calls": calls,
            "llm_calls": getattr(result, "total_llm_calls", None),
            "patch_length": len(patch),
            "wall_seconds": wall,
            "duration_seconds": getattr(result, "duration_seconds", None),
            "exit_code": exit_code,
            "error": error_msg[:300] if error_msg else None,
        }
        bundle = {
            "run_id": run_id,
            "summary": summary,
            "task": {
                "problem_statement": row.get("problem_statement", task.problem_statement),
                "gold_patch": row.get("patch", ""),
                "test_patch": row.get("test_patch", ""),
                "created_at": row.get("created_at", ""),
            },
            "result": {
                "agent_patch": patch,
                "error": error_msg,
                "test_exit_code": exit_code,
                "test_output": tail(test_out),
            },
            "trace": trace_data,
            "llm_calls": capture.take(),
            "agent_log": agent_log,
        }
        manifest["results"].append(summary)
        for d in run_dirs:
            write_json(d / "tasks" / f"{task.instance_id}.json", bundle)
            write_json(d / "manifest.json", manifest)

        progress["tasks"].append({k: summary[k] for k in ("instance_id", "resolved", "tool_calls", "patch_length", "error")})
        progress["resolved_so_far"] = resolved
        write_progress(results, progress)
        detailed_report.append({**summary, "patch": patch, "test_output": test_out})
        with (results / "eval_report.json").open("w", encoding="utf-8") as f:
            json.dump(detailed_report, f, indent=2)

        print(f"  resolved={ok} tools={calls} patch={len(patch)} wall={wall}s", flush=True)
        if not ok and error_msg:
            print(f"  failure_reason: {error_msg[:300]}", flush=True)

    resolution = f"{resolved}/{len(tasks)}"
    progress.update(
        phase="done",
        index=len(tasks),
        total=len(tasks),
        instance_id="",
        resolved_so_far=resolved,
        resolution=resolution,
        message="",
    )
    write_progress(results, progress)
    manifest.update(
        status="done",
        resolution=resolution,
        finished_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    )
    for d in run_dirs:
        write_json(d / "manifest.json", manifest)
    n = max(len(tasks), 1)
    print(f"RESOLUTION {resolution} ({resolved / n:.2%})  beat_0.13={resolved / n > 0.13}")
    if os.environ.get("KEEP_VLLM_ALIVE", "1") != "1":
        try:
            server.stop()
        except Exception:
            pass
    return 0 if tasks else 1


if __name__ == "__main__":
    raise SystemExit(main())
