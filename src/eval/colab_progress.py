"""Download Colab eval progress and keep a local run list."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REMOTE_PROGRESS = "/content/results/progress.json"
REMOTE_LOG = "/content/results/bootstrap.log"
LOCAL_LOG_NAME = "bootstrap.log"
SESSION = "gemma-eval"
ENV_TTL_SECONDS = 20
_SESSION_LINE = re.compile(
    r"^\[(?P<name>[^\]]+)\]\s+(?P<endpoint>\S+)\s+\|\s+"
    r"Hardware:\s*(?P<hardware>[^|]+?)\s*\|\s*"
    r"Shape:\s*(?P<shape>[^|]+?)\s*\|\s*"
    r"Variant:\s*(?P<variant>[^|]+?)\s*"
    r"(?:\|\s*Status:\s*(?P<status>.+))?$"
)
_env_cache: dict = {"at": 0.0, "session": "", "env": None}


def scores_dir(root: Path | None = None) -> Path:
    override = os.environ.get("COLAB_SCORES_DIR", "")
    if override:
        return Path(override)
    return (root or ROOT) / "experiments" / "scores"


def colab_bin(root: Path | None = None) -> str:
    found = shutil.which("colab")
    if found:
        return found
    local = (root or ROOT) / ".venv" / "bin" / "colab"
    if local.is_file():
        return str(local)
    raise FileNotFoundError("colab CLI not found")


def colab_auth(root: Path | None = None) -> str:
    """COLAB_AUTH wins; else adc when gcloud ADC exists (Mac setup), else the CLI's oauth2 login."""
    del root
    forced = os.environ.get("COLAB_AUTH", "").strip()
    if forced:
        return forced
    adc = [Path.home() / ".config" / "gcloud" / "application_default_credentials.json"]
    if os.environ.get("APPDATA"):
        adc.append(Path(os.environ["APPDATA"]) / "gcloud" / "application_default_credentials.json")
    return "adc" if any(p.is_file() for p in adc) else "oauth2"


def format_line(progress: dict) -> str:
    phase = str(progress.get("phase") or "unknown")
    if phase == "task":
        return (
            f"task {progress.get('index')}/{progress.get('total')} "
            f"{progress.get('instance_id')} resolved_so_far={progress.get('resolved_so_far')}"
        )
    if phase == "done":
        return f"RESOLUTION {progress.get('resolution') or ''}".rstrip()
    if phase == "error":
        return f"error {progress.get('message') or 'error'}"
    if phase == "starting_vllm":
        line = f"starting_vllm 0/{progress.get('total')}"
        message = str(progress.get("message") or "").strip()
        return f"{line} {message}".strip()
    return phase


def score_percent(progress: dict) -> float:
    total = int(progress.get("total") or 0)
    resolved = int(progress.get("resolved_so_far") or 0)
    resolution = str(progress.get("resolution") or "")
    if "/" in resolution:
        left, right = resolution.split("/", 1)
        try:
            resolved, total = int(left), int(right)
        except ValueError:
            pass
    if total <= 0:
        return 0.0
    return round(100.0 * resolved / total, 1)


def _with_llm_calls(tasks: list, runs: Path, run_id: str) -> list:
    """Fill model-call counts missing from older progress.json rows from the run's manifest."""
    if not run_id or all(isinstance(t, dict) and "llm_calls" in t for t in tasks):
        return tasks
    manifest = _read_json(runs / run_id / "manifest.json") or {}
    calls = {r.get("instance_id"): r.get("llm_calls") for r in manifest.get("results") or [] if isinstance(r, dict)}
    return [{**t, "llm_calls": calls.get(t.get("instance_id"))} if isinstance(t, dict) and "llm_calls" not in t else t for t in tasks]


def list_runs(scores: Path) -> list[dict]:
    if not scores.is_dir():
        return []
    runs = []
    for path in sorted((p for p in scores.iterdir() if p.is_dir()), reverse=True):
        if path.name == "latest":
            continue
        prog = path / "progress.json"
        if not prog.is_file():
            continue
        try:
            data = json.loads(prog.read_text())
        except json.JSONDecodeError:
            continue
        runs.append(
            {
                "id": path.name,
                "run_id": data.get("run_id") or "",
                "resolution": data.get("resolution") or "",
                "phase": data.get("phase") or "",
                "resolved_so_far": data.get("resolved_so_far", 0),
                "total": data.get("total", 0),
                "message": data.get("message") or "",
                "score": score_percent(data),
                "tasks": _with_llm_calls(data.get("tasks") or [], scores.parent / "runs", data.get("run_id") or ""),
            }
        )
    return runs


