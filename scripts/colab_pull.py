#!/usr/bin/env python3
"""Copy the Colab VM's /content/results into experiments/runs/<run_id>/ (run it before
`colab stop`). colab_follow.py and the score page do this automatically when a run ends.

    python scripts/colab_pull.py [--force]
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from eval.colab_progress import SESSION, download_progress, scores_dir  # noqa: E402
from eval.colab_pull import pull_results, runs_root  # noqa: E402


def main() -> int:
    session = os.environ.get("COLAB_SESSION", SESSION)
    progress, error = download_progress(scores_dir(), session)
    if not progress:
        raise SystemExit(f"no progress.json on {session}: {error}")
    if "--force" in sys.argv:
        (runs_root() / progress.get("run_id", "") / "vm" / ".pulled").unlink(missing_ok=True)
    print(f"run {progress.get('run_id')} phase {progress.get('phase')}: saving /content/results ...", flush=True)
    dest = pull_results(session, progress)
    print(f"saved to {dest}" if dest else "already saved (use --force to pull again)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
