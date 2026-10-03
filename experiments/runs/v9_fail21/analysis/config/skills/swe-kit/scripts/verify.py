"""Check your patch before submit_patch: one call that answers "is this ready?".

Usage: verify.py [TEST_FILE ...]   (no arguments: the tests that cover the changed modules are found automatically)

1. What changed (git), forbidden edits (tests, config) and stray new files.
2. Every changed module compiles and imports.
3. The old code you replaced that still exists elsewhere (a fix that must be applied in several places).
4. /tmp/repro.py, if it exists.
5. The covering tests. A failing test is rerun on a clean copy of the original code, so the report separates
   failures your change caused from failures that were already there.
Ends with "OK: ..." or "PROBLEMS: ...". Stdlib only; always exits 0.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

DEADLINE = time.time() + 105  # the command limit is 120 s
# The interpreter run_command's `python` resolves to (the task environment), not whatever runs this script.
PY = shutil.which("python") or shutil.which("python3") or sys.executable
MAX_CHARS = 3500
TEST_DIRS = {"tests", "test", "testing"}
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", "env", "build", "dist", "site-packages",
             ".tox", ".nox", ".mypy_cache", ".pytest_cache", "docs", "doc", "docs_src", "examples", ".eggs"}
FORBIDDEN = re.compile(r"(^|/)(conftest\.py|pytest\.ini|pyproject\.toml|setup\.cfg|setup\.py|tox\.ini)$|^\.github/")
SCRATCH = re.compile(r"(^|/)(repro|reproduce|scratch|tmp|temp|debug|test_fix|check)[^/]*\.py$|^[^/]+\.(txt|log|orig|rej)$")


def _launcher_cwd():
    frame = sys._getframe(1)
    while frame is not None:
        cwd = frame.f_locals.get("_orig_cwd")
        if isinstance(cwd, str):
            return cwd
        frame = frame.f_back
    return None


def find_root():
    for cand in (_launcher_cwd(), os.environ.get("PWD"), "/workspace", os.getcwd()):
        if cand and os.path.isdir(os.path.join(cand, ".git")):
            return cand
    return os.environ.get("PWD") or "/workspace"


def sandbox_tmp(root):
    sibling = os.path.join(os.path.dirname(os.path.abspath(root)), "tmp")
    return sibling if os.path.isdir(sibling) else "/tmp"


def left():
    return max(1, int(DEADLINE - time.time()))


def run(cmd, cwd, timeout, env=None):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=min(timeout, left()),
                           env=env, errors="replace")
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return None, "timed out"
    except OSError as exc:
        return None, str(exc)


def git(root, *args):
    return run(["git", "-c", "core.fileMode=false", *args], root, 30)[1]


def is_test(rel):
    parts = rel.split("/")
    base = parts[-1]
    return (any(p in TEST_DIRS for p in parts[:-1]) or base.startswith("test_") or base.endswith("_test.py")
            or base == "conftest.py")


def module_name(rel):
    p = rel[:-3]
    if p.startswith("src/"):
        p = p[4:]
    if p.endswith("/__init__"):
        p = p[: -len("/__init__")]
    return p.replace("/", ".")


def py_files(root):
    out = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS and not d.startswith(".")]
        for f in fns:
            if f.endswith(".py") and not f.startswith("."):
                full = os.path.join(dp, f)
                out.append(os.path.relpath(full, root).replace("\\", "/"))
    return out


def read(root, rel):
    try:
        with open(os.path.join(root, rel), encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def diff_lines(root):
    """{file: (removed lines, added lines, changed function names)} from git diff -U0."""
    out, cur = {}, None
    for line in git(root, "diff", "-U0", "HEAD").splitlines():
        if line.startswith("+++ "):
            cur = line[6:] if line.startswith("+++ b/") else None
            if cur:
                out.setdefault(cur, ([], [], set()))
        elif cur and line.startswith("@@"):
            m = re.search(r"@@.*@@\s*(?:async\s+)?(?:def|class)\s+(\w+)", line)
            if m:
                out[cur][2].add(m.group(1))
        elif cur and line.startswith("-") and not line.startswith("---"):
            out[cur][0].append(line[1:])
        elif cur and line.startswith("+") and not line.startswith("+++"):
            out[cur][1].append(line[1:])
            m = re.match(r"\s*(?:async\s+)?(?:def|class)\s+(\w+)", line[1:])
            if m:
                out[cur][2].add(m.group(1))
    return out


def find_tests(root, changed_src, diffs):
    """Test files that import the changed modules or use the changed functions, best first."""
    keys = []
    for rel in changed_src:
        mod = module_name(rel)
        last = mod.rsplit(".", 1)[-1]
        keys.append((mod, 3))
        if "." in mod:
            pkg = mod.rsplit(".", 1)[0]
            keys.append(("from %s import %s" % (pkg, last), 3))
        keys += [(n, 1) for n in diffs.get(rel, ([], [], set()))[2] if len(n) > 3]
    scored = []
    bases = {module_name(r).rsplit(".", 1)[-1] for r in changed_src}
    for rel in py_files(root):
        if not is_test(rel) or rel.endswith("conftest.py"):
            continue
        text = read(root, rel)
        s = sum(w for k, w in keys if k in text)
        name = rel.rsplit("/", 1)[-1][:-3]
        if any(name in ("test_" + b, b + "_test") for b in bases):
            s += 5
        if s:
            scored.append((s, rel))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [r for _, r in scored[:4]]


def pytest(cwd, targets, timeout, env=None):
    code, out = run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", "-rfE",
                     "--no-header", *targets], cwd, timeout, env)
    failed = sorted(set(re.findall(r"^(?:FAILED|ERROR) (\S+?)(?: - .*)?$", out, re.M)))
    summary = next((l.strip("= ") for l in reversed(out.splitlines()) if re.search(r"\d+ (passed|failed|error)", l)), "")
    return code, out, failed, summary


def failure_excerpt(out, test_id, n=22):
    name = test_id.split("::")[-1]
    m = re.search(r"^_{3,} .*%s.* _{3,}$" % re.escape(name), out, re.M)
    if not m:
        return ""
    body = out[m.end():].split("\n_____", 1)[0].split("\n=====", 1)[0].split("\n----", 1)[0]
    lines = [l if len(l) <= 160 else l[:157] + "..." for l in body.strip("\n").splitlines() if l.strip()]
    return "\n".join(lines[-n:])


def baseline_failures(root, tmp, ids):
    """Which of these tests also fail on the original code (a clean checkout of HEAD)."""
    base = tempfile.mkdtemp(prefix="verify_base_", dir=tmp if os.path.isdir(tmp) else None)
    os.rmdir(base)
    code, out = run(["git", "worktree", "add", "--detach", "-f", base, "HEAD"], root, 30)
    if code != 0:
        return None
    try:
        paths = [base] + ([os.path.join(base, "src")] if os.path.isdir(os.path.join(base, "src")) else [])
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(paths + [os.environ.get("PYTHONPATH", "")]).rstrip(os.pathsep))
        _, _, failed, _ = pytest(base, ids, 40, env)
        return set(failed)
    finally:
        run(["git", "worktree", "remove", "--force", base], root, 20)
        run(["git", "worktree", "prune"], root, 10)


def main(argv):
    root = find_root()
    tmp = sandbox_tmp(root)
    out, problems, notes = [], [], []

    # 1. what changed
    status = [l for l in git(root, "status", "--porcelain", "--untracked-files=all").splitlines() if l.strip()]
    changed = [l[3:].strip().strip('"') for l in status]
    untracked = [l[3:].strip().strip('"') for l in status if l.startswith("??")]
    if not changed:
        print("No changes in the repository: the patch is empty. Make the fix before submitting.\nPROBLEMS: empty patch")
        return
    out.append("Changed files: " + ", ".join(changed[:12]) + (" ..." if len(changed) > 12 else ""))
    bad = [f for f in changed if (is_test(f) or FORBIDDEN.search(f)) and f not in untracked]
    if bad:
        problems.append("you edited test/config files (not allowed, revert them): " + ", ".join(bad))
    stray = [f for f in untracked if SCRATCH.search(f) or is_test(f)]
    if stray:
        problems.append("scratch/new test files in the repo (delete them, scratch belongs in /tmp): " + ", ".join(stray))
    other_new = [f for f in untracked if f not in stray]
    if other_new:
        notes.append("new files (keep only if the fix needs them): " + ", ".join(other_new))

    # 2. compiles and imports
    src_py = [f for f in changed if f.endswith(".py") and not is_test(f) and f not in stray
              and os.path.isfile(os.path.join(root, f))]
    for rel in src_py:
        code, msg = run([PY, "-m", "py_compile", rel], root, 20)
        if code != 0:
            problems.append("%s does not compile: %s" % (rel, msg.strip().splitlines()[-1] if msg.strip() else msg))
            continue
        mod = module_name(rel)
        code, msg = run([PY, "-c", "import %s" % mod], root, 25)
        if code not in (0, None):
            last = [l for l in msg.strip().splitlines() if l.strip()][-1:] or ["?"]
            problems.append("import %s fails: %s" % (mod, last[0][:200]))
    if src_py:
        out.append("Import check: %d changed module(s)" % len(src_py))

    # 3. old code still elsewhere
    diffs = diff_lines(root)
    leftovers = []
    sources = [f for f in py_files(root) if not is_test(f)]
    for rel, (removed, added, _) in diffs.items():
        added_set = {a.strip() for a in added}
        for r in removed:
            line = r.strip()
            if len(line) < 30 or line in added_set or line.startswith("#"):
                continue
            for other in sources:
                text = read(root, other)
                if line not in text:
                    continue
                for i, l in enumerate(text.splitlines(), 1):
                    if l.strip() == line:
                        leftovers.append("%s:%d  %s" % (other, i, line[:90]))
                        break
            if len(leftovers) >= 6:
                break
    if leftovers:
        notes.append("the code you replaced still exists here; check whether it needs the same change:\n   "
                     + "\n   ".join(leftovers[:6]))
    # a name you replaced in the changed lines but that is still used elsewhere (sibling call sites, renames)
    still = []
    for rel, (removed, added, _) in diffs.items():
        gone = set(re.findall(r"\b[A-Za-z_]\w{4,}\b", "\n".join(removed))) - set(re.findall(r"\b[A-Za-z_]\w*\b", "\n".join(added)))
        for name in sorted(gone)[:5]:
            hits = []
            for other in sources:
                text = read(root, other)
                if name not in text:
                    continue
                hits += ["%s:%d" % (other, i) for i, l in enumerate(text.splitlines(), 1)
                         if re.search(r"\b%s\b" % re.escape(name), l) and not re.match(r"\s*(def|class)\s", l)]
            if hits:
                still.append("`%s` (you replaced it in %s) is still used at %s%s"
                             % (name, rel, ", ".join(hits[:5]), " ..." if len(hits) > 5 else ""))
    if still:
        notes.append("check whether these places need the same change:\n   " + "\n   ".join(still[:4]))

    # 4. repro
    repro = os.path.join(tmp, "repro.py")
    if os.path.isfile(repro):
        code, msg = run([PY, repro], root, 20)
        tail = "\n".join(msg.strip().splitlines()[-8:])
        out.append("Repro (/tmp/repro.py): %s\n%s" % ("timed out" if code is None else "exit %s" % code, tail))

    # 5. tests
    targets = [a for a in argv if a.strip()] or find_tests(root, src_py, diffs)
    if not targets:
        notes.append("no test file imports the changed modules; pass test files as arguments to run them")
    else:
        code, tout, failed, summary = pytest(root, targets, 50)
        out.append("Tests: %s -> %s" % (", ".join(targets), summary or ("timed out" if code is None else tout.strip()[-300:])))
        if code is None:
            notes.append("the tests timed out; pass fewer test files")
        elif failed:
            before = baseline_failures(root, tmp, failed[:30]) if left() > 25 else None
            if before is None:
                problems.append("%d failing test(s) (could not compare with the original code): %s"
                                % (len(failed), ", ".join(failed[:5])))
                new = failed
            else:
                new = [f for f in failed if f not in before]
                old = [f for f in failed if f in before]
                if old:
                    notes.append("%d test(s) already failed before your change (not caused by you): %s"
                                 % (len(old), ", ".join(old[:4])))
                if new:
                    problems.append("%d test(s) pass on the original code but FAIL with your change: %s"
                                    % (len(new), ", ".join(new[:5])))
            if new:
                ex = failure_excerpt(tout, new[0])
                if ex:
                    out.append("First new failure (%s):\n%s" % (new[0], ex))

    text = "\n".join(out + ["Note: " + n for n in notes])
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS].rsplit("\n", 1)[0] + "\n[truncated]"
    final = ("PROBLEMS: " + " | ".join(problems)) if problems else \
        "OK: imports fine, no new test failures. Submit with submit_patch if the repro shows the issue is fixed."
    print(text + "\n" + final)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as exc:  # never fail the tool call
        print("verify error: %s: %s" % (type(exc).__name__, exc))
    sys.exit(0)
