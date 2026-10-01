#!/usr/bin/env python3
import subprocess
import sys

target = sys.argv[1] if len(sys.argv) > 1 else ""
timeout = sys.argv[2] if len(sys.argv) > 2 else "90"
if not target:
    print("usage: pytest_one.py TEST_PATH [TIMEOUT_SEC]")
    sys.exit(1)
try:
    r = subprocess.run(
        ["python", "-m", "pytest", "-q", target, "-p", "no:cacheprovider"],
        cwd="/workspace",
        capture_output=True,
        text=True,
        timeout=int(timeout),
    )
except subprocess.TimeoutExpired:
    print("TIMEOUT")
    sys.exit(124)
print((r.stdout + r.stderr)[-4000:])
sys.exit(r.returncode)