def _read_json(path: Path) -> dict | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def archive_if_done(progress: dict, scores: Path) -> Path | None:
    if progress.get("phase") not in ("done", "error"):
        return None
    digest = hashlib.sha256(
        json.dumps(progress, sort_keys=True).encode()
    ).hexdigest()[:16]
    latest = scores / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    marker = latest / ".archived"
    if marker.is_file() and marker.read_text().strip() == digest:
        return None
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    dest = scores / stamp
    if dest.exists():
        dest = scores / f"{stamp}-{digest[:8]}"
    dest.mkdir(parents=True)
    (dest / "progress.json").write_text(json.dumps(progress, indent=2) + "\n")
    saved_log = scores / "latest" / LOCAL_LOG_NAME
    if saved_log.is_file():
        shutil.copy2(saved_log, dest / LOCAL_LOG_NAME)
    marker.write_text(digest + "\n")
    return dest


def _run_colab(args: list[str], root: Path | None = None, timeout: float = 25) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            [colab_bin(root), f"--auth={colab_auth(root)}", *args],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return 1, "timed out"
    text = ((proc.stdout or "") + (proc.stderr or "")).strip()
    return proc.returncode, text


def _parse_session_lines(text: str) -> list[dict]:
    found = []
    for raw in text.splitlines():
        match = _SESSION_LINE.match(raw.strip())
        if not match:
            continue
        row = {key: (match.group(key) or "").strip() for key in ("name", "endpoint", "hardware", "shape", "variant", "status")}
        found.append(row)
    return found


def _parse_usage(text: str) -> dict:
    usage = {"balance": "", "rate": "", "assignments": ""}
    for raw in text.splitlines():
        if ":" not in raw:
            continue
        key, value = raw.split(":", 1)
        label = key.strip().lower()
        if label == "current balance":
            usage["balance"] = value.strip()
        elif label == "usage rate":
            usage["rate"] = value.strip()
        elif label == "active assignments":
            usage["assignments"] = value.strip()
    return usage


