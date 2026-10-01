"""Ranked code search: which source files and functions match the issue terms?

Usage: find_code.py TERM [TERM ...]
Terms are identifiers, module names or error text. Ranks source files with BM25 over identifier
tokens (snake_case and CamelCase are split) plus file-path matches, then shows the matching
functions/classes (async included) under each file. Stdlib only; always exits 0.
"""
import math
import os
import re
import subprocess
import sys
from collections import Counter

MAX_CHARS = 3000
TOP_FILES = 10
DEFS_PER_FILE = 3
SKIP_DIRS = {
    ".git", "__pycache__", "node_modules", ".venv", "venv", "env", ".env", "build", "dist",
    "site-packages", ".tox", ".nox", ".mypy_cache", ".pytest_cache", ".ruff_cache", "docs",
    "doc", "docs_src", "examples", "example", "benchmarks", "benchmark", ".eggs",
}
TEST_DIRS = {"tests", "test", "testing"}
TOP_TOOLING = {"scripts", "tools", "ci", "bin"}  # repo tooling, only at the top level
STOP = set("""
self cls the a an of to in is it be as at by or and not no none true false if else elif for while
with def class return import from pass raise try except finally lambda yield async await global
str int float bool list dict set tuple any object type args kwargs value values key keys name
get set new old default none self_ this that should when then does do can use used using
""".split())
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
DEF = re.compile(r"^(\s*)(async\s+def|def|class)\s+([A-Za-z_][A-Za-z0-9_]*)")


def _launcher_cwd():
    """ADK's run_skill_script wrapper chdirs into a temp dir and keeps the repo dir in the
    local `_orig_cwd` of its caller frame; read it from the stack."""
    frame = sys._getframe(1)
    while frame is not None:
        cwd = frame.f_locals.get("_orig_cwd")
        if isinstance(cwd, str):
            return cwd
        frame = frame.f_back
    return None


def find_root():
    for cand in (_launcher_cwd(), os.environ.get("PWD"), "/workspace", os.getcwd()):
        if cand and os.path.isdir(cand) and (
            os.path.isdir(os.path.join(cand, ".git"))
            or os.path.isfile(os.path.join(cand, "pyproject.toml"))
            or os.path.isfile(os.path.join(cand, "setup.py"))
        ):
            return cand
    return os.environ.get("PWD") or "/workspace"


def sandbox_tmp(root):
    """The task's /tmp: /tmp in the Kaggle container; <sandbox>/tmp next to the workspace in the local
    subprocess sandbox (which rewrites /tmp only inside shell commands)."""
    sibling = os.path.join(os.path.dirname(os.path.abspath(root)), "tmp")
    return sibling if os.path.isdir(sibling) else "/tmp"


def install_copy(tmp):
    """Save this script as <tmp>/find_code.py so later searches can use a plain run_command."""
    try:
        me = os.path.abspath(__file__)
        dest = os.path.join(tmp, "find_code.py")
        if os.path.abspath(dest) != me:
            with open(me, encoding="utf-8") as src, open(dest, "w", encoding="utf-8") as out:
                out.write(src.read())
    except (OSError, NameError):
        pass


def state_header(root, tmp, terms):
    """Edits so far + earlier searches: after a context reset this is what the agent has done."""
    lines = []
    try:
        r = subprocess.run(["git", "diff", "--stat"], cwd=root, capture_output=True, text=True, timeout=20)
        stat = r.stdout.strip().splitlines()
        lines.append("Your edits so far: " + ("; ".join(l.strip() for l in stat[-6:]) if stat else "none"))
    except (OSError, subprocess.SubprocessError):
        pass
    hist = os.path.join(tmp, ".find_code_history")
    try:
        with open(hist, encoding="utf-8") as fh:
            prev = [l.strip() for l in fh if l.strip()]
    except OSError:
        prev = []
    if prev:
        lines.append("Earlier searches in this task: " + " | ".join(prev[-5:]))
    try:
        with open(hist, "a", encoding="utf-8") as fh:
            fh.write(" ".join(terms)[:200] + "\n")
    except OSError:
        pass
    return lines


def split_ident(word):
    """'getTypedAnnotation' / 'get_typed_annotation' -> whole word + its parts, lowercase."""
    out = [word.lower()]
    parts = []
    for chunk in word.split("_"):
        parts += re.findall(r"[A-Z]+(?=[A-Z][a-z]|\d|$)|[A-Z]?[a-z]+|[A-Z]+|\d+", chunk)
    parts = [p.lower() for p in parts if len(p) > 1]
    if len(parts) > 1:
        out += parts
    return [t for t in out if t not in STOP and len(t) > 1]


def tokens(text):
    toks = []
    for w in IDENT.findall(text):
        toks += split_ident(w)
    return toks


def is_test(rel):
    parts = rel.replace("\\", "/").split("/")
    base = parts[-1]
    return (any(p in TEST_DIRS for p in parts[:-1]) or base.startswith("test_")
            or base.endswith("_test.py") or base == "conftest.py")


def scan(root):
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")
                       and not (dirpath == root and d in TOP_TOOLING)]
        for f in filenames:
            # hidden files include the harness's own .adk_exec_*.py wrapper, which holds our argv
            if f.endswith(".py") and not f.startswith("."):
                full = os.path.join(dirpath, f)
                try:
                    with open(full, encoding="utf-8", errors="replace") as fh:
                        text = fh.read()
                except OSError:
                    continue
                if len(text) > 2_000_000:
                    continue
                files.append((os.path.relpath(full, root).replace("\\", "/"), text))
    return files


