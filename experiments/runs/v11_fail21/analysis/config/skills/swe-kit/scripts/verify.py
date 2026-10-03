"""Check your patch before submit_patch: one call that answers "is this ready?".

Usage: verify.py [TEST_FILE ...]   (no arguments: the tests that cover the changed modules are found automatically)

1. What changed (git), forbidden edits (tests, config) and stray new files.
2. Every changed module compiles and imports.
3. The old code you replaced that still exists elsewhere (a fix that must be applied in several places).
4. Review aids: other code calling the functions you changed, and the existing messages next to a message you added.
5. /tmp/repro.py, if it exists; if it passes, it is also run on the original code to check that it shows the bug.
6. The covering tests (tests changed with the same files in git history, tests importing the changed module or naming
   the changed functions, tests mentioning the names this task searched for). A failing test file is rerun on a clean
   copy of the original code, so only failures your change caused count.
Ends with "OK", "UNVERIFIED" (no test ran, or the repro does not show the bug) or "PROBLEMS" (repro still failing, new
test failures, import errors, forbidden/scratch files, or a replaced name still used elsewhere). Stdlib only; always
exits 0.
"""
import difflib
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
STRINGS = re.compile(r"'[^'\n]*'|\"[^\"\n]*\"")  # string literals on one line
MESSAGE = re.compile(r"\b(raise\s+\w+|warnings\.warn|warn|(?:logger|log|logging)\.\w+)\s*\(")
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


def is_test_file(rel):
    """A runnable pytest file: test_*.py / *_test.py, not benchmarks or helpers like tests/main.py."""
    base = rel.rsplit("/", 1)[-1]
    return ((base.startswith("test_") or base.endswith("_test.py")) and base.endswith(".py")
            and not re.search(r"(^|/)benchmarks?/", rel))


def search_terms(tmp):
    """(compound names, all words) from this task's find_code searches (its history file). Compound names are
    looked for in test code; every word of 4+ letters is matched against test file paths (test_header_params)."""
    try:
        with open(os.path.join(tmp, ".find_code_history"), encoding="utf-8") as fh:
            words = re.findall(r"[A-Za-z_][A-Za-z0-9_]{3,}", fh.read())
    except OSError:
        return [], []
    compound = sorted({w for w in words if "_" in w or any(c.isupper() for c in w[1:])})
    parts = set()
    for w in words:
        parts |= {p.lower() for p in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])", w) if len(p) >= 4}
    return compound, sorted(parts)


def find_tests(root, tmp, changed_src, diffs):
    """Test files that cover the changed code, best first: tests changed in the same commits as the changed
    files (the strongest signal), tests that import the changed module or name its changed functions, and
    tests that mention names this task searched for."""
    score = {}

    def add(rel, w):
        if is_test_file(rel) and os.path.isfile(os.path.join(root, rel)):
            score[rel] = score.get(rel, 0) + w
    for rel in changed_src:
        log = git(root, "log", "-n", "30", "--full-diff", "--format=@@%h", "--name-only", "--", rel)
        for commit in re.split(r"^@@\w+$", log, flags=re.M)[1:]:
            names = [f.strip() for f in commit.splitlines() if f.strip()]
            if len(names) <= 15:  # a sweeping commit (formatting, renames) says nothing about coverage
                for f in names:
                    add(f, 2)
    keys = []
    for rel in changed_src:
        mod = module_name(rel)
        last = mod.rsplit(".", 1)[-1]
        keys.append((mod, 3))
        if "." in mod:
            keys.append(("from %s import %s" % (mod.rsplit(".", 1)[0], last), 3))
        keys += [(n, 2) for n in diffs.get(rel, ([], [], set()))[2] if len(n) > 3]
    compound, words = search_terms(tmp)
    keys += [(t, 1) for t in compound]
    bases = {module_name(r).rsplit(".", 1)[-1] for r in changed_src}
    for rel in py_files(root):
        if not is_test_file(rel):
            continue
        text = read(root, rel)
        s = sum(w for k, w in keys if k in text)
        path_words = set(re.findall(r"[a-z]{4,}", rel.lower()))
        s += 2 * sum(1 for w in words if w in path_words or w + "s" in path_words)
        name = rel.rsplit("/", 1)[-1][:-3]
        if any(name in ("test_" + b, b + "_test") for b in bases):
            s += 5
        if s:
            add(rel, s)
    ranked = sorted(score.items(), key=lambda x: (-x[1], x[0]))
    return [r for r, _ in ranked[:5]]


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


def still_defined(text, name):
    """The changed file still defines, assigns, imports or takes `name` as a parameter: a local edit, not a rename."""
    n = re.escape(name)
    return bool(re.search(r"^\s*(?:async\s+)?(?:def|class)\s+%s\b|^\s*%s\s*(?::[^=\n]*)?=|^\s*%s\s*[:,)]"
                          r"|\bimport\b.*\b%s\b|\bdef\s+\w+\(.*\b%s\b|\b(?:for|as)\s+%s\b"
                          % (n, n, n, n, n, n), text, re.M))


