#!/usr/bin/env python3
"""Apply the gold patch on a snapshot and run pytest targets from test_patch (oracle)."""
from __future__ import annotations

import json
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "data" / "tasks.jsonl"
SNAPS = ROOT / "data" / "snapshots"


def load_task(instance_id: str) -> dict:
    for raw in TASKS.read_text().splitlines():
        if not raw.strip():
            continue
        row = json.loads(raw)
        if row["instance_id"] == instance_id:
            return row
    raise SystemExit(f"unknown task {instance_id}")


def pytest_targets(test_patch: str) -> list[str]:
    files = []
    for line in test_patch.splitlines():
        if line.startswith("+++ b/"):
            files.append(line[6:])
    return files


def main() -> None:
    instance_id = sys.argv[1] if len(sys.argv) > 1 else ""
    if not instance_id:
        print("usage: oracle_eval.py INSTANCE_ID")
        raise SystemExit(2)
    tgz = SNAPS / f"{instance_id}.tgz"
    if not tgz.is_file():
        raise SystemExit(f"missing snapshot {tgz}")
    task = load_task(instance_id)
    with tempfile.TemporaryDirectory() as td:
        dest = Path(td) / "workspace"
        dest.mkdir()
        with tarfile.open(tgz) as tf:
            tf.extractall(dest)
        # snapshot may contain a nested repo dir
        roots = [p for p in dest.iterdir() if p.is_dir()]
        ws = roots[0] if len(list(dest.iterdir())) == 1 and roots else dest
        patch_path = Path(td) / "gold.patch"
        patch_path.write_text(task["patch"])
        r = subprocess.run(["git", "apply", str(patch_path)], cwd=ws, capture_output=True, text=True)
        if r.returncode != 0:
            r = subprocess.run(["patch", "-p1", "-i", str(patch_path)], cwd=ws, capture_output=True, text=True)
        print("apply:", r.returncode, r.stderr[-500:] if r.stderr else "ok")
        targets = pytest_targets(task.get("test_patch") or "")
        print("pytest targets:", targets)


if __name__ == "__main__":
    main()
