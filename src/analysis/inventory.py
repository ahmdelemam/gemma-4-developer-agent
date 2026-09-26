#!/usr/bin/env python3
"""Summarize public tasks.jsonl so we can stratify local eval without overfitting one repo."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT = ROOT / "experiments" / "00_inventory.md"


def patch_files(patch: str) -> list[str]:
    files = []
    for line in (patch or "").splitlines():
        if line.startswith("+++ b/"):
            files.append(line[6:])
    return files


def main() -> None:
    tasks_path = DATA / "tasks.jsonl"
    lines = [
        "# Dataset inventory",
        "",
        f"- data dir exists: {DATA.is_dir()}",
        f"- HARNESS_README.md: {(DATA / 'HARNESS_README.md').is_file()}",
        f"- sample_submission: {(DATA / 'sample_submission').is_dir()}",
        f"- tasks.jsonl: {tasks_path.is_file()}",
        "",
    ]
    if not tasks_path.is_file():
        lines.append("tasks.jsonl missing. Run `bash scripts/download_kaggle_data.sh` after adding Kaggle credentials.")
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text("\n".join(lines) + "\n")
        print(OUT.read_text())
        return

    repos: Counter[str] = Counter()
    n = 0
    n_files: list[int] = []
    patch_bytes: list[int] = []
    empty_hints = 0
    for raw in tasks_path.read_text().splitlines():
        if not raw.strip():
            continue
        row = json.loads(raw)
        n += 1
        repos[row.get("repo", "?")] += 1
        files = patch_files(row.get("patch", ""))
        n_files.append(len(files))
        patch_bytes.append(len(row.get("patch") or ""))
        if not (row.get("hints_text") or "").strip():
            empty_hints += 1

    lines += [
        f"- tasks: {n}",
        f"- empty hints_text: {empty_hints}",
        f"- median gold files touched: {sorted(n_files)[len(n_files)//2] if n_files else 0}",
        f"- median gold patch bytes: {sorted(patch_bytes)[len(patch_bytes)//2] if patch_bytes else 0}",
        "",
        "## Repos",
        "",
    ]
    for repo, c in repos.most_common():
        lines.append(f"- `{repo}`: {c}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n")
    print(OUT.read_text())


if __name__ == "__main__":
    main()