class Original:
    """A clean checkout of HEAD (the original code), made on first use and removed at the end."""

    def __init__(self, root, tmp):
        self.root, self.tmp, self.path, self.failed = root, tmp, None, False

    def get(self):
        if self.path is None and not self.failed:
            base = tempfile.mkdtemp(prefix="verify_base_", dir=self.tmp if os.path.isdir(self.tmp) else None)
            os.rmdir(base)
            code, _ = run(["git", "worktree", "add", "--detach", "-f", base, "HEAD"], self.root, 30)
            self.path, self.failed = (base, False) if code == 0 else (None, True)
        return self.path

    def env(self):
        paths = [self.path] + ([os.path.join(self.path, "src")] if os.path.isdir(os.path.join(self.path, "src")) else [])
        return dict(os.environ, PYTHONPATH=os.pathsep.join(paths + [os.environ.get("PYTHONPATH", "")]).rstrip(os.pathsep))

    def close(self):
        if self.path:
            for cmd in (["git", "worktree", "remove", "--force", self.path], ["git", "worktree", "prune"]):
                try:
                    subprocess.run(cmd, cwd=self.root, capture_output=True, timeout=15)
                except (OSError, subprocess.SubprocessError):
                    pass


def baseline_failures(orig, ids):
    """Which of these tests also fail on the original code. Whole failing files are rerun, so collection errors (a
    missing optional dependency) and long failure lists compare correctly."""
    base = orig.get()
    if base is None:
        return None
    files = sorted({i.split("::")[0] for i in ids})
    _, _, failed, _ = pytest(base, files, 40, orig.env())
    return set(failed)


def normalized(out, *paths):
    for p in paths:
        if p:
            out = out.replace(p, "")
    return re.sub(r"0x[0-9a-fA-F]+|\d+\.\d+s", "", out).strip()


def callers(root, sources, diffs):
    """Call sites of the functions the patch changed, outside the changed lines (same change needed there?)."""
    out = []
    for rel, (_, added, names) in diffs.items():
        own = read(root, rel)
        funcs = [n for n in names if len(n) >= 5 and not n.startswith("__")
                 and re.search(r"^\s*(?:async\s+)?def\s+%s\b" % re.escape(n), own, re.M)]
        for name in sorted(funcs):
            sites = []
            pat = re.compile(r"\b%s\s*\(" % re.escape(name))
            for other in sources:
                text = read(root, other)
                if name not in text:
                    continue
                for i, l in enumerate(text.splitlines(), 1):
                    if pat.search(l) and not re.match(r"\s*(async\s+)?def\s", l) and l not in added:
                        sites.append("%s:%d" % (other, i))
            if 0 < len(sites) <= 12:
                out.append("%s: %s" % (name, ", ".join(sites[:6]) + (" ..." if len(sites) > 6 else "")))
    return out[:4]


def nearby_messages(root, diffs):
    """Existing raise/warn/log messages in the files where the patch added one: new messages should match them."""
    out = []
    for rel, (_, added, _) in diffs.items():
        new_msgs = [a.strip() for a in added if MESSAGE.search(a) and STRINGS.search(a)]
        if not new_msgs:
            continue
        lines = read(root, rel).splitlines()
        at = next((i for i, l in enumerate(lines) if l.strip() == new_msgs[0]), 0)
        kind = MESSAGE.search(new_msgs[0]).group(1).split("(")[0].split()[0]
        cands = [(abs(i - at), i, l.strip()) for i, l in enumerate(lines)
                 if l.strip() not in new_msgs and MESSAGE.search(l) and STRINGS.search(l) and kind in l]
        for _, i, l in sorted(cands)[:4]:
            out.append("%s:%d  %s" % (rel, i + 1, l[:120]))
    return out[:6]


def main(argv):
    root = find_root()
    tmp = sandbox_tmp(root)
    orig = Original(root, tmp)
    try:
        check(root, tmp, orig, argv)
    finally:
        orig.close()


