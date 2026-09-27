#!/usr/bin/env python3
"""Print Colab eval progress until the run finishes, then copy /content/results into
experiments/runs/<run_id>/. Does not allocate a GPU."""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from eval.colab_progress import SESSION, snapshot
from eval.colab_pull import already_pulled, pull_results


def shown(snap: dict) -> str:
    if snap.get("error") and not snap.get("progress"):
        return str(snap["error"])
    if snap.get("error"):
        return f"{snap['line']} ({snap['error']})"
    return str(snap.get("line") or "waiting for progress.json")


def main() -> int:
    once = "--once" in sys.argv
    last = None
    while True:
        snap = snapshot()
        line = shown(snap)
        if line != last:
            print(line, flush=True)
            last = line
        progress = snap.get("progress") or {}
        phase = progress.get("phase")
        if phase in ("done", "error") and not snap.get("notice") and not already_pulled(progress):
            print("saving /content/results locally ...", flush=True)
            try:
                dest = pull_results(os.environ.get("COLAB_SESSION", SESSION), progress)
                print(f"saved to {dest}" if dest else "already saved", flush=True)
            except Exception as exc:
                print(f"save failed ({exc}); retry: python scripts/colab_pull.py", flush=True)
        if phase == "done" and snap.get("ok"):
            return 0
        if once:
            return 0 if snap.get("ok") else 1
        time.sleep(5)


if __name__ == "__main__":
    raise SystemExit(main())
