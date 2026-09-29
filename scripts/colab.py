#!/usr/bin/env python3
"""Colab eval CLI: the one entry point for running evals on the Colab VM.

    python scripts/colab.py launch --run-id v1_dev30 --desc "v1 prompt" --agent agent \
        --tasks experiments/dev30.txt [--data kaggle|drive] [--new]
    python scripts/colab.py follow [--once]   # print progress until the run ends, then save it
    python scripts/colab.py pull [--force]    # copy /content/results to experiments/runs/<run_id>/
    python scripts/colab.py auth              # check the colab CLI login and list sessions

The dashboard is separate: python scripts/ui/server.py -> http://127.0.0.1:8765 (/debug).
Works on Windows and macOS (no ssh/rsync): uses `colab upload` and `colab exec` only.

launch --data kaggle (default): the VM downloads only the selected tasks' files from the
competition with the Kaggle API; no Drive mount needed. Results stay on the VM at
/content/results/ until `follow`, `pull` or the dashboard copies them to experiments/runs/.
launch --data drive: needs `colab drivemount` first; results also land in
MyDrive/gemma/runs/<run-id>/ (synced to G:/My Drive/gemma/runs).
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
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from eval.agent_tree import find_submission_files, tree_digest  # noqa: E402
from eval.colab_progress import SESSION, colab_auth, colab_bin, download_progress, scores_dir, snapshot  # noqa: E402
from eval.colab_pull import already_pulled, pull_results, runs_root  # noqa: E402

DRIVE_DATA = "/content/drive/MyDrive/gemma/gemma-swe-competition/data"
DRIVE_RUNS = "/content/drive/MyDrive/gemma/runs"
LOCAL_DATA = ROOT / "data"
ENV_FILE = ROOT / ".env"


def load_env() -> dict[str, str]:
    env = {}
    if ENV_FILE.is_file():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


FLAKY = ("Connection was lost", "Timeout waiting for reply", "Kernel connect failed")


def colab(args: list[str], *, stdin: str | None = None, timeout: float = 180, check: bool = True,
          attempts: int = 5) -> str:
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


def ensure_session_token(session: str) -> None:
    """Refreshes the session's runtime proxy token in the CLI store from active assignments."""
    try:
        from colab_cli.common import state
        from colab_cli.auth import AuthProvider
        state.auth_provider = AuthProvider.ADC if colab_auth(ROOT) == "adc" else AuthProvider.OAUTH2
        assignments = state.client.list_assignments()
        s = state.store.get(session)
        if s:
            for a in assignments:
                if a.endpoint == s.endpoint:
                    s.token = a.runtime_proxy_info.token
                    s.url = a.runtime_proxy_info.url
                    s.kernel_id = None
                    state.store.add(s)
                    break
    except Exception:
        pass


def exec_vm(session: str, code: str) -> str:
    """Execute python code on the VM, trying `colab exec` first, falling back to SSH if kernel connect fails."""
    ensure_session_token(session)
    res = colab(["exec", "-s", session], attempts=1, check=False, stdin=code)
    if "Kernel connect failed" not in res and "colab exec failed" not in res and res.strip():
        return res
    bin_path = colab_bin(ROOT)
    auth = colab_auth(ROOT)
    proxy = f"{bin_path} --auth={auth} ssh --proxy-mode -s {session}"
    cmd = [
        "ssh", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
        "-o", f"ProxyCommand={proxy}", "root@colab", "python3 -",
    ]
    proc = subprocess.run(cmd, input=code + "\n", capture_output=True, text=True, timeout=180)
    return (proc.stdout or "") + (proc.stderr or "")


def pack_agent(agent_dir: Path, dest: Path) -> None:
    """Tar exactly what ships (src/eval/agent_tree.py decides).

    Why: colab.py used to tar the whole directory while `submission.py pack` ships only what the root
    config references, so a local run could exercise files the Kaggle zip never contains. A variant run
    still ships only the selected directory's own files.
    """
    with tarfile.open(dest, "w:gz") as tar:
        for rel in find_submission_files(agent_dir):
            tar.add(agent_dir / rel, arcname="agent/" + rel)