def check(root, tmp, orig, argv):
    out, problems, notes, unverified = [], [], [], []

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
    # Rename-style change: a changed line swapped one compound name (snake_case / CamelCase) for another, but the
    # old name is still used in code elsewhere (sibling call sites, a multi-file rename).
    still = []
    for rel, (removed, added, _) in diffs.items():
        gone = set()
        for r in removed:
            pair = max(added, key=lambda a: difflib.SequenceMatcher(None, r.strip(), a.strip()).ratio(), default=None)
            if pair is None or difflib.SequenceMatcher(None, r.strip(), pair.strip()).ratio() < 0.6:
                continue
            code_part = STRINGS.sub("", r.split("#", 1)[0])
            names = {n for n in re.findall(r"\b[A-Za-z_]\w{4,}\b", code_part) if "_" in n.strip("_") or re.search(r"[a-z][A-Z]", n)}
            gone |= names - set(re.findall(r"\b[A-Za-z_]\w*\b", pair))
        own = read(root, rel)
        added_code = " ".join(STRINGS.sub("", a.split("#", 1)[0]) for a in added)
        for name in sorted(n for n in gone if not still_defined(own, n)
                           and not re.search(r"\b%s\b" % re.escape(n), added_code))[:4]:
            hits = []
            for other in sources:
                text = read(root, other)
                if name not in text:
                    continue
                for i, l in enumerate(text.splitlines(), 1):
                    code_l = STRINGS.sub("", l.split("#", 1)[0])
                    if (re.search(r"\b%s\b" % re.escape(name), code_l) and not re.match(r"\s*(def|class)\s", l)
                            and not re.match(r"\s*%s\s*[:=]" % re.escape(name), l)):
                        hits.append("%s:%d" % (other, i))
            if hits:
                still.append("`%s` (you replaced it in %s) is still used at %s%s"
                             % (name, rel, ", ".join(hits[:6]), " ..." if len(hits) > 6 else ""))
    if still:
        problems.append("possible missed sites; read each line and apply the same change if it is the same case: "
                        + "; ".join(still[:3]))

    # 4. review aids
    calls = callers(root, sources, diffs)
    if calls:
        notes.append("other code calls the functions you changed; check whether each call needs a matching change:\n   "
                     + "\n   ".join(calls))
    msgs = nearby_messages(root, diffs)
    if msgs:
        notes.append("you added a message; existing messages next to it (match their wording and format):\n   "
                     + "\n   ".join(msgs))

    # 5. repro
    repro = os.path.join(tmp, "repro.py")
    repro_same = False
    if os.path.isfile(repro):
        code, msg = run([PY, repro], root, 20)
        tail = "\n".join(msg.strip().splitlines()[-8:])
        out.append("Repro (/tmp/repro.py): %s\n%s" % ("timed out" if code is None else "exit %s" % code, tail))
        if code != 0:
            problems.append("the repro still fails (%s) after your change: the issue is not fixed yet, or "
                            "/tmp/repro.py itself is broken" % ("timed out" if code is None else "exit %s" % code))
        elif root not in read(tmp, "repro.py") and "/workspace" not in read(tmp, "repro.py") and left() > 45:
            base = orig.get()
            if base:
                code0, msg0 = run([PY, repro], base, 20, orig.env())
                if code0 == 0 and normalized(msg0, base, root) == normalized(msg, base, root):
                    repro_same = True
                    unverified.append("/tmp/repro.py gives the same result on the original code, so it does not show "
                                      "the bug and cannot confirm your fix")

    # 6. tests (arguments that are not test files are ignored)
    asked = [a.strip() for a in argv if a.strip()]
    targets = [a for a in asked if is_test_file(a.split("::")[0]) and os.path.isfile(os.path.join(root, a.split("::")[0]))]
    if asked and len(targets) < len(asked):
        notes.append("ignored arguments that are not test files: " + ", ".join(a for a in asked if a not in targets))
    targets = targets or find_tests(root, tmp, src_py, diffs)
    if not targets:
        unverified.append("no test file covers the changed modules")
    else:
        code, tout, failed, summary = pytest(root, targets, 50)
        out.append("Tests: %s -> %s" % (", ".join(targets), summary or ("timed out" if code is None else tout.strip()[-300:])))
        if code is None:
            unverified.append("the tests timed out")
        elif not re.search(r"\d+ (passed|failed)", summary):
            unverified.append("no test ran (%s)" % (summary or "no result"))
        elif failed:
            before = baseline_failures(orig, failed) if left() > 25 else None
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
    if problems:
        final = "PROBLEMS: " + " | ".join(problems)
    elif unverified:
        hints = []
        if repro_same:
            hints.append("Make /tmp/repro.py assert the behaviour the issue asks for (it must fail on the original "
                         "code), then run verify again.")
        if len(unverified) > int(repro_same):
            hints.append("Run verify again with the test files that cover your change as args (e.g. "
                         "[\"tests/test_x.py\"]).")
        final = "UNVERIFIED: " + "; ".join(unverified) + ". " + " ".join(hints)
    else:
        final = "OK: imports fine, %sno new test failures. Submit with submit_patch." % ("repro passes, " if os.path.isfile(repro) else "")
    print(text + "\n" + final)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as exc:  # never fail the tool call
        print("verify error: %s: %s" % (type(exc).__name__, exc))
    sys.exit(0)
