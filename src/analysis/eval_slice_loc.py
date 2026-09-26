#!/usr/bin/env python3
"""Gold-file rank on EVAL_TASK_IDS snapshots (CPU). No model, no submit."""
from __future__ import annotations

import json
import os
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grep_localization import found, rank_files
from identifiers import gold_source_files, identifiers

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "data" / "tasks.jsonl"
SNAPS = ROOT / "data" / "snapshots"
OUT = ROOT / "experiments" / "18_eval_slice_loc.md"
IDS = [
    x.strip()
    for x in os.environ.get(
        "EVAL_TASK_IDS",
        "httpx_3672,requests_7505,requests_7309,rich_4070,rich_3675,fastapi_15589,fastapi_15280",
    ).split(",")
    if x.strip()
]


def main() -> None:
    by_id = {}
    for line in TASKS.read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        by_id[row["instance_id"]] = row

    lines = [
        "# Colab eval-slice localization (no GPU)",
        "",
        "Rank gold source files with the same identifier + path/content scorer the agent is told to emulate.",
        "Need ≥2/7 fail2pass on Colab to justify a submit; this only checks whether grep can see the gold file.",
        "",
        "| task | gold | tokens | path@10 | content@10 |",
        "|---|---|---|---|---|",
    ]
    ok_p = ok_c = 0
    for tid in IDS:
        row = by_id[tid]
        gold = gold_source_files(row.get("patch", ""))
        stmt = row.get("problem_statement") or ""
        toks = identifiers(stmt)
        tgz = SNAPS / f"{tid}.tgz"
        ranked_p = rank_files(tgz, toks, stmt, content=False)
        ranked_c = rank_files(tgz, toks, stmt, content=True)
        hp = found([p for _, p in ranked_p], gold, 10)
        hc = found([p for _, p in ranked_c], gold, 10)
        ok_p += int(hp)
        ok_c += int(hc)
        topc = ", ".join(Path(p).name for _, p in ranked_c[:3])
        lines.append(
            f"| `{tid}` | `{gold}` | `{toks[:8]}` | {hp} | {hc} ({topc}) |"
        )
    lines += [
        "",
        f"path@10: **{ok_p}/{len(IDS)}**  content@10: **{ok_c}/{len(IDS)}**",
        "",
        "If content@10 is high and Colab still fails, the model is not grepping or not editing the right hunk.",
    ]
    OUT.write_text("\n".join(lines) + "\n")
    print(OUT.read_text())


if __name__ == "__main__":
    main()
