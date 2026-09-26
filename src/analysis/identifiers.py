"""Issue-text identifiers for grep and graph lookup."""
from __future__ import annotations

import re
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
    "pull", "request", "description", "checklist", "added", "change", "changes",
    "github", "discussion", "summary", "import", "class", "self", "type",
    "file", "files", "code", "using", "also", "only", "into", "after", "before",
    "master", "speedup", "faster", "results", "table", "the", "and", "for",
    "not", "are", "was", "were",
}


def gold_source_files(patch: str) -> list[str]:
    out = []
    for line in (patch or "").splitlines():
        if not line.startswith("+++ b/"):
            continue
        p = line[6:]
        parts = Path(p).parts
        if "test" in parts or p.endswith("_test.py"):
            continue
        out.append(p)
    return out


def identifiers(text: str, limit: int = 16) -> list[str]:
    seen: list[str] = []

    def add(tok: str) -> None:
        t = tok.strip("`'\"()[]")
        if not t or len(t) < 3 or t.lower() in STOP:
            return
        if "/" in t or t.endswith(".py"):
            add(Path(t).stem)
            return
        if "." in t:
            for part in t.split("."):
                add(part)
            return
        if not IDENT.fullmatch(t):
            return
        if t.lower() in {x.lower() for x in seen}:
            return
        seen.append(t)

    for m in PY_PATH.findall(text or ""):
        add(m)
    for m in BACKTICK.findall(text or ""):
        add(m)
    for m in KEBAB.findall((text or "").lower()):
        add(m.replace("-", "_"))
    for m in TITLE_PHRASE.findall(text or ""):
        add("_".join(w.lower() for w in m.split()))
    for m in IDENT.findall(text or ""):
        if "_" not in m and not any(c.isupper() for c in m[1:]):
            continue
        add(m)
        if len(seen) >= limit:
            break
    if not seen:
        for m in IDENT.findall(text or ""):
            if len(m) < 6:
                continue
            add(m)
            if len(seen) >= 8:
                break
    return seen[:limit]
