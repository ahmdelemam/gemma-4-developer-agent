#!/usr/bin/env python3
"""Pack agent/ into submissions/submission.zip and (optionally) submit it to Kaggle.

    python scripts/submission.py pack              # zip + the host's compile and static checks
    python scripts/submission.py submit ["note"]   # pack, then upload (guarded, 1 per UTC day)

Same guards as the old pack/submit shell scripts, but runs on macOS, Linux and Windows.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / "agent"
OUT = ROOT / "submissions" / "submission.zip"
ENV_FILE = ROOT / ".env"
COMPETITION = "gemma-4-developer-agent"
# Only files the root agent.yaml references. Extra skills/sub_agents in the zip can still be
# loaded by ADK and were in the 0.00 run.
FILES = ["agent.yaml", "eval_config.yaml", "configs/sampling.yaml", "prompts/system.md"]


def venv_python() -> str:
    """The repo .venv has adk_submission installed for the compile check; fall back to this Python."""
    for rel in ("bin/python", "Scripts/python.exe"):
        p = ROOT / ".venv" / rel
        if p.is_file():
            return str(p)
    return sys.executable


def load_env() -> dict[str, str]:
    env = {}
    if ENV_FILE.is_file():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def skill_files() -> list[str]:
    """Files of the skill dirs listed under `skills:` in agent.yaml. The prompt tells the model to call
    run_skill_script, so a zip without them would make the agent call a tool that does not exist."""
    dirs, in_skills = [], False
    for line in (AGENT / "agent.yaml").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line.startswith((" ", "-")):
            in_skills = line.startswith("skills:")
        elif in_skills and line.strip().startswith("- "):
            dirs.append(line.strip()[2:].strip().strip("'\""))
    return sorted(p.relative_to(AGENT).as_posix() for d in dirs for p in (AGENT / d).rglob("*")
                  if p.is_file() and "__pycache__" not in p.parts and p.name != "desktop.ini")


def pack() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.unlink(missing_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in FILES + skill_files():
            z.write(AGENT / rel, rel)
    print(f"Wrote {OUT}")
    with zipfile.ZipFile(OUT) as z:
        for info in z.infolist():
            print(f"  {info.file_size:>8}  {info.filename}")
    # Why: the 0.00 LB was compile_submission failing on thinking_budget: 0. Fail the pack if the
    # host schema rejects the zip.
    py = venv_python()
    if subprocess.run([py, "-c", "import adk_submission, yaml"], capture_output=True).returncode != 0:
        raise SystemExit(f"{py} cannot import adk_submission/yaml, so the zip was not checked. "
                         "Install the wheelhouse's adk-submission into .venv (see README) and rerun.")
    for check in ("compile_check.py", "validate_bundle.py"):
        if subprocess.run([py, str(ROOT / "src" / "eval" / check)]).returncode != 0:
            raise SystemExit(f"{check} rejected {OUT}")


def submit(message: str) -> int:
    env = {**load_env(), **os.environ}
    # Why: submit only after local/Colab numbers beat the current best; do not burn the 1/day slot.
    if env.get("SUBMIT_APPROVED", "false") != "true":
        print("SUBMIT_APPROVED is not true. Set it in .env after you approve a zip with measured numbers.")
        return 1
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    if env.get("KAGGLE_LAST_SUBMIT_DATE") == today:
        print(f"Already submitted {env.get('KAGGLE_LAST_SUBMIT_ID', '?')} on {today}. Wait until tomorrow UTC.")
        return 1
    pack()
    kaggle = shutil.which("kaggle") or str(Path(venv_python()).with_name("kaggle"))
    child_env = {**os.environ, **{k: v for k, v in env.items() if k.startswith("KAGGLE")}}
    child_env.setdefault("KAGGLE_KEY", child_env.get("KAGGLE_API_TOKEN", ""))
    child_env.setdefault("KAGGLE_API_TOKEN", child_env.get("KAGGLE_KEY", ""))
    subprocess.run([kaggle, "competitions", "submit", "-c", COMPETITION, "-f", str(OUT), "-m", message],
                   check=True, env=child_env)
    subprocess.run([kaggle, "competitions", "submissions", "-c", COMPETITION], env=child_env)
    # Record the UTC day so the quota guard cannot double-submit.
    lines = ENV_FILE.read_text(encoding="utf-8").splitlines() if ENV_FILE.is_file() else []
    lines = [l for l in lines if not l.startswith("KAGGLE_LAST_SUBMIT_DATE=")] + [f"KAGGLE_LAST_SUBMIT_DATE={today}"]
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Pack and submit the agent")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pack", help="zip agent/ and run the host's compile and static checks")
    s = sub.add_parser("submit", help="pack, then upload to Kaggle (needs SUBMIT_APPROVED=true)")
    s.add_argument("message", nargs="?", default="v1: single-loop agent, 6 min, 40 tool calls")
    args = ap.parse_args()
    if args.cmd == "pack":
        pack()
        return 0
    return submit(args.message)


if __name__ == "__main__":
    raise SystemExit(main())
