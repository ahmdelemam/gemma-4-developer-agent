#!/usr/bin/env python3
"""Print Colab eval progress until the run finishes. Does not allocate a GPU."""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from eval.colab_progress import snapshot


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
        phase = (snap.get("progress") or {}).get("phase")
        if phase == "done" and snap.get("ok"):
            return 0
        if once:
            return 0 if snap.get("ok") else 1
        time.sleep(5)


if __name__ == "__main__":
    raise SystemExit(main())
