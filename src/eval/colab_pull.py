"""Copy a finished Colab run's /content/results into experiments/runs/<run_id>/ so `colab stop`
does not lose it (kaggle-data runs write nothing to Drive).

Layout, readable by run_store (it scans experiments/runs):
    experiments/runs/<run_id>/manifest.json, tasks/     <- /content/results/runs/<run_id>/
    experiments/runs/<run_id>/vm/                       <- everything else (progress.json,
                                                           bootstrap.log, eval_report.json, work/)
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
import threading
from pathlib import Path

from eval.colab_progress import ROOT, colab_auth, colab_bin

REMOTE_RESULTS = "/content/results"
REMOTE_TGZ = "/content/results_pull.tgz"
MAX_FILE_BYTES = 200 * 1024 * 1024  # skip huge files (listed in vm/skipped.txt)
_lock = threading.Lock()


def runs_root(root: Path | None = None) -> Path:
    return (root or ROOT) / "experiments" / "runs"


def _colab(args: list[str], root: Path, *, stdin: str | None = None, timeout: float = 600) -> str:
    cmd = [colab_bin(root), f"--auth={colab_auth(root)}", *args]
    proc = subprocess.run(cmd, input=stdin, capture_output=True, text=True, timeout=timeout,
                          encoding="utf-8", errors="replace")
    out = re.sub(r"https://\S+", "https://colab", (proc.stdout or "") + (proc.stderr or "")).strip()
    if proc.returncode != 0:
        raise RuntimeError(f"colab {args[0]} failed: {out[-500:]}")
    return out


def _digest(progress: dict) -> str:
    return hashlib.sha256(json.dumps(progress, sort_keys=True).encode()).hexdigest()[:16]


def already_pulled(progress: dict, root: Path | None = None) -> bool:
    run_id = progress.get("run_id") or ""
    marker = runs_root(root) / run_id / "vm" / ".pulled"
    return bool(run_id) and marker.is_file() and marker.read_text().strip() == _digest(progress)


def _exec_vm(session: str, root: Path, code: str) -> None:
    try:
        _colab(["exec", "-s", session], root, stdin=code)
        return
    except Exception:
        pass
    bin_path = colab_bin(root)
    auth = colab_auth(root)
    proxy = f"{bin_path} --auth={auth} ssh --proxy-mode -s {session}"
    cmd = [
        "ssh", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
        "-o", f"ProxyCommand={proxy}", "root@colab", "python3 -",
    ]
    proc = subprocess.run(cmd, input=code + "\n", capture_output=True, text=True, timeout=180)
    if proc.returncode != 0:
        raise RuntimeError(f"ssh exec failed: {proc.stderr[-500:]}")


def pull_results(session: str, progress: dict, root: Path | None = None) -> Path | None:
    """Pack /content/results on the VM, download it and unpack it locally. Returns the run dir,
    or None when there is nothing new to pull. Safe to call repeatedly."""
    root = root or ROOT
    run_id = progress.get("run_id") or ""
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", run_id):
        return None
    with _lock:
        if already_pulled(progress, root):
            return None
        _exec_vm(session, root, (
            "import os, tarfile\n"
            f"src, big = {REMOTE_RESULTS!r}, []\n"
            f"with tarfile.open({REMOTE_TGZ!r}, 'w:gz') as tar:\n"
            "    for d, _, files in os.walk(src):\n"
            "        for f in files:\n"
            "            p = os.path.join(d, f)\n"
            f"            if os.path.getsize(p) > {MAX_FILE_BYTES}:\n"
            "                big.append(os.path.relpath(p, src)); continue\n"
            "            tar.add(p, arcname=os.path.relpath(p, src))\n"
            "print('PACKED', len(big))\n"
            f"open({REMOTE_TGZ!r} + '.skipped', 'w').write('\\n'.join(big))\n"
        ))
        dest = runs_root(root) / run_id
        with tempfile.TemporaryDirectory() as tmp:
            tgz = Path(tmp) / "results.tgz"
            _colab(["download", "-s", session, REMOTE_TGZ, str(tgz)], root, timeout=1800)
            skipped = Path(tmp) / "skipped.txt"
            _colab(["download", "-s", session, REMOTE_TGZ + ".skipped", str(skipped)], root)
            unpacked = Path(tmp) / "results"
            with tarfile.open(tgz) as tar:
                tar.extractall(unpacked, filter="data")
            run_src = unpacked / "runs" / run_id
            if run_src.is_dir():
                shutil.copytree(run_src, dest, dirs_exist_ok=True)
            shutil.rmtree(unpacked / "runs", ignore_errors=True)
            vm = dest / "vm"
            shutil.copytree(unpacked, vm, dirs_exist_ok=True)
            if skipped.is_file() and skipped.read_text().strip():
                shutil.copy2(skipped, vm / "skipped.txt")
        (vm / ".pulled").write_text(_digest(progress) + "\n")
        return dest


def pull_in_background(session: str, progress: dict, root: Path | None = None) -> None:
    """Fire-and-forget pull for the score page; a no-op while a pull runs or once pulled."""
    if _lock.locked() or already_pulled(progress, root):
        return

    def run() -> None:
        try:
            pull_results(session, progress, root)
        except Exception as exc:  # the page keeps polling; the next done snapshot retries
            print(f"pull failed: {exc}", flush=True)

    threading.Thread(target=run, daemon=True).start()


def _sync_key(progress: dict) -> str:
    return f"{progress.get('index')}/{progress.get('resolved_so_far')}/{len(progress.get('tasks') or [])}"


def sync_run_dir(session: str, progress: dict, root: Path | None = None) -> bool:
    """Mid-run: copy only /content/results/runs/<run_id>/ (manifest + finished task bundles, small)
    so the debug page shows tasks as they finish. Re-syncs only when progress moved on."""
    root = root or ROOT
    run_id = progress.get("run_id") or ""
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", run_id):
        return False
    dest = runs_root(root) / run_id
    marker = dest / ".synced"
    key = _sync_key(progress)
    if marker.is_file() and marker.read_text().strip() == key:
        return False
    remote_dir = f"{REMOTE_RESULTS}/runs/{run_id}"
    remote_tgz = f"/content/run_sync_{run_id}.tgz"
    out = _colab(["exec", "-s", session], root, stdin=(
        "import os, tarfile\n"
        f"d = {remote_dir!r}\n"
        "if os.path.isdir(d):\n"
        f"    with tarfile.open({remote_tgz!r}, 'w:gz') as tar: tar.add(d, arcname='.')\n"
        "    print('SYNC_READY')\n"
    ), timeout=120)
    if "SYNC_READY" not in out:
        return False
    with tempfile.TemporaryDirectory() as tmp:
        tgz = Path(tmp) / "run.tgz"
        _colab(["download", "-s", session, remote_tgz, str(tgz)], root, timeout=300)
        with tarfile.open(tgz) as tar:
            tar.extractall(dest, filter="data")
    marker.write_text(key + "\n")
    return True


def sync_in_background(session: str, progress: dict, root: Path | None = None) -> None:
    """Fire-and-forget mid-run sync for the score page and `colab.py follow`."""
    if _lock.locked():
        return

    def run() -> None:
        if not _lock.acquire(blocking=False):
            return
        try:
            sync_run_dir(session, progress, root)
        except Exception as exc:  # retried on the next snapshot
            print(f"run sync failed: {exc}", flush=True)
        finally:
            _lock.release()

    threading.Thread(target=run, daemon=True).start()