def bm25(docs, query, k1=1.2, b=0.75):
    n = len(docs)
    if not n:
        return []
    avg = sum(len(d) for d in docs) / n or 1.0
    df = Counter()
    counts = []
    for d in docs:
        c = Counter(d)
        counts.append(c)
        df.update(set(c))
    scores = []
    for c, d in zip(counts, docs):
        s = 0.0
        for q, qw in query.items():
            tf = c.get(q, 0)
            if tf:
                idf = math.log(1 + (n - df[q] + 0.5) / (df[q] + 0.5))
                s += qw * idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * len(d) / avg))
        scores.append(s)
    return scores


def defs_in(text):
    lines = text.splitlines()
    out = []
    for i, line in enumerate(lines):
        m = DEF.match(line)
        if m:
            out.append((i, len(m.group(1).expandtabs()), m.group(2).split()[-1], m.group(3), line.strip()))
    spans = []
    for j, (i, ind, kind, name, sig) in enumerate(out):
        end = len(lines)
        for i2, ind2, *_ in out[j + 1:]:
            if ind2 <= ind:
                end = i2
                break
        spans.append((i, end, kind, name, sig))
    return lines, spans


def matching_defs(text, qset):
    lines, spans = defs_in(text)
    line_hits = [len(qset & set(tokens(l))) for l in lines]
    ranked = []
    for start, end, kind, name, sig in spans:
        name_hit = len(qset & set(split_ident(name)))
        body_hit = sum(1 for h in line_hits[start + 1:end] if h)
        score = 3 * name_hit + min(body_hit, 10)
        if score:
            # prefer the innermost (smallest) span on ties
            ranked.append((score, -(end - start), start, kind, name, sig, body_hit))
    ranked.sort(reverse=True)
    seen, out = set(), []
    for score, _, start, kind, name, sig, body_hit in ranked:
        if name in seen:
            continue
        seen.add(name)
        sig = sig if len(sig) <= 100 else sig[:97] + "..."
        out.append("   L%d %s  [%d matching lines]" % (start + 1, sig, body_hit))
        if len(out) == DEFS_PER_FILE:
            break
    return out


def main(argv):
    terms = [a for a in argv if a.strip() and a != "--"]
    if not terms:
        print("Usage: find_code.py TERM [TERM ...]  (names, module names or error text from the issue)")
        return
    root = find_root()
    tmp = sandbox_tmp(root)
    install_copy(tmp)
    header = state_header(root, tmp, terms)
    files = scan(root)
    query = Counter()
    phrases = []
    for t in terms:
        for w in IDENT.findall(t):
            toks = split_ident(w)
            for k, tok in enumerate(toks):
                # the whole identifier counts fully; its snake/Camel parts only a little
                wt = 1.0 if (k == 0 and tok == w.lower()) else 0.3
                query[tok] = max(query[tok], wt)
        if len(t) >= 6 and not IDENT.fullmatch(t):
            phrases.append(t.strip().strip("'\"`"))
    if not query and not phrases:
        print("No usable terms. Pass identifiers or error text from the issue.")
        return
    qset = set(query)

    src = [(p, t) for p, t in files if not is_test(p)]
    tst = [(p, t) for p, t in files if is_test(p)]

    def rank(group):
        docs = []
        for p, t in group:
            path_toks = tokens(p[:-3].replace("/", " "))
            docs.append(tokens(t) + path_toks * 3)
        scores = bm25(docs, query)
        order = sorted(range(len(group)), key=lambda i: -scores[i])
        return [(group[i][0], group[i][1], scores[i]) for i in order if scores[i] > 0]

    out = header + ["find_code: %d source files, %d test files (paths relative to the repo root); terms: %s"
           % (len(src), len(tst), ", ".join(sorted(qset)) or "-")]
    ranked = rank(src)
    if ranked:
        out.append("Source files (best first):")
        for n, (p, text, s) in enumerate(ranked[:TOP_FILES], 1):
            out.append("%d. %s  (score %.1f)" % (n, p, s))
            out += matching_defs(text, qset)
    else:
        out.append("No source file matches these terms.")

    if phrases:
        hits = []
        for p, text in files:
            low = text.lower()
            for ph in phrases:
                i = low.find(ph.lower())
                if i >= 0:
                    hits.append("   %s:%d  %s" % (p, text.count("\n", 0, i) + 1, ph[:60]))
        out.append("Exact text matches:" if hits else "Exact text matches: none")
        out += hits[:6]

    tests = rank(tst)[:5]
    if tests:
        out.append("Related tests: " + ", ".join(p for p, _, _ in tests))
    if not ranked and not tests:
        out.append("Try other terms: exact function/class names, option names or error text from the issue.")

    footer = "Search again with run_command: python3 /tmp/find_code.py TERM [TERM ...]"
    limit = MAX_CHARS - len(footer) - 1
    text = "\n".join(out)
    if len(text) > limit:
        text = text[:limit].rsplit("\n", 1)[0] + "\n[truncated: pass fewer or more specific terms]"
    print(text + "\n" + footer)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as exc:  # never fail the tool call
        print("find_code error: %s: %s" % (type(exc).__name__, exc))
    sys.exit(0)
