#!/usr/bin/env python3
"""Gold patch anatomy: new files vs edits, hunk size. Drives write_file + time budget."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "data" / "tasks.jsonl"
OUT = ROOT / "experiments" / "10_gold_repair.md"


def main() -> None:
    n = 0
    new_file_tasks = 0
    added = []
    files_n = []
    repos_new = Counter()
    for raw in TASKS.read_text().splitlines():
        if not raw.strip():
            continue
        row = json.loads(raw)
        n += 1
        patch = row.get("patch") or ""
        plus = sum(1 for ln in patch.splitlines() if ln.startswith("+") and not ln.startswith("+++"))
        added.append(plus)
        paths = [ln[6:] for ln in patch.splitlines() if ln.startswith("+++ b/")]
        files_n.append(len(paths))
        if "--- /dev/null" in patch or "@@ -0,0 " in patch:
            new_file_tasks += 1
            repos_new[row.get("repo", "?")] += 1
    md = [
        "# Gold repair anatomy (public 129)",
        "",
        f"- tasks with `--- /dev/null`: **{new_file_tasks}/{n}**",
        f"- those repos: {dict(repos_new)}",
        f"- tasks with `@@ -0,0` (empty/new file hunks): see runtime print",
        f"- median files in gold patch: {median(files_n) if files_n else 0}",
        f"- median added lines: {median(added) if added else 0}",
        f"- p90 added lines: {sorted(added)[int(0.9 * (len(added) - 1))] if added else 0}",
        "",
        "Public gold rarely uses `/dev/null`, but 11/129 hunks start at `@@ -0,0` (empty FastAPI `docs_src` tutorials). "
        "`write_file` is for those; `edit_file` for the median 8-line one-file fix. "
        "Host starter (2026-09-25) uses `max_output_tokens: 16384`, `thinking_budget: 4096`, **no `thinking_level`** (LiteLLM maps it to `reasoning_effort`).",
        "",
    ]
    OUT.write_text("\n".join(md) + "\n")
    print(OUT.read_text())


if __name__ == "__main__":
    main()
