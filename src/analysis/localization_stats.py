#!/usr/bin/env python3
"""Gold-patch stats used to design localization and time budgets."""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "data" / "tasks.jsonl"
OUT = ROOT / "experiments" / "01_localization_stats.md"


def patch_files(patch: str) -> list[str]:
    files = []
    for line in (patch or "").splitlines():
        if line.startswith("+++ b/"):
            files.append(line[6:])
    return files


def test_files(patch: str) -> list[str]:
    return [p for p in patch_files(patch) if "/test" in p or p.startswith("test") or p.endswith("_test.py")]


def main() -> None:
    n = 0
    src_only = 0
    mentions_path = 0
    files_n: list[int] = []
    repos = Counter()
    for raw in TASKS.read_text().splitlines():
        if not raw.strip():
            continue
        row = json.loads(raw)
        n += 1
        repos[row["repo"]] += 1
        src = [f for f in patch_files(row.get("patch", "")) if not (
            "/test" in f or f.startswith("tests/") or f.endswith("_test.py") or "/tests/" in f
        )]
        files_n.append(len(src))
        if len(src) == 1:
            src_only += 1
        stmt = row.get("problem_statement") or ""
        if any(Path(f).name in stmt or f in stmt for f in src):
            mentions_path += 1
    md = [
        "# Localization stats (public 129)",
        "",
        f"- tasks: {n}",
        f"- gold source files == 1: {src_only}/{n} ({100*src_only/n:.0f}%)",
        f"- problem text mentions a gold filename: {mentions_path}/{n} ({100*mentions_path/n:.0f}%)",
        f"- median gold source files: {sorted(files_n)[len(files_n)//2]}",
        "",
        "Implication: a locator that extracts filenames/symbols from the issue and does 1-2 graph lookups covers most public tasks. Full-repo grep is the fallback, not the default.",
        "",
    ]
    OUT.write_text("\n".join(md) + "\n")
    print(OUT.read_text())


if __name__ == "__main__":
    main()
