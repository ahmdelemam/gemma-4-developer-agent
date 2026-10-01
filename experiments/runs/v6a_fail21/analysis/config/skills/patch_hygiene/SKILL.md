---
name: patch_hygiene
description: Drop junk files before submit_patch so git diff is only the fix.
---

Run `scripts/clean_workspace.py` before `submit_patch` if you created caches, pyc, or temp files.
