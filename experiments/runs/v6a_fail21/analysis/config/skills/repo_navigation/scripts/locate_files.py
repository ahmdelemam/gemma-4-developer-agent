#!/usr/bin/env python3
"""Rank /workspace Python files by identifier hits from the issue text."""
from __future__ import annotations

import re
import sys
from collections import defaultdict
import os
from pathlib import Path

BACKTICK = re.compile(r"`([^`\n]{2,80})`")
PY_PATH = re.compile(r"\b([\w./-]+\.py)\b")
IDENT = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]{2,}\b")
KEBAB = re.compile(r"\b[a-z0-9]+(?:-[a-z0-9]+){1,}\b")
TITLE_PHRASE = re.compile(r"\b(?:[A-Z][a-z]+)(?:\s+[A-Z][a-z]+)+\b")
STOP = {
    "this", "that", "with", "from", "when", "have", "should", "would", "could",
    "test", "tests", "issue", "error", "return", "raise", "true", "false", "none",
    "http", "https", "json", "python", "please", "thanks", "expected", "actual",
    "pull", "request", "description", "checklist", "the", "and", "for", "not",
}

root = Path(os.environ.get("WORKSPACE_ROOT", "/workspace"))
text = " ".join(sys.argv[1:]).strip()
if not text or text == "-":
    text = sys.stdin.read()
if not text:
    print("usage: locate_files.py ISSUE_TOKENS_OR_TEXT")
    sys.exit(1)

tokens: list[str] = []


def add(tok: str) -> None:
    t = tok.strip("`'\"")
    if not t or t.lower() in STOP:
        return
    if t.endswith(".py"):
        t = Path(t).stem
    if t.lower() in {x.lower() for x in tokens}:
        return
    tokens.append(t)


for m in PY_PATH.findall(text):
    add(m)
    add(Path(m).stem)
for m in BACKTICK.findall(text):
    add(m)
for m in KEBAB.findall(text.lower()):
    add(m.replace("-", "_"))
for m in TITLE_PHRASE.findall(text):
    add("_".join(w.lower() for w in m.split()))
for m in IDENT.findall(text):
    if "_" not in m and not any(c.isupper() for c in m[1:]):
        continue
    add(m)
    if len(tokens) >= 16:
        break
if not tokens:
    for m in IDENT.findall(text):
        if len(m) < 6:
            continue
        add(m)
        if len(tokens) >= 8:
            break

issue_l = text.lower()
low = [t.lower() for t in tokens]
scores: dict[Path, int] = defaultdict(int)
samples: dict[Path, str] = {}
for path in root.rglob("*.py"):
    if ".git" in path.parts or "__pycache__" in path.parts:
        continue
    try:
        if path.stat().st_size > 400_000:
            continue
        blob = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        continue
    name = str(path.relative_to(root)).lower()
    s = sum(8 for t in low if t in name)
    stem = path.stem.lower()
    if len(stem) >= 5 and stem in issue_l:
        s += 20
    for part in re.split(r"[_\-]", stem):
        if len(part) >= 4 and part not in STOP and part in issue_l:
            s += 12
    blob_l = blob.lower()
    s += sum(1 for t in low if t in blob_l)
    if "docs" in path.parts and "docs_src" not in path.parts:
        continue
    if "test" in path.parts or path.name.startswith("test_"):
        s = max(1, s // 3) if s else 0
    if s:
        scores[path] += s
        for line in blob.splitlines():
            if any(t in line.lower() for t in low[:8]):
                samples[path] = line.strip()[:160]
                break

ranked = sorted(scores, key=lambda p: (-scores[p], str(p)))[:15]
print("tokens:", " ".join(tokens[:16]))
if not ranked:
    print("no hits")
    sys.exit(0)
for p in ranked:
    rel = p.relative_to(root)
    extra = samples.get(p, "")
    print(f"{scores[p]}\t{rel}\t{extra}")