def environment(session: str, root: Path | None = None) -> dict:
    now = time.time()
    if (
        _env_cache["env"] is not None
        and _env_cache["session"] == session
        and now - float(_env_cache["at"]) < ENV_TTL_SECONDS
    ):
        return _env_cache["env"]
    errors = []
    status_code, status_text = _run_colab(["status", "-s", session], root)
    sessions_code, sessions_text = _run_colab(["sessions"], root)
    usage_code, usage_text = _run_colab(["usage"], root)
    if status_code != 0:
        errors.append(status_text or "status failed")
    if sessions_code != 0:
        errors.append(sessions_text or "sessions failed")
    if usage_code != 0:
        errors.append(usage_text or "usage failed")
    status_rows = _parse_session_lines(status_text)
    current = status_rows[0] if status_rows else {}
    sessions = _parse_session_lines(sessions_text)
    usage = _parse_usage(usage_text)
    env = {
        "session": session,
        "endpoint": current.get("endpoint", ""),
        "hardware": current.get("hardware", ""),
        "shape": current.get("shape", ""),
        "variant": current.get("variant", ""),
        "runtime_status": current.get("status", ""),
        "balance": usage["balance"],
        "rate": usage["rate"],
        "assignments": usage["assignments"],
        "sessions": sessions,
        "error": " | ".join(item for item in errors if item),
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    _env_cache["at"] = now
    _env_cache["session"] = session
    _env_cache["env"] = env
    return env


_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def clean_log(text: str, limit: int = 40) -> str:
    """Drop ANSI codes and keep one line for a run of download-bar updates."""
    text = _ANSI.sub("", text).replace("\r", "\n")
    kept: list[str] = []
    progress = ""
    for raw in text.splitlines():
        line = " ".join(raw.split())
        if not line:
            continue
        if "%|" in line or "MB/s" in line or line.startswith("Downloading"):
            progress = line
            continue
        if progress:
            kept.append(progress)
            progress = ""
        kept.append(line)
    if progress:
        kept.append(progress)
    return "\n".join(kept[-limit:])


def local_log_path(scores: Path) -> Path:
    return scores / "latest" / LOCAL_LOG_NAME


def _tail_text(path: Path, nbytes: int = 200000) -> str:
    with path.open("rb") as handle:
        handle.seek(0, os.SEEK_END)
        size = handle.tell()
        handle.seek(max(0, size - nbytes))
        return handle.read().decode("utf-8", errors="replace")


def _read_saved_log(path: Path) -> str:
    if not path.is_file():
        return ""
    return clean_log(_tail_text(path))


def fetch_log(session: str, scores: Path, root: Path | None = None, lines: int = 100) -> tuple[str, str]:
    """Refresh the local bootstrap log. A missing VM file must not erase the saved copy."""
    del lines
    local = local_log_path(scores)
    local.parent.mkdir(parents=True, exist_ok=True)
    tmp = local.with_suffix(".part")
    cmd = [colab_bin(root), f"--auth={colab_auth(root)}", "download", "-s", session, REMOTE_LOG, str(tmp)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
    except subprocess.TimeoutExpired:
        tmp.unlink(missing_ok=True)
        saved = _read_saved_log(local)
        note = "log download timed out"
        return saved, note if saved else note
    except Exception as exc:
        tmp.unlink(missing_ok=True)
        saved = _read_saved_log(local)
        return saved, str(exc)[:240]
    if proc.returncode == 0 and tmp.is_file() and tmp.stat().st_size > 0:
        raw = _tail_text(tmp)
        local.write_text(raw, encoding="utf-8")
        tmp.unlink(missing_ok=True)
        return clean_log(raw), ""
    tmp.unlink(missing_ok=True)
    err = re.sub(r"https://\S+", "https://colab", (proc.stderr or proc.stdout or "download failed")).strip()
    saved = _read_saved_log(local)
    if saved and "not found" in err.lower():
        return saved, f"VM file missing. Showing {local}"
    if saved:
        return saved, err[:240]
    return "", err[:500]


def download_progress(scores: Path, session: str, root: Path | None = None) -> tuple[dict | None, str]:
    latest = scores / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    tmp = latest / f".progress.{os.getpid()}.part"
    remote = os.environ.get("COLAB_REMOTE_PROGRESS", REMOTE_PROGRESS)
    cmd = [colab_bin(root), f"--auth={colab_auth(root)}", "download", "-s", session, remote, str(tmp)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    except subprocess.TimeoutExpired:
        tmp.unlink(missing_ok=True)
        return None, "colab download timed out"
    if proc.returncode != 0:
        tmp.unlink(missing_ok=True)
        err = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
        return None, err
    try:
        data = json.loads(tmp.read_text())
    except json.JSONDecodeError as exc:
        tmp.unlink(missing_ok=True)
        return None, f"progress.json is not valid JSON: {exc}"
    if not isinstance(data, dict):
        tmp.unlink(missing_ok=True)
        return None, "progress.json must be an object"
    tmp.replace(latest / "progress.json")
    return data, ""


def _run_times(run_id: str) -> dict:
    """Start/end of the run's task loop, from its synced manifest (empty until the first sync)."""
    from eval import run_store

    d = run_store._run_dir(run_id)
    m = run_store._read(d / "manifest.json") if d else None
    return run_store.run_times(m) if m else {}


def snapshot(root: Path | None = None, scores: Path | None = None, session: str | None = None) -> dict:
    root = root or ROOT
    scores = scores or scores_dir(root)
    session = session or os.environ.get("COLAB_SESSION", SESSION)
    error = ""
    progress = None
    log = ""
    log_error = ""
    env = None
    if os.environ.get("COLAB_PULL", "1") != "0":
        with ThreadPoolExecutor(max_workers=3) as pool:
            progress_job = pool.submit(download_progress, scores, session, root)
            log_job = pool.submit(fetch_log, session, scores, root)
            env_job = pool.submit(environment, session, root)
            try:
                progress, error = progress_job.result()
            except Exception as exc:
                error = str(exc)[:500]
            try:
                log, log_error = log_job.result()
            except Exception as exc:
                log_error = str(exc)[:500]
            try:
                env = env_job.result()
            except Exception as exc:
                env = {"session": session, "error": str(exc)[:500], "sessions": []}
        if progress and progress.get("phase") in ("done", "error"):
            archive_if_done(progress, scores)
            from eval.colab_pull import pull_in_background  # lazy: colab_pull imports this module

            pull_in_background(session, progress, root)
        elif progress and progress.get("phase") == "task":
            from eval.colab_pull import sync_in_background

            sync_in_background(session, progress, root)
    saved_progress = False
    if progress is None:
        progress = _read_json(scores / "latest" / "progress.json")
        saved_progress = progress is not None
    if progress:
        line = format_line(progress)
        if isinstance(progress.get("tasks"), list):
            progress = {**progress, "tasks": _with_llm_calls(progress["tasks"], scores.parent / "runs", progress.get("run_id") or "")}
    else:
        line = error or "waiting for progress.json"
    notice = ""
    missing = "not found" in (error or "").lower() or "not found" in (log_error or "").lower()
    if saved_progress and missing:
        notice = "Colab no longer has /content/results. Showing the saved files in experiments/scores/latest/."
        error = ""
        if "not found" in (log_error or "").lower():
            log_error = ""
    elif log_error and log:
        notice = log_error
        log_error = ""
    return {
        "ok": bool(progress) or not error,
        "line": line,
        "error": error,
        "notice": notice,
        "progress": progress,
        "score": score_percent(progress or {}),
        "log": log,
        "log_path": str(local_log_path(scores)),
        "log_error": log_error,
        "env": env,
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "run_times": _run_times((progress or {}).get("run_id") or ""),
        "runs": list_runs(scores),
    }
