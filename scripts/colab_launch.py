#!/usr/bin/env python3
"""Start one eval run on the Colab VM, reading the dataset from Kaggle or Google Drive.

Works on Windows (no ssh/rsync): uses `colab upload` and `colab exec` only.

    python scripts/colab_launch.py --run-id v1_dev20 --desc "v1 prompt, 6 min" \
        --agent agent --tasks experiments/dev20.txt [--data kaggle|drive] [--new]

--data kaggle (default): the VM downloads only the selected tasks' files from the competition
with the Kaggle API; no Drive mount needed. Results stay on the VM at /content/results/.
--data drive: needs `colab drivemount` first; results also land in MyDrive/gemma/runs/<run-id>/
(synced to G:/My Drive/gemma/runs). The score page reads both.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from eval.colab_progress import colab_auth, colab_bin  # noqa: E402

DRIVE_DATA = "/content/drive/MyDrive/gemma/gemma-swe-competition/data"
DRIVE_RUNS = "/content/drive/MyDrive/gemma/runs"
LOCAL_DATA = ROOT / "data"


FLAKY = ("Connection was lost", "Timeout waiting for reply")


def colab(args: list[str], *, stdin: str | None = None, timeout: float = 180, check: bool = True,
          attempts: int = 3) -> str:
    """Run the colab CLI. A fresh VM often drops the kernel connection for its first minute or
    two, so calls are retried; pass attempts=1 for anything that must not run twice."""
    cmd = [colab_bin(ROOT), f"--auth={colab_auth(ROOT)}", *args]
    for attempt in range(1, attempts + 1):
        print("+ colab", " ".join(args[:4]) + (f"  (retry {attempt - 1})" if attempt > 1 else ""), flush=True)
        try:
            proc = subprocess.run(cmd, input=stdin, capture_output=True, text=True, timeout=timeout,
                                  encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            out, code = f"no reply within {timeout:.0f}s", -1
        else:
            out = re.sub(r"https://\S+", "https://colab", (proc.stdout or "") + (proc.stderr or "")).strip()
            code = proc.returncode
            if code == 0 and not any(f in out for f in FLAKY):
                return out
        if attempt < attempts and (code == -1 or any(f in out for f in FLAKY)):
            time.sleep(15)
            continue
        break
    if check:
        print(out[-2000:], flush=True)
        raise SystemExit(f"colab {args[0]} failed ({code})")
    return out


def session_exists(name: str) -> bool:
    return f"[{name}]" in colab(["sessions"], check=False)


def pack_agent(agent_dir: Path, dest: Path) -> None:
    with tarfile.open(dest, "w:gz") as tar:
        for p in sorted(agent_dir.rglob("*")):
            if p.is_file() and "variants" not in p.relative_to(agent_dir).parts and p.name != "desktop.ini":
                tar.add(p, arcname="agent/" + p.relative_to(agent_dir).as_posix())


def kaggle_manifest(ids: list[str]) -> list[str]:
    """"<path>\t<bytes>" lines for the competition files the selected tasks need (same set the
    Drive copy stages). Sizes come from the local copy so the VM can skip files it already has."""
    if not (LOCAL_DATA / "tasks.jsonl").is_file() or not (LOCAL_DATA / "wheels").is_dir():
        raise SystemExit(f"--data kaggle needs the competition data locally at {LOCAL_DATA} "
                         "(tasks.jsonl, snapshots/, graphs/, embeddings/, wheels/); or use --data drive")
    rows = {r["instance_id"]: r for r in map(json.loads, (LOCAL_DATA / "tasks.jsonl").read_text().splitlines()) if r}
    unknown = [i for i in ids if i not in rows]
    if unknown:
        raise SystemExit(f"unknown task ids: {', '.join(unknown)}")
    files = ["tasks.jsonl"]
    for iid in ids:
        commit = rows[iid]["base_commit"]
        files.append(f"snapshots/{iid}.tgz")
        for sub, ext in (("graphs", "json"), ("embeddings", "npz")):
            files += [f"{sub}/{p.name}" for p in sorted((LOCAL_DATA / sub).glob(f"*_{commit}.{ext}"))]
    files += [f"wheels/{p.name}" for p in sorted((LOCAL_DATA / "wheels").iterdir()) if p.name != "desktop.ini"]
    # dict.fromkeys: tasks sharing a base commit share graph/embedding files.
    return [f"{rel}\t{(LOCAL_DATA / rel).stat().st_size}" for rel in dict.fromkeys(files)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--desc", default="")
    ap.add_argument("--agent", default="agent", help="submission dir to evaluate")
    ap.add_argument("--tasks", default="experiments/dev20.txt", help="file with one instance id per line, or comma list")
    ap.add_argument("--session", default=os.environ.get("COLAB_SESSION", "gemma-eval"))
    ap.add_argument("--gpu", default="A100")
    ap.add_argument("--data", choices=("kaggle", "drive"), default="kaggle", help="where the VM gets task data")
    ap.add_argument("--new", action="store_true", help="create the session if it does not exist (spends compute units)")
    args = ap.parse_args()

    if not re.fullmatch(r"[A-Za-z0-9_.-]+", args.run_id):
        raise SystemExit("run id: letters, digits, _ . - only")
    agent_dir = (ROOT / args.agent).resolve()
    if not (agent_dir / "agent.yaml").is_file():
        raise SystemExit(f"no agent.yaml in {agent_dir}")
    tasks_path = ROOT / args.tasks
    raw = tasks_path.read_text() if tasks_path.is_file() else args.tasks
    raw = "\n".join(line.split("#", 1)[0] for line in raw.splitlines())
    ids = [t for t in re.split(r"[\s,]+", raw) if t]
    if [i.upper() for i in ids] == ["ALL"]:
        if args.data == "kaggle":  # the manifest needs real ids; Drive mode lets the runner expand ALL
            if not (LOCAL_DATA / "tasks.jsonl").is_file():
                raise SystemExit(f"--tasks ALL with --data kaggle needs {LOCAL_DATA / 'tasks.jsonl'}")
            ids = [json.loads(l)["instance_id"] for l in (LOCAL_DATA / "tasks.jsonl").read_text().splitlines() if l.strip()]
        else:
            ids = ["ALL"]
    manifest = kaggle_manifest(ids) if args.data == "kaggle" else []
    token = os.environ.get("KAGGLE_API_TOKEN", "")
    if not token:
        raise SystemExit("KAGGLE_API_TOKEN is not set (needed on the VM to download Gemma weights)")

    if not session_exists(args.session):
        if not args.new:
            raise SystemExit(f"session {args.session} not found; rerun with --new to create a {args.gpu} VM")
        colab(["new", "-s", args.session, "--gpu", args.gpu], timeout=900, attempts=1)

    running = colab(["exec", "-s", args.session], stdin=(
        "import subprocess\n"
        "out = subprocess.run('ps -eo cmd | grep -v grep | grep -cE \"colab_run_eval.py|colab_bootstrap_drive.sh\"', shell=True, capture_output=True, text=True).stdout.strip()\n"
        "print('EVAL_RUNNING=' + out)\n"
    ))
    if "EVAL_RUNNING=0" not in running:
        raise SystemExit("an eval is already running on the VM; wait for it or stop it first")

    # drivemount needs an interactive OAuth grant, so it cannot run from here (output is captured).
    # ismount, not isdir: a stray local /content/drive/MyDrive folder must not pass as mounted.
    if args.data == "drive":
        mounted = colab(["exec", "-s", args.session], stdin="import os\nprint('MOUNTED' if os.path.ismount('/content/drive') else 'NOT_MOUNTED')\n")
        if "NOT_MOUNTED" in mounted:
            raise SystemExit(f"Drive is not mounted; run `colab drivemount -s {args.session}`, grant access, then rerun")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        pack_agent(agent_dir, tmp_dir / "agent.tgz")
        env_lines = {
            "RUN_ID": args.run_id,
            "RUN_DESC": args.desc,
            "RUN_LABEL": args.agent,
            "EVAL_TASK_IDS": ",".join(ids),
            "DATA_SOURCE": args.data,
            "DRIVE_DATA": DRIVE_DATA,
            "RUNS_DIR": DRIVE_RUNS if args.data == "drive" else "",
        }
        (tmp_dir / "run.env").write_text(
            "".join(f"{k}={shlex.quote(v)}\n" for k, v in env_lines.items()),
            encoding="utf-8", newline="\n",
        )
        token_file = tmp_dir / "kt"
        token_file.write_text(token, encoding="utf-8")
        uploads = [
            (tmp_dir / "agent.tgz", "/content/agent.tgz"),
            (tmp_dir / "run.env", "/content/run.env"),
            (token_file, "/content/.kt"),
            (ROOT / "scripts" / "colab_run_eval.py", "/content/colab_run_eval.py"),
            (ROOT / "scripts" / "colab_bootstrap_drive.sh", "/content/colab_bootstrap_drive.sh"),
        ]
        if manifest:
            (tmp_dir / "kaggle_files.txt").write_text("\n".join(manifest) + "\n", encoding="utf-8", newline="\n")
            uploads.append((tmp_dir / "kaggle_files.txt", "/content/kaggle_files.txt"))
            # 124 small wheels (27 MB) in one upload instead of 124 rate-limited Kaggle calls.
            with tarfile.open(tmp_dir / "wheels.tgz", "w:gz") as tar:
                for p in sorted((LOCAL_DATA / "wheels").iterdir()):
                    if p.name != "desktop.ini":
                        tar.add(p, arcname=f"wheels/{p.name}")
            uploads.append((tmp_dir / "wheels.tgz", "/content/wheels.tgz"))
        for local, remote in uploads:
            colab(["upload", "-s", args.session, str(local), remote], timeout=300)

    started = colab(["exec", "-s", args.session], attempts=1, stdin=(
        "import os, shutil, subprocess, tarfile\n"
        "os.makedirs('/root/.kaggle', exist_ok=True)\n"
        "shutil.move('/content/.kt', '/root/.kaggle/token'); os.chmod('/root/.kaggle/token', 0o600)\n"
        "shutil.rmtree('/content/agent', ignore_errors=True)\n"
        "tarfile.open('/content/agent.tgz').extractall('/content')\n"
        "for p in ('/content/colab_bootstrap_drive.sh', '/content/run.env'):\n"
        "    b = open(p, 'rb').read().replace(b'\\r\\n', b'\\n'); open(p, 'wb').write(b)\n"
        "os.makedirs('/content/results', exist_ok=True)\n"
        "if os.path.exists('/content/results/progress.json'): os.remove('/content/results/progress.json')\n"
        "log = open('/content/results/bootstrap.log', 'w')\n"
        "subprocess.Popen(['bash', '/content/colab_bootstrap_drive.sh'], stdout=log, stderr=subprocess.STDOUT, start_new_session=True, cwd='/content')\n"
        "print('STARTED')\n"
    ))
    if "STARTED" not in started:
        print(started)
        return 1
    print(f"run {args.run_id} started on {args.session} with {len(ids)} tasks")
    print("watch: python scripts/colab_ui.py  ->  http://127.0.0.1:8765")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
