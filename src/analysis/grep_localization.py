#!/usr/bin/env python3
"""Recall of gold source files via identifier grep on snapshot tarballs."""
from __future__ import annotations

import json
import re
import sys
import tarfile
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from identifiers import gold_source_files, identifiers

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "data" / "tasks.jsonl"
SNAPS = ROOT / "data" / "snapshots"
OUT = ROOT / "experiments" / "06_grep_localization.md"


def stem_bonus(name: str, issue_l: str) -> int:
    stem = Path(name).stem.lower()
    bonus = 0
    if len(stem) >= 5 and stem in issue_l:
        bonus += 20
    for part in re.split(r"[_\-]", stem):
        if len(part) >= 4 and part in issue_l:
            bonus += 12
    return bonus


def rank_files(
    tgz: Path,
    tokens: list[str],
    issue_text: str,
    *,
    content: bool,
    limit_members: int = 50000,
) -> list[tuple[int, str]]:
    issue_l = (issue_text or "").lower()
    lowered = [t.lower() for t in tokens]
    scores: dict[str, int] = defaultdict(int)
    with tarfile.open(tgz) as tf:
        n = 0
        for m in tf:
            n += 1
            if n > limit_members:
                break
            name = m.name
            if not name.endswith(".py") or not m.isfile():
                continue
            low = name.lower()
            name_hits = sum(1 for t in lowered if t in low)
            bonus = stem_bonus(name, issue_l)
            if name_hits:
                scores[name] += name_hits * 8
            if bonus:
                scores[name] += bonus
            if not content:
                continue
            if not name_hits and not bonus:
                skip_body = any(
                    p in low.split("/")
                    for p in ("tests", "docs", "docs_src", "examples", "site-packages")
                )
                if skip_body:
                    continue
            if m.size and m.size > 200_000:
                continue
            if m.size and m.size > 80_000 and not name_hits and not bonus:
                continue
            try:
                f = tf.extractfile(m)
                if f is None:
                    continue
                blob = f.read().decode("utf-8", "ignore").lower()
            except Exception:
                continue
            c = sum(t in blob for t in lowered)
            if c:
                scores[name] += c
            if scores[name] and any(p in low.split("/") for p in ("tests", "docs")):
                scores[name] = max(1, scores[name] // 3)
    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    return [(s, p) for p, s in ranked]


def norm_member(member: str, gold: str) -> bool:
    m = member.replace("\\", "/").lower()
    g = gold.lower()
    return m.endswith("/" + g) or m.endswith(g) or g in m


def found(plist: list[str], gold: list[str], k: int) -> bool:
    top = plist[:k]
    return any(norm_member(p, g) for p in top for g in gold)


def main() -> None:
    rows = [json.loads(r) for r in TASKS.read_text().splitlines() if r.strip()]
    n = 0
    hit1 = hit5 = hit10 = any_hit = 0
    c_n = c_hit10 = fa_n = fa_hit10 = 0
    missing_snap = 0
    examples = []
    for row in rows:
        gold = gold_source_files(row.get("patch", ""))
        if not gold:
            continue
        n += 1
        tgz = SNAPS / f"{row['instance_id']}.tgz"
        stmt = row.get("problem_statement") or ""
        toks = identifiers(stmt)
        if not tgz.is_file():
            missing_snap += 1
            continue
        ranked = rank_files(tgz, toks, stmt, content=False)
        paths = [p for _, p in ranked]
        if found(paths, gold, 1):
            hit1 += 1
        if found(paths, gold, 5):
            hit5 += 1
        if found(paths, gold, 10):
            hit10 += 1
        if any(norm_member(p, g) for p in paths for g in gold):
            any_hit += 1
        elif len(examples) < 8:
            examples.append((row["instance_id"], gold[:3], toks[:8]))
        if tgz.stat().st_size < 45_000_000:
            c_n += 1
            cr = rank_files(tgz, toks, stmt, content=True)
            if found([p for _, p in cr], gold, 10):
                c_hit10 += 1
        else:
            fa_n += 1
            cr = rank_files(tgz, toks, stmt, content=True)
            if found([p for _, p in cr], gold, 10):
                fa_hit10 += 1
    md = [
        "# Grep localization (public 129)",
        "",
        f"- tasks with gold source files: {n}",
        f"- missing snapshots: {missing_snap}",
        f"- **path-only** gold in top 1: {hit1}/{n} ({100 * hit1 / max(n, 1):.0f}%)",
        f"- **path-only** gold in top 5: {hit5}/{n} ({100 * hit5 / max(n, 1):.0f}%)",
        f"- **path-only** gold in top 10: {hit10}/{n} ({100 * hit10 / max(n, 1):.0f}%)",
        f"- path-only gold anywhere in ranked hits: {any_hit}/{n} ({100 * any_hit / max(n, 1):.0f}%)",
        f"- **path+content** top 10 on snapshots <45MB (requests+httpx): {c_hit10}/{c_n} ({100 * c_hit10 / max(c_n, 1):.0f}%)",
        f"- **path+content** top 10 on larger snapshots (fastapi+rich, src files + name-hit docs/tests): {fa_hit10}/{fa_n} ({100 * fa_hit10 / max(fa_n, 1):.0f}%)",
        "",
        "Query = identifiers from issue (paths, backticks, title tokens).",
        "Graph cosine recall@10 was 31% with naive tokens; this is the grep/skill path.",
        "",
        "## Path-only misses (sample)",
        "",
    ]
    for iid, g, toks in examples:
        md.append(f"- `{iid}` gold={g} tokens={toks}")
    OUT.write_text("\n".join(md) + "\n")
    print(OUT.read_text())


if __name__ == "__main__":
    main()
