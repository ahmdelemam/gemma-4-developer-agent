"""Modal app for SWE-Gym self-distillation (deployed and driven by `python scripts/modal.py`).

One `distill` call = one session on one GPU: vLLM serves Gemma 4 31B QAT, N worker processes run
attempts in parallel through the competition harness (swegemma + our agent/), and every task runs
in its own Modal Sandbox built from SWE-Gym's per-task image. Everything a session produces is on
the `distilled-data` volume and committed as it lands, so a preempted, crashed or relaunched
session continues where it stopped:

    /data/<run_id>/manifest.json        run settings + one summary row per finished attempt
    /data/<run_id>/progress.json        live counters, spend estimate (read by `modal.py status`)
    /data/<run_id>/results.jsonl        one line per finished job (the resume ledger)
    /data/<run_id>/tasks/<id>.a<k>.json attempt bundle (run_eval.py format + "distill" block)
    /data/gold/<id>.json                gold-patch check per task, shared by all runs
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import sys
import tarfile
import time
from pathlib import Path

import modal

HERE = Path(__file__).resolve().parent
if modal.is_local():
    sys.path.insert(0, str(HERE.parent))  # src/, so `distill` is importable for add_local_python_source
    RUN_EVAL_DIR = HERE.parents[1] / "scripts"
else:
    RUN_EVAL_DIR = Path("/root")
sys.path.insert(0, str(RUN_EVAL_DIR))
import run_eval as RE  # noqa: E402  (pins, RawCapture, write_json: shared with the Colab runner)

APP_NAME = "gemma-distill"
# Mount points as POSIX strings: decorators run on the (Windows) laptop, where str(Path("/data")) is "\data".
DATA_MNT, WEIGHTS_MNT = "/data", "/weights"
DATA = Path(DATA_MNT)  # container-side use only
WEIGHTS = Path(WEIGHTS_MNT)
GEMMA_HANDLE = "google/gemma-4/other/gemma-4-31b-it-qat-w4a16-ct"
# GPU type is fixed at deploy time (modal.py launch --gpu sets DISTILL_GPU before deploying).
GPU = os.environ.get("DISTILL_GPU", "H100")
# $/h, modal.com/pricing (2026-10). Used only for the spend estimate in progress.json.
GPU_PRICE = {"H100": 3.95, "H200": 4.54, "A100-80GB": 2.50, "A100-40GB": 2.10, "L40S": 1.95, "B200": 6.25}

app = modal.App(APP_NAME)
data_vol = modal.Volume.from_name("distilled-data", create_if_missing=True)
weights_vol = modal.Volume.from_name("gemma-weights", create_if_missing=True)
kaggle = modal.Secret.from_name("kaggle")


def _install_commands() -> list[str]:
    """Image build: the scorer's pinned wheels from the Kaggle wheelhouse, as run_eval._install_packages."""
    import shlex

    # No backslashes: Modal's build-command parser rejects escape sequences like \".
    pins = " ".join(shlex.quote(p) for p in RE.PINNED)
    assert '"' not in RE.PINS_OK and "\\" not in RE.PINS_OK
    return [
        f"python -c 'import kagglehub; print(kagglehub.dataset_download(\"{RE.WHEELHOUSE}\"))' | tail -n1 > /wh.txt",
        f"pip install -q --find-links $(cat /wh.txt) {pins}",
        f"pip install -q --find-links $(cat /wh.txt) {shlex.quote(RE.INSTRUMENTATOR)}",
        "pip install -q --force-reinstall protobuf==6.33.6 'mcp>=2,<3'",
        f'python -c "{RE.PINS_OK}"',
    ]


# CUDA devel base like Colab's VM: vLLM/flashinfer may JIT-compile kernels.
image = (
    modal.Image.from_registry("nvidia/cuda:12.8.0-devel-ubuntu22.04", add_python="3.12")
    .apt_install("git", "procps")
    .pip_install("kagglehub", "pyarrow", "pyyaml", "huggingface_hub", "uv")
    .run_commands(*_install_commands(), secrets=[kaggle])
    .env({"PYTHONUNBUFFERED": "1", "KAGGLEHUB_CACHE": WEIGHTS_MNT + "/kagglehub", "TOKENIZERS_PARALLELISM": "false"})
    .add_local_file(RUN_EVAL_DIR / "run_eval.py", "/root/run_eval.py")
    .add_local_python_source("distill")
)
light = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("kagglehub", "pyarrow", "pyyaml", "huggingface_hub")
    .env({"KAGGLEHUB_CACHE": WEIGHTS_MNT + "/kagglehub"})
    .add_local_file(RUN_EVAL_DIR / "run_eval.py", "/root/run_eval.py")
    .add_local_python_source("distill")
)


