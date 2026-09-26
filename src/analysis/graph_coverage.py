#!/usr/bin/env python3
"""How often gold-patched symbols exist in the official graphs (async miss rate)."""
from __future__ import annotations

import ast
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "data" / "tasks.jsonl"
GRAPHS = ROOT / "data" / "graphs"
OUT = ROOT / "experiments" / "03_graph_coverage.md"


def gold_files(patch: str) -> list[str]:
    files = []
    for line in (patch or "").splitlines():
        if line.startswith("+++ b/"):
            p = line[6:]
            if "test" in Path(p).parts or Path(p).name.startswith("test_") or Path(p).name.endswith("_test.py"):
                continue
            files.append(p)
    return files


def graph_nodes(repo: str, base_commit: str) -> set[str]:
    short = repo.split("/")[-1]
    p = GRAPHS / f"{short}_{base_commit}.json"
    if not p.is_file() or p.stat().st_size < 100:
        return set()
    data = json.loads(p.read_text())
    return {n.get("id") or n.get("name") or "" for n in data.get("nodes", [])}


def main() -> None:
    n = 0
    has_graph = 0
    file_in_node_text = 0
    empty = 0
    repos = Counter()
    for raw in TASKS.read_text().splitlines():
        if not raw.strip():
            continue
        row = json.loads(raw)
        n += 1
        gid = row["instance_id"]
        nodes = graph_nodes(row["repo"], row["base_commit"])
        if not nodes:
            empty += 1
            continue
        has_graph += 1
        names = {Path(f).stem for f in gold_files(row.get("patch", ""))}
        blob = " ".join(nodes).lower()
        if any(s.lower() in blob for s in names if s):
            file_in_node_text += 1
        repos[row["repo"]] += 1
    OUT.write_text(
        "\n".join(
            [
                "# Graph coverage vs gold patches",
                "",
                f"- tasks: {n}",
                f"- missing/empty graph file: {empty}",
                f"- graphs present: {has_graph}",
                f"- gold source stem appears in some node id: {file_in_node_text}/{has_graph}",
                "",
                "Node ids are qualified symbols, not paths. Filename-in-graph is a weak proxy;",
                "async defs are known absent. Agents must grep for async and docs_src files.",
                "",
            ]
        )
    )
    print(OUT.read_text())


if __name__ == "__main__":
    main()