def kaggle_manifest(ids: list[str], *, skip_embeddings: bool = True) -> list[str]:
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
    subs = [("graphs", "json")]
    if not skip_embeddings:
        subs.append(("embeddings", "npz"))
    for iid in ids:
        commit = rows[iid]["base_commit"]
        files.append(f"snapshots/{iid}.tgz")
        for sub, ext in subs:
            files += [f"{sub}/{p.name}" for p in sorted((LOCAL_DATA / sub).glob(f"*_{commit}.{ext}"))]
    files += [f"wheels/{p.name}" for p in sorted((LOCAL_DATA / "wheels").iterdir()) if p.name != "desktop.ini"]
    # dict.fromkeys: tasks sharing a base commit share graph files.
    return [f"{rel}\t{(LOCAL_DATA / rel).stat().st_size}" for rel in dict.fromkeys(files)]


def cmd_launch(args: argparse.Namespace) -> int:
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
    manifest = kaggle_manifest(ids, skip_embeddings=args.skip_embeddings) if args.data == "kaggle" else []
    token = os.environ.get("KAGGLE_API_TOKEN") or load_env().get("KAGGLE_API_TOKEN", "")
    if not token:
        raise SystemExit("KAGGLE_API_TOKEN is not set (needed on the VM to download Gemma weights)")

    if not session_exists(args.session):
        if not args.new:
            raise SystemExit(f"session {args.session} not found; rerun with --new to create a {args.gpu} VM")
        new_cmd = ["new", "-s", args.session, "--gpu", args.gpu]
        if getattr(args, "high_mem", False) or args.gpu == "A100":
            new_cmd.append("--high-mem")
        colab(new_cmd, timeout=900, attempts=1)

    running = exec_vm(args.session, (
        "import subprocess\n"
        "out = subprocess.run('ps -eo cmd | grep -v grep | grep -cE \"run_eval.py|colab_bootstrap\"', shell=True, capture_output=True, text=True).stdout.strip()\n"
        "print('EVAL_RUNNING=' + out)\n"
    ))
    if "EVAL_RUNNING=0" not in running:
        raise SystemExit("an eval is already running on the VM; wait for it or stop it first")

    # drivemount needs an interactive OAuth grant, so it cannot run from here (output is captured).
    # ismount, not isdir: a stray local /content/drive/MyDrive folder must not pass as mounted.
    drive_mounted = False
    try:
        mounted = colab(["exec", "-s", args.session], stdin="import os\nprint('MOUNTED' if os.path.ismount('/content/drive') else 'NOT_MOUNTED')\n", check=False)
        drive_mounted = "MOUNTED" in mounted and "NOT_MOUNTED" not in mounted
    except Exception:
        pass
    if args.data == "drive" and not drive_mounted:
        raise SystemExit(f"Drive is not mounted; run `colab drivemount -s {args.session}`, grant access, then rerun")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        pack_agent(agent_dir, tmp_dir / "agent.tgz")
        # Record WHICH tree this run measures, before anything is uploaded. Without this, a launcher
        # started while the working tree changes underneath it (a branch checkout, a commit) leaves no
        # way to tell afterwards which bytes ran - the ambiguity that cost a verification round on
        # 2026-09-29. submission.py prints the same digest for the same tree.
        digest = tree_digest(agent_dir)
        files = find_submission_files(agent_dir)
        print(f"agent tree sha256 {digest}  ({len(files)} files: {', '.join(files)})")
        launch_record = runs_root() / args.run_id / "launch.json"
        launch_record.parent.mkdir(parents=True, exist_ok=True)
        launch_record.write_text(
            json.dumps({"run_id": args.run_id, "agent_dir": str(agent_dir), "tree_sha256": digest,
                        "files": files, "tasks": len(ids), "created_at": datetime.now().isoformat()},
                       indent=1) + "\n", encoding="utf-8")
        env_lines = {
            "RUN_ID": args.run_id,
            "RUN_DESC": args.desc,
            "RUN_LABEL": args.agent,
            "EVAL_TASK_IDS": ",".join(ids),
            "DATA_SOURCE": args.data,
            "DRIVE_DATA": DRIVE_DATA,
            "RUNS_DIR": DRIVE_RUNS if (args.data == "drive" or drive_mounted) else "",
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
            (ROOT / "scripts" / "run_eval.py", "/content/run_eval.py"),  # VM setup + eval in one file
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
            # Graph files for selected tasks in one upload instead of rate-limited Kaggle calls
            with tarfile.open(tmp_dir / "graphs.tgz", "w:gz") as tar:
                rows_by_id = {r["instance_id"]: r for r in map(json.loads, (LOCAL_DATA / "tasks.jsonl").read_text().splitlines()) if r}
                graph_files = set()
                for iid in ids:
                    if iid in rows_by_id:
                        commit = rows_by_id[iid]["base_commit"]
                        for p in (LOCAL_DATA / "graphs").glob(f"*_{commit}.json"):
                            graph_files.add(p)
                for p in sorted(graph_files):
                    tar.add(p, arcname=f"graphs/{p.name}")
            uploads.append((tmp_dir / "graphs.tgz", "/content/graphs.tgz"))
        for local, remote in uploads:
            colab(["upload", "-s", args.session, str(local), remote], timeout=300)

    started = exec_vm(args.session, (
        "import os, shutil, subprocess, tarfile\n"
        "os.makedirs('/root/.kaggle', exist_ok=True)\n"
        "shutil.move('/content/.kt', '/root/.kaggle/token'); os.chmod('/root/.kaggle/token', 0o600)\n"
        "shutil.rmtree('/content/agent', ignore_errors=True)\n"
        "tarfile.open('/content/agent.tgz').extractall('/content')\n"
        "b = open('/content/run.env', 'rb').read().replace(b'\\r\\n', b'\\n'); open('/content/run.env', 'wb').write(b)\n"
        "os.makedirs('/content/results', exist_ok=True)\n"
        "if os.path.exists('/content/results/progress.json'): os.remove('/content/results/progress.json')\n"
        "log = open('/content/results/bootstrap.log', 'w')\n"
        "subprocess.Popen(['python3', '/content/run_eval.py'], stdout=log, stderr=subprocess.STDOUT, start_new_session=True, cwd='/content')\n"
        "print('STARTED')\n"
    ))
    if "STARTED" not in started:
        print(started)
        return 1
    print(f"run {args.run_id} started on {args.session} with {len(ids)} tasks")
    print("watch: python scripts/colab.py follow   or   python scripts/ui/server.py -> http://127.0.0.1:8765")
    return 0


def _shown(snap: dict) -> str:
    if snap.get("error") and not snap.get("progress"):
        return str(snap["error"])
    if snap.get("error"):
        return f"{snap['line']} ({snap['error']})"
    return str(snap.get("line") or "waiting for progress.json")


def cmd_follow(args: argparse.Namespace) -> int:
    """Print progress until the run ends, then copy /content/results locally. No GPU is allocated."""
    last = None
    last_heartbeat = time.time()
    while True:
        snap = snapshot(session=args.session)
        line = _shown(snap)
        if line != last:
            print(line, flush=True)
            last = line
        progress = snap.get("progress") or {}
        phase = progress.get("phase")
        if phase in ("done", "error") and not snap.get("notice") and not already_pulled(progress):
            print("saving /content/results locally ...", flush=True)
            try:
                dest = pull_results(args.session, progress)
                print(f"saved to {dest}" if dest else "already saved", flush=True)
            except Exception as exc:
                print(f"save failed ({exc}); retry: python scripts/colab.py pull", flush=True)
        if phase == "done" and snap.get("ok"):
            return 0
        if args.once:
            return 0 if snap.get("ok") else 1
        if time.time() - last_heartbeat > 120 and phase not in ("done", "error"):
            try:
                exec_vm(args.session, "print('HEARTBEAT')")
            except Exception:
                pass
            last_heartbeat = time.time()
        time.sleep(5)


def cmd_pull(args: argparse.Namespace) -> int:
    """Copy /content/results into experiments/runs/<run_id>/; run it before `colab stop`."""
    progress, error = download_progress(scores_dir(), args.session)
    if not progress:
        raise SystemExit(f"no progress.json on {args.session}: {error}")
    if args.force:
        (runs_root() / progress.get("run_id", "") / "vm" / ".pulled").unlink(missing_ok=True)
    print(f"run {progress.get('run_id')} phase {progress.get('phase')}: saving /content/results ...", flush=True)
    dest = pull_results(args.session, progress)
    print(f"saved to {dest}" if dest else "already saved (use --force to pull again)")
    return 0


def cmd_auth(args: argparse.Namespace) -> int:
    """Check the colab CLI login without allocating a GPU."""
    print("colab", colab_bin(ROOT), "auth", colab_auth(ROOT))
    out = colab(["sessions"], check=False, attempts=1, timeout=30)
    if "authoriz" in out.lower():
        print("Not logged in. macOS/Linux with gcloud: gcloud auth application-default login "
              "--scopes=openid,https://www.googleapis.com/auth/cloud-platform,"
              "https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/colaboratory\n"
              "Otherwise run any `colab` command once and finish its browser login.")
        return 1
    print(out or "no sessions")
    return 0


def main() -> int:
    env = load_env()
    ap = argparse.ArgumentParser(description="Colab eval CLI (launch, follow, pull, auth)")
    ap.add_argument("--session", default=os.environ.get("COLAB_SESSION", env.get("COLAB_SESSION", SESSION)))
    sub = ap.add_subparsers(dest="cmd", required=True)

    launch = sub.add_parser("launch", help="start an eval run on the VM")
    launch.add_argument("--run-id", required=True)
    launch.add_argument("--desc", default="")
    launch.add_argument("--agent", default="agent", help="submission dir to evaluate")
    launch.add_argument("--tasks", default=env.get("EVAL_TASK_IDS", "experiments/dev20.txt"),
                        help="file with one instance id per line, a comma list, or ALL")
    launch.add_argument("--gpu", default=os.environ.get("COLAB_GPU", env.get("COLAB_GPU", "A100")))
    launch.add_argument("--data", choices=("kaggle", "drive"), default="kaggle", help="where the VM gets task data")
    launch.add_argument("--new", action="store_true",
                        help="create the session if it does not exist (spends compute units)")
    launch.add_argument("--skip-embeddings", dest="skip_embeddings", action=argparse.BooleanOptionalAction,
                        default=True, help="skip downloading embeddings/*.npz files (default: True)")
    launch.add_argument("--high-mem", dest="high_mem", action=argparse.BooleanOptionalAction,
                        default=True, help="request high-RAM shape (default: True for A100)")
    launch.set_defaults(func=cmd_launch)

    follow = sub.add_parser("follow", help="print progress until the run ends, then save the results")
    follow.add_argument("--once", action="store_true", help="print one status line and exit")
    follow.set_defaults(func=cmd_follow)

    pull = sub.add_parser("pull", help="copy /content/results to experiments/runs/<run_id>/")
    pull.add_argument("--force", action="store_true", help="pull again even if already saved")
    pull.set_defaults(func=cmd_pull)

    sub.add_parser("auth", help="check the colab login and list sessions").set_defaults(func=cmd_auth)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
