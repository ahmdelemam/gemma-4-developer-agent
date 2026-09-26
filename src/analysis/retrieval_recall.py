#!/usr/bin/env python3
"""Recall@10 of gold files using the host search_similar_code lookup (suffix embed)."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from identifiers import gold_source_files, identifiers as issue_identifiers

_EU = ROOT / ".venv/lib/python3.14/site-packages/swegemma/graph/embedding_utils.py"
_spec = importlib.util.spec_from_file_location("embedding_utils", _EU)
_eu = importlib.util.module_from_spec(_spec)
assert _spec.loader
_spec.loader.exec_module(_eu)
embed = _eu.embed
load_embeddings_from_npz = _eu.load_embeddings_from_npz

TASKS = ROOT / "data" / "tasks.jsonl"
OUT = ROOT / "experiments" / "04_retrieval_recall.md"


def main() -> None:
    hit = 0
    n = 0
    queries_used = 0
    for raw in TASKS.read_text().splitlines():
        if not raw.strip():
            continue
        row = json.loads(raw)
        gold = gold_source_files(row.get("patch", ""))
        if not gold:
            continue
        n += 1
        names = {Path(g).stem.lower() for g in gold}
        found = False
        short = row["repo"].split("/")[-1]
        npz = ROOT / "data" / "embeddings" / f"{short}_{row['base_commit']}.npz"
        if not npz.is_file():
            continue
        cache = load_embeddings_from_npz(str(npz))
        keys = list(cache.keys())
        mat = np.stack([cache[k] for k in keys]).astype(np.float32)
        mat /= np.linalg.norm(mat, axis=1, keepdims=True) + 1e-8
        for tok in issue_identifiers(row.get("problem_statement") or ""):
            queries_used += 1
            q = embed(
                tok,
                row["repo"],
                embeddings_dir=str(ROOT / "data" / "embeddings"),
                base_commit=row["base_commit"],
            )
            if q is None:
                continue
            q = np.asarray(q, dtype=np.float32)
            q /= np.linalg.norm(q) + 1e-8
            idx = np.argsort(-(mat @ q))[:10]
            blob = " ".join(keys[i] for i in idx).lower()
            if any(s in blob for s in names):
                found = True
                break
        if found:
            hit += 1
    OUT.write_text(
        f"# Retrieval recall (host get_similar_nodes)\n\n"
        f"- tasks with gold source files: {n}\n"
        f"- hit if any issue identifier's top-10 similar nodes mention a gold stem: {hit}/{n} ({100*hit/max(n,1):.0f}%)\n"
        f"- identifier queries issued: {queries_used}\n"
        f"- lookup is suffix/key match then cosine; English sentences will miss.\n"
        f"- identifier extractor: paths, backticks, title tokens (same as grep loc).\n"
    )
    print(OUT.read_text())


if __name__ == "__main__":
    main()
