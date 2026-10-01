#!/usr/bin/env python3
import subprocess
from pathlib import Path

root = Path("/workspace")
for p in root.rglob("__pycache__"):
    if p.is_dir():
        for child in p.glob("*"):
            if child.is_file():
                child.unlink()
for p in root.rglob("*.pyc"):
    p.unlink()
r = subprocess.run(["git", "status", "--short"], cwd="/workspace", capture_output=True, text=True)
print(r.stdout)