def _kaggle_env() -> None:
    token = os.environ.get("KAGGLE_API_TOKEN", "")
    if token:
        Path("/root/.kaggle").mkdir(parents=True, exist_ok=True)
        Path("/root/.kaggle/access_token").write_text(token)


def _weights_path() -> str:
    """Download the QAT weights into the weights volume once; later sessions reuse them."""
    _kaggle_env()
    marker = WEIGHTS / "path.txt"
    if marker.is_file() and Path(marker.read_text().strip()).is_dir():
        return marker.read_text().strip()
    import kagglehub

    path = kagglehub.model_download(GEMMA_HANDLE)
    marker.write_text(path)
    weights_vol.commit()
    return path


@app.function(image=light, volumes={WEIGHTS_MNT: weights_vol, DATA_MNT: data_vol}, secrets=[kaggle],
              timeout=3 * 3600, cpu=2, memory=4096)
def prefetch() -> dict:
    """CPU-only setup: weights (~20 GB) and the SWE-Gym parquet, so no GPU time is spent downloading."""
    path = _weights_path()
    pq = _parquet()
    return {"weights": path, "parquet": str(pq)}


def _parquet() -> Path:
    from huggingface_hub import hf_hub_download

    from distill import swegym

    dst = DATA / "swegym" / "train.parquet"
    if not dst.is_file():
        tmp = hf_hub_download(swegym.DATASET, swegym.PARQUET, repo_type="dataset")
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(Path(tmp).read_bytes())
        data_vol.commit()
    return dst


# Repos whose prep-1 attempts stay valid: their version does not come from git tags and grader v2
# parsed their pytest output (pydantic's pytest-pretty and hydra's pytest-snail broke it).
PREP1_VALID_REPOS = {"getmoto/moto", "python/mypy", "conan-io/conan"}


def _load_ledger(run_dir: Path) -> dict[tuple[str, int], dict]:
    """Jobs that need no re-run. Not counted as done: gold failures (re-checked by the worker under
    the current grader, cheap when still failing) and attempts made with an older workspace prep."""
    from distill.sandbox import PREP_VERSION

    hangs = _hang_windows(run_dir)
    done = {}
    led = run_dir / "results.jsonl"
    if led.is_file():
        for line in led.read_text().splitlines():
            try:
                r = json.loads(line)
            except Exception:
                continue
            key = (r["instance_id"], int(r["attempt"]))
            is_done = r.get("status") == "done"
            stale = is_done and int(r.get("prep") or 1) < PREP_VERSION and r.get("repo") not in PREP1_VALID_REPOS
            # The model never answered (dead vLLM engine) or the attempt overlapped a recorded hang:
            # what it shows is the server's failure, not the model's behaviour.
            hung = is_done and (not r.get("llm_calls") or _overlaps(_attempt_window(r, run_dir), hangs))
            if r.get("status") == "gold_fail" or stale or hung:
                done.pop(key, None)
            else:
                done[key] = r
    return done


def _ts(s: object) -> float | None:
    try:
        d = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None
    return (d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)).timestamp()


def _hang_windows(run_dir: Path) -> list[tuple[float, float]]:
    """[start, end] of every vLLM hang recorded by the watchdog or by launch --hang-since."""
    out = []
    p = run_dir / "vllm_hangs.jsonl"
    for line in (p.read_text().splitlines() if p.is_file() else []):
        try:
            h = json.loads(line)
        except Exception:
            continue
        a, b = _ts(h.get("start")), _ts(h.get("end"))
        if a and b:
            out.append((a, b))
    return out


