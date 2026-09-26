#!/usr/bin/env python3
"""Upload the 7-task slice and start swegemma eval on the existing gemma-eval A100.

Does not allocate a new GPU. Reads Kaggle credentials from .env and does not print them.
"""
from __future__ import annotations

import json
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from eval.colab_progress import colab_bin

IDS = [
    "httpx_3672",
    "requests_7505",
    "requests_7309",
    "rich_4070",
    "rich_3675",
    "fastapi_15589",
    "fastapi_15280",
]
SESSION = "gemma-eval"


def _run(cmd: list[str]) -> None:
    print("+", " ".join(cmd[:8]), flush=True)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    out = re.sub(r"https://\S+", "https://colab", (proc.stdout or "") + (proc.stderr or ""))
    if out.strip():
        print(out.strip(), flush=True)
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)


def pack_slice(dest: Path) -> None:
    wanted = set(IDS)
    tasks = []
    for line in (ROOT / "data" / "tasks.jsonl").read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row["instance_id"] in wanted:
            tasks.append(row)
    missing = wanted - {row["instance_id"] for row in tasks}
    if missing:
        raise SystemExit(f"missing tasks: {sorted(missing)}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    blob = dest.parent / "tasks_slice.jsonl"
    blob.write_text("".join(json.dumps(row) + "\n" for row in tasks))
    with tarfile.open(dest, "w:gz") as tar:
        tar.add(blob, arcname="tasks.jsonl")
        for row in tasks:
            commit = row["base_commit"]
            snap = ROOT / "data" / "snapshots" / f"{row['instance_id']}.tgz"
            graphs = list((ROOT / "data" / "graphs").glob(f"*_{commit}.json"))
            embeds = list((ROOT / "data" / "embeddings").glob(f"*_{commit}.npz"))
            if not snap.is_file() or len(graphs) != 1 or len(embeds) != 1:
                raise SystemExit(f"missing assets for {row['instance_id']}")
            tar.add(snap, arcname=f"snapshots/{snap.name}")
            tar.add(graphs[0], arcname=f"graphs/{graphs[0].name}")
            tar.add(embeds[0], arcname=f"embeddings/{embeds[0].name}")
        wheels = ROOT / "data" / "wheels"
        if wheels.is_dir():
            tar.add(wheels, arcname="wheels")
    blob.unlink()
    print(f"slice {dest.stat().st_size / 1e6:.0f}MB", flush=True)


def upload(local: Path, remote: str) -> None:
    _run([colab_bin(ROOT), "--auth=adc", "upload", "-s", SESSION, str(local), remote])


def ssh_cmd() -> list[str]:
    proxy = f"{colab_bin(ROOT)} --auth=adc ssh --proxy-mode -s {SESSION}"
    return [
        "ssh",
        "-o",
        f"ProxyCommand={proxy}",
        "-o",
        "StrictHostKeyChecking=no",
        "-o",
        "UserKnownHostsFile=/dev/null",
        "-o",
        "LogLevel=ERROR",
        "-o",
        "ConnectTimeout=30",
        "-i",
        str(Path.home() / ".ssh" / "id_ed25519"),
        "root@colab-runtime",
    ]


def ssh(script: str) -> str:
    proc = subprocess.run(ssh_cmd() + ["bash -s"], input=script, text=True, capture_output=True)
    out = re.sub(r"https://\S+", "https://colab", (proc.stdout or "") + (proc.stderr or ""))
    if proc.returncode != 0:
        print(out.strip(), flush=True)
        raise SystemExit(proc.returncode)
    if out.strip():
        print(out.strip(), flush=True)
    return proc.stdout or ""


def rsync_to(local: Path, remote: str) -> None:
    ssh_rsh = " ".join(shlex.quote(part) for part in ssh_cmd()[:-1])
    source = str(local)
    if local.is_dir():
        source = source.rstrip("/") + "/"
    cmd = ["rsync", "-az", "--stats", "-e", ssh_rsh, source, f"root@colab-runtime:{remote}"]
    print("+ rsync", local.name, "->", remote, flush=True)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    text = (proc.stdout or "") + (proc.stderr or "")
    for line in text.splitlines():
        if "sent " in line or "total size" in line:
            print(line, flush=True)
    if proc.returncode != 0:
        print(re.sub(r"https://\S+", "https://colab", text).strip(), flush=True)
        raise SystemExit(proc.returncode)


def remote_has(script: str, marker: str) -> bool:
    proc = subprocess.run(ssh_cmd() + ["bash -s"], input=script, text=True, capture_output=True)
    return marker in (proc.stdout or "")


def main() -> int:
    from dotenv import dotenv_values

    env = dotenv_values(ROOT / ".env")
    username = env.get("KAGGLE_USERNAME") or ""
    token = env.get("KAGGLE_API_TOKEN") or ""
    if not username or not token:
        raise SystemExit("KAGGLE_USERNAME and KAGGLE_API_TOKEN are required in .env")
    work = ROOT / ".tmp"
    work.mkdir(exist_ok=True)
    creds = work / "kaggle.json"
    try:
        ssh("mkdir -p /root/.kaggle /content/results /content/data /content/agent\n")
        if not remote_has("test -s /root/.kaggle/kaggle.json && echo CREDS\n", "CREDS"):
            creds.write_text(json.dumps({"username": username, "key": token}))
            creds.chmod(0o600)
            upload(creds, "/root/.kaggle/kaggle.json")
            ssh("chmod 600 /root/.kaggle/kaggle.json\n")
        else:
            print("credentials already on vm", flush=True)
        if remote_has("test -f /content/data/snapshots/httpx_3672.tgz && echo SLICE\n", "SLICE"):
            print("dataset already on vm, skipping 922MB upload", flush=True)
        else:
            _upload_slice(work)
        stage = work / "sync"
        if stage.exists():
            shutil.rmtree(stage)
        shutil.copytree(ROOT / "agent", stage / "agent")
        shutil.copy2(ROOT / "scripts" / "colab_run_eval.py", stage / "colab_run_eval.py")
        shutil.copy2(ROOT / "scripts" / "colab_bootstrap_seven.sh", stage / "colab_bootstrap_seven.sh")
        ref_nb = ROOT / "notebooks" / "gemma4_reference_submission.ipynb"
        if ref_nb.is_file():
            shutil.copy2(ref_nb, stage / "gemma4_reference_submission.ipynb")
        rsync_to(stage, "/content/")
        if remote_has("ps -eo cmd | grep -v grep | grep -q colab_run_eval.py && echo RUNNING\n", "RUNNING"):
            print("eval already running; synced agent changes only", flush=True)
            return 0
        ssh(
            "chmod 600 /root/.kaggle/kaggle.json\n"
            "nohup bash /content/colab_bootstrap_seven.sh > /content/results/bootstrap.log 2>&1 &\n"
            "echo STARTED\n"
        )
        print("full eval started", flush=True)
        return 0
    finally:
        creds.unlink(missing_ok=True)


def _upload_slice(work: Path) -> None:
    slice_tar = work / "eval_slice.tgz"
    if not slice_tar.is_file():
        pack_slice(slice_tar)
    part_dir = work / "slice_parts"
    part_dir.mkdir(exist_ok=True)
    for old in part_dir.glob("part.*"):
        old.unlink()
    subprocess.run(["split", "-b", "40m", str(slice_tar), str(part_dir / "part.")], check=True)
    parts = sorted(part_dir.glob("part.*"))
    from concurrent.futures import ThreadPoolExecutor

    def _up(p: Path) -> None:
        upload(p, f"/content/{p.name}")
        print(f"Uploaded {p.name}", flush=True)

    print(f"uploading {len(parts)} parts with 4 workers", flush=True)
    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(_up, parts))
    names = " ".join(f"/content/{part.name}" for part in parts)
    ssh(f"cat {names} > /content/eval_slice.tgz && rm -f /content/part.*\n")


if __name__ == "__main__":
    raise SystemExit(main())
