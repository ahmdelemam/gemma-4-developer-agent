#!/usr/bin/env python3
"""Start vLLM + swegemma eval on Colab. Refuses Mac/CPU. Do not Kaggle-submit from here."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path("/content") if Path("/content/agent/agent.yaml").is_file() else Path(__file__).resolve().parents[1]


def write_progress(results: Path, payload: dict) -> None:
    results.mkdir(parents=True, exist_ok=True)
    path = results / "progress.json"
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())


def tool_count(result: object) -> int:
    raw = getattr(result, "tool_calls", None)
    if isinstance(raw, int) and not isinstance(raw, bool):
        return raw
    if isinstance(raw, (list, tuple)):
        return len(raw)
    return 0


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
    raw_ids = [x for x in os.environ.get("EVAL_TASK_IDS", "").split(",") if x.strip()]
    if not raw_ids or raw_ids == ["ALL"]:
        tasks_file = data / "tasks.jsonl"
        if tasks_file.is_file():
            import json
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
            weights = fetch_weights(handle)
            print("downloaded", weights)
        return _eval(data, sub, results, ids, progress, str(weights))
    except Exception as exc:
        progress["phase"] = "error"
        progress["message"] = str(exc)[:500]
        write_progress(results, progress)
        print("EVAL_ERROR", progress["message"])
        return 1


def _eval(data: Path, sub: Path, results: Path, ids: list[str], progress: dict, weights: str) -> int:
    import torch
    from adk_submission import VllmConfig, VllmServer
    from swegemma.config import EvalConfig, build_submission_limits
    from swegemma.evaluate import Evaluator
    from swegemma.models import load_tasks

    gpus = torch.cuda.device_count() if torch.cuda.is_available() else 1
    tp = 4 if gpus >= 4 else (2 if gpus >= 2 else 1)
    mem_gb = 0.0
    if torch.cuda.is_available():
        mem_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)
    # Host scoring is 4x L4 / 32k. One 22GB L4 OOMs 31B QAT. A100 40GB needs a shorter ctx.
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
        default_chat_template_kwargs={"enable_thinking": False},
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
    tasks = [t for t in load_tasks(data / "tasks.jsonl") if t.instance_id in ids]
    if not tasks:
        progress.update(phase="error", message="no matching tasks")
        write_progress(results, progress)
        try:
            server.stop()
        except Exception:
            pass
        return 1
    eval_cfg = EvalConfig(
        tasks_path=data / "tasks.jsonl",
        snapshots_dir=data / "snapshots",
        results_dir=results,
        submission_dir=sub,
        models=models,
        sandbox="subprocess",
        timeout_seconds=300,
        max_time_minutes=5.0,
        max_tool_calls=40,
        max_turns=45,
        limits=limits,
        generation_constraints=gen,
        graph_dir=str(data / "graphs"),
        embeddings_dir=str(data / "embeddings"),
        wheels_dir=data / "wheels",
        verbose=True,
        task_ids=ids,
        enable_sandbox_testing=True,
    )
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

    try:
        import swegemma.tools.workspace as sw_ws
        _orig_read_file = sw_ws.read_file

        def _safe_read_file(ctx, filepath, start_line=None, end_line=None):
            if start_line is not None:
                try:
                    start_line = int(start_line)
                except Exception:
                    start_line = None
            if end_line is not None:
                try:
                    end_line = int(end_line)
                except Exception:
                    end_line = None
            return _orig_read_file(ctx, filepath, start_line=start_line, end_line=end_line)

        sw_ws.read_file = _safe_read_file
    except Exception as e:
        print(f"Warning: could not patch read_file: {e}")

    ev = Evaluator(eval_cfg)
    resolved = 0
    import asyncio

    detailed_report = []

    for i, task in enumerate(tasks, 1):
        print(f"[{i}/{len(tasks)}] {task.instance_id}")
        progress.update(
            phase="task",
            index=i,
            total=len(tasks),
            instance_id=task.instance_id,
            resolved_so_far=resolved,
            message="",
        )
        write_progress(results, progress)
        result = asyncio.run(ev.evaluate_task(task=task, task_index=i, total_tasks=len(tasks)))
        ok = bool(getattr(result, "resolved", False))
        resolved += int(ok)
        patch = getattr(result, "agent_patch", "") or ""
        error_msg = getattr(result, "error", "") or ""
        test_out = getattr(result, "test_output", "") or ""
        exit_code = getattr(result, "test_exit_code", -1)
        calls = tool_count(result)
        
        progress_entry = {
            "instance_id": task.instance_id,
            "resolved": ok,
            "tool_calls": calls,
            "patch_length": len(patch),
            "error": error_msg[:200] if error_msg else None,
        }
        progress["tasks"].append(progress_entry)
        progress["resolved_so_far"] = resolved
        write_progress(results, progress)
        
        detailed_entry = {
            "instance_id": task.instance_id,
            "resolved": ok,
            "tool_calls": calls,
            "patch_length": len(patch),
            "patch": patch,
            "error": error_msg,
            "test_output": test_out,
            "exit_code": exit_code,
        }
        detailed_report.append(detailed_entry)
        report_path = results / "eval_report.json"
        with report_path.open("w", encoding="utf-8") as f:
            json.dump(detailed_report, f, indent=2)

        print(f"  resolved={ok} tools={calls} patch={len(patch)}")
        if not ok and error_msg:
            print(f"  failure_reason: {error_msg[:300]}")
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