def _attempt_window(r: dict, run_dir: Path) -> tuple[float, float] | None:
    """When an attempt ran: its own timestamps, else (rows written before they existed) the bundle's
    first model call plus wall_seconds. File mtimes are not used: copies get the copy time."""
    a, b = _ts(r.get("started_at")), _ts(r.get("finished_at"))
    if a and b:
        return a, b
    bf = run_dir / "tasks" / f"{r['instance_id']}.a{r['attempt']}.json"
    try:
        bundle = json.loads(bf.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    calls = bundle.get("llm_calls") or []
    start = _ts(str(calls[0].get("t_start")).replace(" ", "T")) if calls else None
    if start is None:
        return None
    return start, start + float((bundle.get("summary") or {}).get("wall_seconds") or 0)


def _overlaps(w: tuple[float, float] | None, hangs: list[tuple[float, float]]) -> bool:
    return bool(w) and any(w[0] < b and a < w[1] for a, b in hangs)


def _watchdog(server, run_dir: Path, stall_s: int = 180) -> None:
    """vLLM 0.19.1 sometimes hangs under this load (seen on 5 of 8 B200 sessions, 2026-10-02): the engine
    stops without an error while the API server keeps accepting requests that never return. Watch the
    generated-token counter; if requests are running and it has not moved for stall_s, record the hang
    window, save the vLLM log, kill this app's sandboxes and exit. Modal retries the function, which
    resumes from the ledger and re-runs the attempts that overlapped the hang."""
    import re
    import threading
    import urllib.request

    def metrics() -> tuple[float, float] | None:
        try:
            text = urllib.request.urlopen("http://127.0.0.1:8000/metrics", timeout=10).read().decode()
        except Exception:
            return None
        def total(name: str) -> float:
            return sum(float(v) for v in re.findall(rf"^{name}(?:{{[^}}]*}})?\s+([0-9.eE+-]+)$", text, re.M))
        return total("vllm:num_requests_running"), total("vllm:generation_tokens_total")

    def loop() -> None:
        last_tokens, last_move = None, time.time()
        while True:
            time.sleep(20)
            m = metrics()
            now = time.time()
            if m is not None and (last_tokens is None or m[1] != last_tokens):
                last_tokens, last_move = (m[1] if m else last_tokens), now
                continue
            idle = m is not None and m[0] == 0  # nothing to generate: not a hang
            if idle:
                last_move = now
                continue
            if now - last_move < stall_s:
                continue
            start = dt.datetime.fromtimestamp(last_move - 60, dt.timezone.utc).isoformat(timespec="seconds")
            end = dt.datetime.fromtimestamp(now + 120, dt.timezone.utc).isoformat(timespec="seconds")
            print(f"WATCHDOG: vLLM stalled since {start} (metrics {'unreachable' if m is None else m}); restarting session",
                  flush=True)
            with (run_dir / "vllm_hangs.jsonl").open("a", encoding="utf-8") as f:
                f.write(json.dumps({"start": start, "end": end, "detected": "watchdog",
                                    "running": None if m is None else m[0]}) + "\n")
            try:
                tag = start.replace(":", "")
                (run_dir / f"vllm_hang_{tag}.log").write_bytes(Path(server.log_path).read_bytes()[-2_000_000:])
            except OSError:
                pass
            try:
                data_vol.commit()
            except Exception:
                pass
            try:  # sandboxes would otherwise idle (billed) until their 1 h lifetime
                for sb in modal.Sandbox.list(app_id=modal.App.lookup(APP_NAME).app_id):
                    sb.terminate()
            except Exception as exc:
                print(f"WATCHDOG: sandbox cleanup failed: {exc}", flush=True)
            os._exit(75)

    threading.Thread(target=loop, daemon=True, name="vllm-watchdog").start()


def _drive(opts: dict, agent_tgz: bytes, *, gpu: str | None) -> dict:
    """Run every (task, attempt) of this session not already in the ledger."""
    from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
    import multiprocessing as mp

    from distill import swegym, worker

    run_id = opts["run_id"]
    run_dir = DATA / run_id
    (run_dir / "tasks").mkdir(parents=True, exist_ok=True)
    (DATA / "gold").mkdir(parents=True, exist_ok=True)
    agent_dir = Path("/tmp/agent")
    with tarfile.open(fileobj=io.BytesIO(agent_tgz)) as tar:
        tar.extractall("/tmp", filter="data")
    pq = _parquet()
    rows = swegym.load_rows(pq)
    ids = swegym.select_tasks(rows, shard=opts.get("shard", ""), task_ids=opts.get("task_ids"),
                              limit=opts.get("limit", 0), seed=opts.get("seed", 0))
    gold_only = bool(opts.get("gold_only"))
    attempts = [0] if gold_only else list(range(1, int(opts["attempts"]) + 1))
    # A hang before the watchdog existed: re-run what overlapped it. Recorded once, so relaunching the
    # same command later does not also discard the good attempts made after this launch.
    known = (run_dir / "vllm_hangs.jsonl").read_text() if (run_dir / "vllm_hangs.jsonl").is_file() else ""
    if opts.get("hang_since") and json.dumps(opts["hang_since"]) not in known:
        with (run_dir / "vllm_hangs.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({"start": opts["hang_since"], "detected": "launch --hang-since",
                                "end": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}) + "\n")
    ledger = _load_ledger(run_dir)
    # Round-robin over attempts: if credits run out, every task has its first attempts.
    jobs = [(iid, k) for k in attempts for iid in ids if (iid, k) not in ledger]

    budget = RE.load_eval_budget(agent_dir)
    if opts.get("time_minutes"):
        budget["max_time_minutes"] = opts["time_minutes"]
    prev = {}
    if (run_dir / "progress.json").is_file():
        prev = json.loads((run_dir / "progress.json").read_text())
    spent_before = float(prev.get("spent_usd", 0.0))
    # Measured on acc1 (2026-10-02): driver + task sandboxes add ~$0.57/h + ~$0.05/h per agent on top of
    # the GPU. The estimate covers all three so --budget-usd caps the whole bill, not just the GPU.
    price = GPU_PRICE.get(gpu or "", 0.0) + (0.57 + 0.05 * int(opts.get("concurrency") or 0) if gpu else 0.3)
    max_usd = float(opts.get("budget_usd") or 0)

    manifest_path = run_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else {
        "run_id": run_id, "description": opts.get("desc", ""), "label": "swegym-distill",
        "mode": "gold" if gold_only else "distill",
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "results": [],
    }
    manifest.update(status="running", task_ids=ids, budget=budget, config=RE.config_snapshot(agent_dir),
                    distill={k: v for k, v in opts.items() if k != "task_ids"}, gpu=gpu)
    RE.write_json(manifest_path, manifest)

    weights = ""
    server = None
    if not gold_only:
        weights = _weights_path()
        server = _start_vllm(weights, opts["concurrency"])
        _watchdog(server, run_dir)
    settings = {
        "run_id": run_id, "run_dir": str(run_dir), "gold_dir": str(DATA / "gold"), "parquet": str(pq),
        "agent_dir": str(agent_dir), "weights": weights, "budget": budget, "hints": bool(opts.get("hints", True)),
        "gold_check": bool(opts.get("gold_check", True)), "gold_only": gold_only, "app_name": APP_NAME,
        "registry_secret": opts.get("registry_secret", ""), "run_eval_dir": str(RUN_EVAL_DIR),
        "command_timeout": int(budget.get("timeout_seconds") or 300),
    }

    t_start = time.time()
    counts = dict(prev.get("counts") or {})
    resolved = int(prev.get("resolved", 0))
    last_commit = 0.0

    def spent() -> float:
        return spent_before + price * (time.time() - t_start) / 3600

    def save(phase: str, force: bool = False) -> None:
        nonlocal last_commit
        hours = (time.time() - t_start) / 3600
        finished = sum(v for k, v in counts.items() if k == "done") - int((prev.get("counts") or {}).get("done", 0))
        RE.write_json(run_dir / "progress.json", {
            "run_id": run_id, "phase": phase, "gpu": gpu, "jobs_total": len(jobs) + len(ledger),
            "jobs_left": len(pending) + len(running), "running": len(running), "counts": counts,
            "resolved": resolved, "spent_usd": round(spent(), 3), "budget_usd": max_usd,
            "session_hours": round(hours, 3), "attempts_per_hour": round(finished / hours, 1) if hours > 0.05 else None,
            "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        })
        if force or time.time() - last_commit > 20:
            if server is not None:  # vLLM's own log (prefix-cache hit rate, KV usage, throughput)
                try:
                    (run_dir / "vllm.log").write_bytes(Path(server.log_path).read_bytes()[-2_000_000:])
                except OSError:
                    pass
            data_vol.commit()
            last_commit = time.time()

    pending = list(jobs)
    running: dict = {}
    retries: dict[tuple[str, int], int] = {}
    ctx = mp.get_context("spawn")
    workers = max(1, int(opts["concurrency"]))
    print(f"run {run_id}: {len(ids)} tasks, {len(jobs)} jobs to do ({len(ledger)} already done), "
          f"{workers} workers, gpu={gpu}", flush=True)
    save("running", force=True)
    with ProcessPoolExecutor(workers, mp_context=ctx, initializer=worker.init, initargs=(settings,),
                             max_tasks_per_child=25) as pool:
        while pending or running:
            stop = max_usd and spent() >= max_usd
            while pending and len(running) < workers and not stop:
                job = pending.pop(0)
                running[pool.submit(worker.run_job, *job)] = job
            if not running:
                break
            done, _ = wait(list(running), timeout=60, return_when=FIRST_COMPLETED)
            for fut in done:
                job = running.pop(fut)
                try:
                    res = fut.result()
                except Exception as exc:  # a worker process died
                    res = {"instance_id": job[0], "attempt": job[1], "status": "infra_error", "error": str(exc)[:500]}
                status = res.get("status")
                if status == "infra_error":
                    with (run_dir / "infra.jsonl").open("a", encoding="utf-8") as f:
                        f.write(json.dumps({**res, "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")},
                                           default=str) + "\n")
                    retries[job] = retries.get(job, 0) + 1
                    if retries[job] <= 2:
                        pending.append(job)
                    print(f"infra error {job} (try {retries[job]}): {str(res.get('error'))[-300:]}", flush=True)
                    counts["infra_error"] = counts.get("infra_error", 0) + 1
                    continue
                counts[status] = counts.get(status, 0) + 1
                if status == "gold_fail":  # drop this task's other attempts
                    pending = [j for j in pending if j[0] != job[0]]
                if status == "done":
                    resolved += int(bool(res.get("resolved")))
                    manifest["results"].append({k: res.get(k) for k in (
                        "instance_id", "attempt", "repo", "resolved", "tool_calls", "llm_calls", "patch_length",
                        "duration_seconds", "error", "hints_used")})
                    RE.write_json(manifest_path, manifest)
                with (run_dir / "results.jsonl").open("a", encoding="utf-8") as f:
                    f.write(json.dumps(res, default=str) + "\n")
                print(f"{status} {job[0]} a{job[1]} resolved={res.get('resolved')} "
                      f"tools={res.get('tool_calls')} spent=${spent():.2f}", flush=True)
            save("running")
            if stop and not running:
                print(f"budget ${max_usd} reached; stopping with {len(pending)} jobs left", flush=True)
                break

    phase = "budget" if pending else "done"
    manifest.update(status=phase, finished_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    RE.write_json(manifest_path, manifest)
    save(phase, force=True)
    if server is not None:
        try:
            server.stop()
        except Exception:
            pass
    return {"run_id": run_id, "phase": phase, "counts": counts, "spent_usd": round(spent(), 2)}


def _start_vllm(weights: str, concurrency: int):
    from adk_submission import VllmConfig, VllmServer

    cfg = VllmConfig(
        model=weights, port=8000, host="127.0.0.1", tool_call_parser="gemma4", reasoning_parser="gemma4",
        default_chat_template_kwargs={"enable_thinking": True}, max_model_len=32768,
        gpu_memory_utilization=0.92, enable_auto_tool_choice=True, enable_lora=False, tensor_parallel_size=1,
        # Each agent call resends its whole history (~15k tokens): prefix caching is what keeps prefill
        # cheap, and prompt-token details put cached_tokens in every response so the hit rate is measured.
        extra_args=["--max-num-seqs", str(max(8, concurrency + 8)), "--limit-mm-per-prompt", '{"image":0}',
                    "--enable-prefix-caching", "--enable-prompt-tokens-details"],
        startup_timeout=60 * 20,
    )
    server = VllmServer(cfg, adapter_manifest=None)
    server.start()
    return server


@app.function(image=image, gpu=GPU, cpu=4, memory=49152, timeout=24 * 3600, secrets=[kaggle],
              volumes={DATA_MNT: data_vol, WEIGHTS_MNT: weights_vol},
              retries=modal.Retries(max_retries=10, initial_delay=30.0))
def distill(opts: dict, agent_tgz: bytes) -> dict:
    """GPU session. Retries (and Modal's preemption restarts) resume from the ledger."""
    _kaggle_env()
    data_vol.reload()
    # The GPU comes from the launcher: GPU above is only right at deploy time (DISTILL_GPU is not set here).
    return _drive(opts, agent_tgz, gpu=opts.get("gpu") or GPU)


@app.function(image=image, cpu=4, memory=16384, timeout=24 * 3600, volumes={DATA_MNT: data_vol},
              retries=modal.Retries(max_retries=10, initial_delay=30.0))
def gold(opts: dict, agent_tgz: bytes) -> dict:
    """CPU only: grade every selected task's reference patch to check the images and the grader."""
    data_vol.reload()
    return _drive({**opts, "gold_only": True}, agent_tgz, gpu=None)
