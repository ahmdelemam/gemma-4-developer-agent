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
import re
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
# Fallback files if root agent config is missing
FILES = ["agent.yaml", "eval_config.yaml", "configs/sampling.yaml", "prompts/system.md"]


def find_submission_files(agent_dir: Path) -> list[str]:
    """Find all files referenced by the root agent config and eval_config."""
    resolved_agent = agent_dir.resolve()
    root_cfg = None
    for name in ("agent.yaml", "agent.yml", "root_agent.yaml", "root_agent.yml"):
        cand = resolved_agent / name
        if cand.is_file():
            root_cfg = cand
            break
    if root_cfg is None:
        return [f for f in FILES if (resolved_agent / f).is_file()]

    collected: set[Path] = set()
    eval_cfg = resolved_agent / "eval_config.yaml"
    if eval_cfg.is_file():
        collected.add(eval_cfg)

    def scan_file(p: Path) -> None:
        if not p.is_file() or p in collected:
            return
        collected.add(p)
        if p.suffix.lower() not in (".yaml", ".yml"):
            return
        try:
            text = p.read_text(encoding="utf-8")
        except Exception:
            return
        # Match !include directives
        for m in re.finditer(r"!include\s+([^\s\n\r#]+)", text):
            inc_path = (p.parent / m.group(1)).resolve()
            if inc_path.is_file() and inc_path.is_relative_to(resolved_agent):
                scan_file(inc_path)
        # Match config_path entries (sub_agents / agent_tool)
        for m in re.finditer(r"config_path:\s*([^\s\n\r#]+)", text):
            sub_path = (resolved_agent / m.group(1)).resolve()
            if sub_path.is_file() and sub_path.is_relative_to(resolved_agent):
                scan_file(sub_path)

    scan_file(root_cfg)
    return [p.relative_to(resolved_agent).as_posix() for p in sorted(collected)]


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


def pack(agent_dir: Path = AGENT) -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.unlink(missing_ok=True)
    files_to_pack = find_submission_files(agent_dir)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in files_to_pack:
            z.write(agent_dir / rel, rel)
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
    p = sub.add_parser("pack", help="zip agent/ and run the host's compile and static checks")
    p.add_argument("--agent-dir", type=Path, default=AGENT, help="directory to pack (default: agent/)")
    s = sub.add_parser("submit", help="pack, then upload to Kaggle (needs SUBMIT_APPROVED=true)")
    s.add_argument("message", nargs="?", default="v1: single-loop agent, 6 min, 40 tool calls")
    args = ap.parse_args()
    if args.cmd == "pack":
        pack(args.agent_dir)
        return 0
    return submit(args.message)


if __name__ == "__main__":
    raise SystemExit(main())
