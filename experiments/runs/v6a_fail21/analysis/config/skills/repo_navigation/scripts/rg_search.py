#!/usr/bin/env python3
"""Ripgrep/grep Python sources. Skill scripts must be .py (harness rejects .sh)."""
import subprocess
import sys
from pathlib import Path

pattern = sys.argv[1] if len(sys.argv) > 1 else ""
if not pattern:
    print("usage: rg_search.py PATTERN")
    sys.exit(1)
root = Path("/workspace")
cmd = ["rg", "-n", "--glob", "*.py", "-m", "50", pattern, str(root)]
try:
    r = subprocess.run(cmd, capture_output=True, text=True)
except FileNotFoundError:
    r = subprocess.run(
        ["grep", "-RIn", "--include=*.py", "-m", "50", pattern, str(root)],
        capture_output=True,
        text=True,
    )
sys.stdout.write(r.stdout)
sys.stderr.write(r.stderr)
sys.exit(0)
