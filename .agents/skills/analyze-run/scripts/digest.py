#!/usr/bin/env python3
"""Turn an eval run (experiments/runs/<run_id>/) into compact, evidence-rich digests for analysis.

Each task bundle is 50-600 KB of JSON (every LLM request/response). This script reduces it to what
an analyst needs: per-step actions and results, malformed tool calls, compactions, budget use,
localization against the gold patch, and which hidden tests failed. It never judges *why* a task
failed; it prepares evidence and rule-based labels that the analyst confirms or overrides.

    python digest.py summary <run>            # writes <run>/analysis/{summary.md,summary.json,tasks/*.md}
    python digest.py task <run> <instance_id> # prints one task digest (also written by summary)
    python digest.py grep <run> <regex> [--field action|result|thought|all]
    python digest.py compare <run_a> <run_b>  # per-task flips + config diff

<run> is a run id (looked up like the score page does) or a path to a run dir.
Source of truth is `llm_calls` (raw requests/responses), not `trace.entries`: calls that fail
argument validation inside ADK never reach the trace, so the trace under-counts them.

It also reports the fix-plan metrics (M1) - workspace edits made via run_command, runaway
completions, hung calls, zero-count ranked searches and no-bug conclusions - the numbers the v15
root-cause fixes (plan: v15_failure_root-cause_fixes) are validated against.
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src"))
try:  # reuse the score page's run lookup (Drive + experiments/runs)
    from eval.run_store import _run_dir as _store_run_dir  # type: ignore
except Exception:  # pragma: no cover - digest must still work outside the repo
    _store_run_dir = None

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REQUIRED = {
    "run_command": {"command"},
    "read_file": {"filepath"},
    "edit_file": {"filepath", "old_string", "new_string"},
    "write_file": {"filepath", "content"},
    "submit_patch": set(),
    "get_status": set(),
    "get_code_neighbors": {"node"},
    "search_similar_code": {"query"},
    "get_code_subgraph": {"nodes"},
}
OPTIONAL = {
    "read_file": {"start_line", "end_line"},
    "edit_file": {"allow_multiple"},
    "get_code_neighbors": {"edge_type", "max_neighbors"},
    "search_similar_code": {"k"},
    "run_command": {"timeout", "cwd"},
}
SUMMARY_REQ = "The following is a conversation history"
CONTEXT_PREFIX = "For context:"
NUDGE_RE = re.compile(r"please continue|you did not call|no tool call|truncat|cut off", re.I)
TEST_PATH_RE = re.compile(r"(^|/)(tests?|testing)/|(^|/)test_[^/]*\.py$|_test\.py$|conftest\.py$")
# Hidden-test errors caused by the eval sandbox, not by the agent's patch. Extend when a new one shows up.
ENV_SIGNATURES = [
    (re.compile(r"ModuleNotFoundError: No module named '(dirty_equals|inline_snapshot|pytest_httpbin|httpbin|trio|anyio|respx)"), "missing test dependency"),
    (re.compile(r"Router\.__init__\(\) got an unexpected keyword argument 'on_(startup|shutdown)'"), "starlette>=1 in sandbox (fastapi tests need <1)"),
]
MANGLED_VALUE_RE = re.compile(r'<\|"\|>|["`]\s*,\s*[a-z_]+\s*:|^[a-z_]+\s*:\s*$|\\",|`$')
FORBIDDEN_RE = re.compile(r"(^|/)(conftest\.py|pytest\.ini|pyproject\.toml|setup\.cfg|setup\.py|tox\.ini)$|^\.github/")

# Tests that fail on the sandbox's dependency versions, not on any correct patch: Pygments >= 2.20
# renders different ANSI styles, so rich's syntax/markdown snapshots fail for any patch, and
# test_input_password needs a tty (v15 census + gold-patch oracle, issue #11). `measurement:pygments`
# = target_failed is empty and every failing test is in this set.
PYGMENTS_TESTS = {
    "test_blank_lines", "test_option_no_wrap", "test_python_render", "test_python_render_indent_guides",
    "test_python_render_simple", "test_python_render_simple_indent_guides",
    "test_python_render_simple_passing_lexer_instance", "test_syntax_highlight_ranges",
    "test_inline_code", "test_markdown_render", "test_partial_table", "test_table_with_empty_cells",
    "test_input_password",
}
# "no bug / already works" conclusions in a task's final text (v15: 8+ of the 21 empty patches).
NO_BUG_RE = re.compile(
    r"already\b[^.]{0,50}\b(implemented|fixed|exists?|works?|handles?|produces?|supports?|correct|present|done)"
    r"|(works|working|behaves?|functions?)\s+as\s+(intended|expected|designed)"
    r"|functioning as (intended|expected)"
    r"|no (clear |specific |concrete |actual |real )?(bug|failure|failing|issue|problem)"
    r"|not (a |the )?bug|not reproducible|cannot reproduce|can't reproduce"
    r"|(unable|could not|did not|failed) to (find|identify|reproduce|locate)[^.]{0,60}(bug|failure|failing|issue|reproduc)"
    r"|no changes? (were|was) made"
    r"|appears? to be (correct|working|fine|functioning)"
    r"|did not (reproduce|show a clear failure)",
    re.I)
HUNG_SECONDS = 250
SCRATCH_PATH_RE = re.compile(r"^/tmp/|^/dev/|^/workspace/tmp/")


# --------------------------------------------------------------------------- loading

def run_dir(ref: str) -> Path:
    p = Path(ref)
    if (p / "manifest.json").is_file():
        return p
    if _store_run_dir:
        d = _store_run_dir(ref)
        if d:
            return d
    d = ROOT / "experiments" / "runs" / ref
    if (d / "manifest.json").is_file():
        return d
    sys.exit(f"run not found: {ref}")


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_json(text: object) -> object:
    """Tool results are JSON inside JSON ({"result": "{...}"}); unwrap as far as it goes."""
    for _ in range(3):
        if not isinstance(text, str):
            return text
        try:
            text = json.loads(text)
        except (json.JSONDecodeError, ValueError):
            return text
        if isinstance(text, dict) and set(text) == {"result"}:
            text = text["result"]
    return text


def clip(s: object, n: int) -> str:
    s = "" if s is None else str(s)
    s = s.replace("\r", "")
    return s if len(s) <= n else s[: n - 20] + f" …[+{len(s) - n + 20} chars]"


def one_line(s: object, n: int) -> str:
    return clip(re.sub(r"\s+", " ", "" if s is None else str(s)).strip(), n)


def ts(s: str | None) -> float | None:
    try:
        return dt.datetime.fromisoformat(str(s)).timestamp()
    except (TypeError, ValueError):
        return None


def patch_files(patch: str) -> list[str]:
    files = re.findall(r"^\+\+\+ b/(\S+)", patch or "", re.M)
    files += [a for a, b in re.findall(r"^--- a/(\S+)\n\+\+\+ (/dev/null)", patch or "", re.M)]
    return sorted(set(files))


def patch_size(patch: str) -> tuple[int, int]:
    add = sum(1 for l in (patch or "").splitlines() if l.startswith("+") and not l.startswith("+++"))
    rem = sum(1 for l in (patch or "").splitlines() if l.startswith("-") and not l.startswith("---"))
    return add, rem


def norm_path(p: str) -> str:
    p = (p or "").strip().strip("'\"")
    p = re.sub(r"^(/workspace/|\./|/)", "", p)
    return p


# --------------------------------------------------------------------------- steps

def classify_command(cmd: str) -> str:
    c = cmd.strip()
    if re.search(r"\bpip3? install\b|\bpython -m pip install\b", c):
        return "pip-install"
    if re.search(r"\bpytest\b", c):
        return "test"
    if "py_compile" in c or "compileall" in c:
        return "compile"
    if re.search(r"cat\s*>+\s*/tmp/\S+\s*<<", c):
        return "write-scratch"
    if re.search(r"cat\s*>+\s*\S+\s*<<|tee\s+\S+\s*<<", c):
        return "write-source"
    if re.search(r"^\s*(python3?|timeout \d+ python3?)\s+(/tmp/|-c)", c):
        return "run-script"
    if re.search(r"^\s*git\s+(status|diff|log|show)", c) or c.startswith("git "):
        return "git-" + (c.split()[1] if len(c.split()) > 1 else "")
    if re.search(r"\b(sed|awk|perl)\b.*\s-i\b|\bsed -i\b", c):
        return "inplace-edit"
    if re.search(r"^\s*(grep|rg|git grep|find|ls|tree)\b", c) or re.search(r"\|\s*grep\b", c):
        return "search"
    if re.search(r"^\s*(cat|head|tail|sed -n|nl|wc)\b", c):
        return "view"
    if re.search(r"^\s*python3?\b", c):
        return "run-script"
    if re.search(r"^\s*(rm|mv|cp|mkdir)\b", c):
        return "fs"
    return "other"


def _looks_like_path(p: str) -> bool:
    return bool(re.fullmatch(r"[\w./-]+", p or "")) and ("/" in p or "." in p)


def _non_scratch_path(p: str) -> bool:
    p = (p or "").strip().strip("'\"")
    return _looks_like_path(p) and not SCRATCH_PATH_RE.match(p) and p != "/dev/null"


def shell_edit_kind(cmd: str) -> str:
    """The workspace edit a run_command performs ("" when it only reads or writes scratch files).

    v15: every edit went through run_command, so without this `first_edit_call`, `edits` and every
    edit-budget metric read as zero (issue #25).
    """
    c = cmd or ""
    if re.search(r"\bsed\b[^\n|;&]*\s-i\b", c):
        return "sed -i"
    if re.search(r"\bpatch\b[^\n|;&]*\s-p\d*\b", c):
        return "patch -p"
    for mm in re.finditer(r"\b(?:cat|tee)\s+>+\s*(\S+)\s*<<", c):
        if _non_scratch_path(mm.group(1)):
            return "heredoc > file"
    if "write_text(" in c or re.search(r"open\(\s*['\"][^'\"]+['\"]\s*,\s*['\"]w", c):
        for pp in re.findall(r"[\"\']([\w./-]+\.[A-Za-z]\w*)[\"\']", c):
            if _non_scratch_path(pp):
                return "python write_text"
    m = re.search(r"python3?\s+(/tmp/\S+\.py)\s+(\S+)", c)
    if m and _non_scratch_path(m.group(2)) and not m.group(2).endswith(".txt"):
        return "patch script"
    return ""


def only_zero_counts(text: str) -> bool:
    """A ranked grep whose whole output is ':0' lines: a miss that printed as a result."""
    text = re.sub(r"…\[\+\d+ chars\]$", "", (text or "").strip())
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    return bool(lines) and all(l.endswith(":0") for l in lines)


def gold_created_files(patch: str) -> set[str]:
    """Files a gold patch creates: `--- /dev/null` pairs, or `@@ -0,0` hunks on a plain a/b pair."""
    out: set[str] = set()
    prev, cur = "", None
    for line in (patch or "").splitlines():
        if line.startswith("+++ b/"):
            cur = line[6:].strip()
            if prev.startswith("--- /dev/null"):
                out.add(cur)
        elif line.startswith("@@ -0,0 ") and cur:
            out.add(cur)
        prev = line
    return out


def action_summary(name: str, args: object) -> str:
    if not isinstance(args, dict):
        return f"{name}(<unparsed> {one_line(args, 200)})"
    if name == "run_command":
        return f"$ {clip(args.get('command', ''), 400)}"
    if name == "read_file":
        rng = ""
        if args.get("start_line") or args.get("end_line"):
            rng = f" L{args.get('start_line', '')}-{args.get('end_line', '')}"
        return f"read {args.get('filepath', '?')}{rng}"
    if name == "edit_file":
        old, new = str(args.get("old_string", "")), str(args.get("new_string", ""))
        return (f"edit {args.get('filepath', '?')} old={len(old.splitlines())}L/{len(old)}c "
                f"new={len(new.splitlines())}L/{len(new)}c")
    rest = {k: v for k, v in args.items()}
    return f"{name}({one_line(json.dumps(rest), 200) if rest else ''})"


def result_summary(name: str, raw: object) -> tuple[str, str, dict]:
    """(status, short text, parsed dict) for a tool result."""
    parsed = parse_json(raw)
    if not isinstance(parsed, dict):
        return "raw", one_line(parsed, 300), {}
    if "error" in parsed and "status" not in parsed:
        return "adk-error", one_line(parsed["error"], 300), parsed
    st = parsed.get("status", "?")
    if st == "error":
        msg = parsed.get("error_message") or parsed.get("error") or ""
        det = parsed.get("details") if isinstance(parsed.get("details"), dict) else {}
        if det:
            out = ((det.get("stdout") or "") + " " + (det.get("stderr") or "")).strip()
            msg = f"{msg} [exit={det.get('exit_code')}] {out}".strip() if out or not msg else f"{msg} [exit={det.get('exit_code')}]"
        return "error", f"{parsed.get('error_type', 'error')}: {one_line(msg, 500) or '(empty message)'}", parsed
    if name == "run_command":
        out = (parsed.get("stdout") or "") + (("\n[stderr] " + parsed["stderr"]) if parsed.get("stderr") else "")
        code = parsed.get("exit_code")
        return f"exit={code}", clip(out.strip(), 700), parsed
    if name == "read_file":
        content = parsed.get("content") or ""
        lines = content.count("\n") + 1 if content else 0
        extra = " TRUNCATED" if parsed.get("is_truncated") else ""
        return "ok", f"{lines} lines{extra}", parsed
    if name == "edit_file":
        return "ok", f"occurrences={parsed.get('occurrences')} strategy={parsed.get('strategy')}", parsed
    return st, one_line({k: v for k, v in parsed.items() if k != "status"}, 300), parsed


def malformed_shape(name: str, args: object, raw: object) -> str:
    """How the arguments broke; hints at the transport bug (see references/levers.md)."""
    raw = raw if isinstance(raw, str) else json.dumps(raw, default=str)
    if not isinstance(args, dict):
        return "unparseable-json"
    fp = str(args.get("filepath", ""))
    if re.search(r'["`]\s*,\s*(start_line|end_line|old_string|new_string)\s*:', fp):
        return "next-arg-glued-into-filepath"
    if any(isinstance(v, str) and re.search(r"`\s*,\s*(old_string|new_string|start_line|end_line)\s*:", v) for v in args.values()):
        return "backtick-then-next-key-inline"  # the backtick may be real content (e.g. in a regex)
    if any(isinstance(v, str) and re.search(r'"\s*,\s*(old_string|new_string|start_line|end_line)\s*:', v) for v in args.values()):
        return "quote-then-next-key-inline"
    if set(args) - REQUIRED.get(name, set()) - OPTIONAL.get(name, set()):
        return "value-split-into-bogus-keys"
    return "missing-required-arg"


def cycle_length(sigs: list[str]) -> tuple[int, int]:
    """Longest run of a repeating 1-3 action cycle: (period, repetitions)."""
    best = (0, 0)
    for per in (1, 2, 3):
        i = 0
        while i + per <= len(sigs):
            reps = 1
            while sigs[i + reps * per: i + (reps + 1) * per] == sigs[i: i + per]:
                reps += 1
            if reps >= 3 and reps * per > best[0] * best[1]:
                best = (per, reps)
            i += 1
    return best


def build_steps(bundle: dict, declared: set[str]) -> tuple[list[dict], list[dict]]:
    """One step per model response (tool call or text). Returns (steps, events)."""
    calls = bundle.get("llm_calls") or []
    results: dict[str, object] = {}
    for c in calls:
        for m in c.get("append") or []:
            if m.get("role") == "tool" and m.get("tool_call_id"):
                results.setdefault(m["tool_call_id"], m.get("content"))
    t0 = ts(calls[0].get("t_start")) if calls else None
    steps, events = [], []
    seen: Counter = Counter()
    for idx, c in enumerate(calls):
        appended = c.get("append") or []
        users = [m for m in appended if m.get("role") == "user"]
        if c.get("i", idx) and not c.get("keep"):
            if any(SUMMARY_REQ in str(m.get("content")) for m in users):
                events.append({"call": c.get("i"), "event": "compaction-summary-request"})
                resp = ((c.get("response") or {}).get("choices") or [{}])[0].get("message") or {}
                events[-1]["summary"] = clip(resp.get("content"), 1500)
                continue
            events.append({"call": c.get("i"), "event": "context-reset (post-compaction)"})
        for m in users:
            txt = str(m.get("content"))
            if c.get("i", idx) and NUDGE_RE.search(txt) and SUMMARY_REQ not in txt and CONTEXT_PREFIX not in txt:
                events.append({"call": c.get("i"), "event": "nudge", "text": one_line(txt, 200)})
        resp = c.get("response") or {}
        ch = (resp.get("choices") or [{}])[0] or {}
        msg = ch.get("message") or {}
        usage = resp.get("usage") or {}
        start = ts(c.get("t_start"))
        nxt = ts(calls[idx + 1].get("t_start")) if idx + 1 < len(calls) else None
        lat = c.get("latency_s") or 0
        tool_s = round(nxt - start - lat, 1) if (nxt and start) else None
        base = {
            "call": c.get("i", idx),
            "t": round(start - t0, 1) if (start and t0) else None,
            "llm_s": lat,
            "tool_s": tool_s,
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
            "finish": ch.get("finish_reason"),
            "thought": (msg.get("reasoning_content") or "") + ("\n" if msg.get("reasoning_content") else "") + (msg.get("content") or ""),
            "llm_error": c.get("error") or "",
        }
        tcs = msg.get("tool_calls") or []
        if not tcs:
            steps.append({**base, "tool": None, "action": "(no tool call)", "status": "text" if base["thought"].strip() else "empty",
                          "result": "", "flags": ["no-tool-call"] + (["llm-error"] if base["llm_error"] else [])})
            continue
        for tc in tcs:
            fn = tc.get("function") or {}
            name = fn.get("name") or "?"
            raw_args = fn.get("arguments")
            args = parse_json(raw_args) if isinstance(raw_args, str) else raw_args
            flags = []
            if name not in declared:
                flags.append("undeclared-tool")
            if isinstance(args, dict):
                missing = REQUIRED.get(name, set()) - set(args)
                extra = set(args) - REQUIRED.get(name, set()) - OPTIONAL.get(name, set())
                mangled = [k for k, v in args.items() if isinstance(v, str) and k in ("filepath", "command")
                           and MANGLED_VALUE_RE.search(v)]
                if missing or (extra and name in REQUIRED) or mangled:
                    flags.append("malformed-args")
            else:
                missing, extra = set(), set()
                flags.append("malformed-args")
            raw_result = results.get(tc.get("id"), "")
            status, short, parsed = result_summary(name, raw_result)
            full = raw_result if isinstance(raw_result, str) else json.dumps(raw_result, default=str)
            if any(rx.search(full) for rx, _ in ENV_SIGNATURES):
                flags.append("env-error")
            shape = malformed_shape(name, args, raw_args) if "malformed-args" in flags else ""
            if tc.get("id") not in results:
                status, short = "no-result", "(no tool result recorded: budget/time ended the task)"
            if status in ("error", "adk-error"):
                flags.append("tool-error")
            ekind, exit_code = "", None
            if name == "run_command" and isinstance(args, dict):
                cmd_str = str(args.get("command", ""))
                kind = classify_command(cmd_str)
                exit_code = parsed.get("exit_code") if isinstance(parsed, dict) else None
                ekind = shell_edit_kind(cmd_str)
                if ekind:
                    flags.append("workspace-edit")
                if parsed.get("exit_code") in (124, 137) or "timed out" in short.lower():
                    flags.append("timeout")
                if kind == "pip-install":
                    flags.append("forbidden-cmd")
                if re.search(r"git\s+(commit|stash|reset|checkout)", cmd_str):
                    flags.append("forbidden-git")
            else:
                kind = name
            key = name + json.dumps(args, sort_keys=True, default=str)
            seen[key] += 1
            if seen[key] > 1:
                flags.append(f"repeat#{seen[key]}")
            steps.append({
                **base, "tool": name, "kind": kind, "args": args, "action": action_summary(name, args),
                "status": status, "result": short, "flags": flags, "result_full": clip(full, 20000), "shape": shape,
                "edit_kind": ekind, "exit": exit_code,
                "missing_args": sorted(missing), "extra_args": sorted(extra)[:6],
                "raw_args": clip(raw_args, 600) if "malformed-args" in flags else "",
            })
            base = {**base, "thought": "", "llm_s": 0}  # parallel calls share one response
    return steps, events


# --------------------------------------------------------------------------- tests

def parse_tests(test_output: str, test_patch: str) -> dict:
    out = test_output or ""
    failed = sorted(set(m.strip() for m in re.findall(r"^(?:FAILED|ERROR)\s+(.+?)(?:\s+-\s+.*)?$", out, re.M)))
    summ = re.findall(r"=*\s*((?:\d+ (?:failed|passed|errors?|skipped|xfailed|xpassed|warnings?|deselected)(?:, )?)+)[^\n]*in [\d.]+s", out)
    counts: dict[str, int] = {}
    if summ:
        for n, k in re.findall(r"(\d+) (failed|passed|errors?|skipped)", summ[-1]):
            counts[k.rstrip("s") if k.startswith("error") else k] = int(n)
    new_tests = set(re.findall(r"^\+\s*(?:async\s+)?def (test_\w+)", test_patch or "", re.M))
    new_tests |= set(re.findall(r"^@@[^@]*@@.*?def (test_\w+)", test_patch or "", re.M))  # edited param lists / bodies
    test_files = patch_files(test_patch or "")
    target_failed = [f for f in failed if f.split("::")[-1].split("[")[0].strip() in new_tests
                     or ("::" not in f and f in test_files)]
    other_failed = [f for f in failed if f not in target_failed]
    signals = []
    for pat, label in ((r"SyntaxError", "syntax-error"), (r"ImportError|ModuleNotFoundError", "import-error"),
                       (r"error(s)? during collection|Interrupted: \d+ error", "collection-error"),
                       (r"patch (does not|failed to) apply|failed to apply", "patch-apply-failed")):
        if re.search(pat, out):
            signals.append(label)
    env = sorted({label for rx, label in ENV_SIGNATURES if rx.search(out)})
    missing = sorted(set(re.findall(r"No module named '([\w.]+)'", out)))
    return {"env_errors": env, "missing_modules": missing, "counts": counts, "failed": failed, "target_failed": target_failed, "other_failed": other_failed,
            "new_tests": sorted(new_tests), "test_files": test_files, "signals": signals}


def failure_excerpt(test_output: str, limit: int = 2500) -> str:
    """The assertion/traceback part of the first failures, not the server noise."""
    out = test_output or ""
    m = re.search(r"^=+ FAILURES =+$", out, re.M)
    if m:
        chunk = out[m.end():]
        end = re.search(r"^=+ short test summary info =+$", chunk, re.M)
        chunk = chunk[: end.start()] if end else chunk
        keep = [l for l in chunk.splitlines() if re.match(r"^(E |>|_{3,}|\S+\.py:\d+)", l)]
        return clip("\n".join(keep), limit)
    lines = [l for l in out.splitlines() if re.search(r"Error|assert|FAILED|failed|passed", l)]
    return clip("\n".join(lines[-40:]), limit)


# --------------------------------------------------------------------------- per-task analysis

def analyze(bundle: dict, manifest: dict) -> dict:
    budget = manifest.get("budget") or {}
    cfg = (manifest.get("config") or {}).get("agent.yaml", "")
    declared = set(re.findall(r"^\s*-\s*([a-z_]+)\s*$", cfg, re.M)) or set(REQUIRED)
    steps, events = build_steps(bundle, declared)
    s, r, task = bundle.get("summary") or {}, bundle.get("result") or {}, bundle.get("task") or {}
    gold, agent_patch = task.get("gold_patch") or "", r.get("agent_patch") or ""
    gold_files = [f for f in patch_files(gold)]
    agent_files = patch_files(agent_patch)
    tests = parse_tests(r.get("test_output") or "", task.get("test_patch") or "")
    created = gold_created_files(gold)
    if created and tests["missing_modules"]:
        # A module the fix is supposed to create is not an environment problem (rich_3930).
        tests["missing_modules"] = [m for m in tests["missing_modules"]
                                    if not any(pth in created for pth in
                                               (m.replace(".", "/") + ".py", m.replace(".", "/") + "/__init__.py"))]
    err = (r.get("error") or s.get("error") or "")
    tool_steps = [x for x in steps if x["tool"]]
    valid_steps = [x for x in tool_steps if "malformed-args" not in x["flags"]]

    # localization: when did each gold file first show up, get read, get edited
    loc = {}
    for g in gold_files:
        base = g.rsplit("/", 1)[-1]
        first_seen = first_read = first_edit = None
        for st in tool_steps:
            a = st.get("args") if isinstance(st.get("args"), dict) else {}
            fp = norm_path(str(a.get("filepath", "")))
            cmd = str(a.get("command", ""))
            text = st["action"] + " " + st["result"]
            if first_seen is None and (g in text or base in text):
                first_seen = st["call"]
            if first_read is None and ((st["tool"] == "read_file" and fp == g) or
                                       (st.get("kind") == "view" and g in cmd)):
                first_read = st["call"]
            if first_edit is None and st["tool"] == "edit_file" and fp == g and st["status"] == "ok":
                first_edit = st["call"]
        loc[g] = {"seen": first_seen, "read": first_read, "edited": first_edit, "in_patch": g in agent_files}

    edits = [x for x in tool_steps if x["tool"] == "edit_file"]
    ok_edits = [x for x in edits if x["status"] == "ok"]
    shell_edits = [x for x in tool_steps if "workspace-edit" in x["flags"]]
    edit_attempt_steps = [x for x in tool_steps if x["tool"] == "edit_file" or "workspace-edit" in x["flags"]]
    first_edit = min((x["call"] for x in edit_attempt_steps), default=None)
    first_shell_edit = min((x["call"] for x in shell_edits), default=None)
    last_ok_edit = max(([x["call"] for x in ok_edits] + [x["call"] for x in shell_edits if x.get("exit") == 0]),
                       default=None)
    tests_run = [x for x in tool_steps if x.get("kind") == "test"]
    tests_after_edit = [x for x in tests_run if last_ok_edit is not None and x["call"] > last_ok_edit]
    malformed = [x for x in tool_steps if "malformed-args" in x["flags"]]
    first_bad = malformed[0]["call"] if malformed else None
    recovered = None
    if malformed:
        recovered = any(x["call"] > first_bad and x["tool"] == malformed[0]["tool"] and x["status"] == "ok"
                        and "malformed-args" not in x["flags"] for x in tool_steps)
    bad_edits = [x for x in malformed if x["tool"] == "edit_file"]
    edit_recovered = (any(x["call"] > bad_edits[0]["call"] and x["tool"] == "edit_file" and x["status"] == "ok"
                          for x in tool_steps) if bad_edits else None)
    cyc = cycle_length([x["action"] + "|" + x["status"] for x in tool_steps])
    streak = cur = 0
    prev = None
    for x in tool_steps:
        k = x["action"] + x["status"]
        cur = cur + 1 if k == prev else 1
        prev = k
        streak = max(streak, cur)
    # --- fix-plan metrics (M1) ---
    sampling = (manifest.get("config") or {}).get("configs/sampling.yaml", "")
    cap_m = re.search(r"max_output_tokens:\s*(\d+)", sampling)
    cap = int(cap_m.group(1)) if cap_m else 8192
    runaway_steps = [x for x in steps
                     if isinstance(x.get("completion_tokens"), int) and x["completion_tokens"] >= 0.95 * cap]
    hung_steps = []
    for x in tool_steps:
        if x.get("exit") in (124, 137):
            hung_steps.append(x)
        elif (x["tool"] == "run_command" and x["status"] == "no-result" and x["t"] is not None
              and s.get("wall_seconds") and (s.get("wall_seconds") or 0) - x["t"] - (x["llm_s"] or 0) >= HUNG_SECONDS):
            hung_steps.append(x)
    ranked = [x for x in tool_steps if x.get("kind") == "search"
              and re.search(r"sort\s+-t:", str((x.get("args") or {}).get("command", "")))]
    zero_count = [x for x in ranked if only_zero_counts(x["result"])]
    final_text = next((x["thought"] for x in reversed(steps) if x["thought"].strip()), "")
    no_bug = bool(final_text and NO_BUG_RE.search(final_text))
    failing_names = {f.split("::")[-1].split("[")[0].strip() for f in tests["failed"]}
    pyg_measurement = bool(tests["failed"]) and not tests["target_failed"] and failing_names <= PYGMENTS_TESTS
    prompt_toks = [x["prompt_tokens"] for x in steps if isinstance(x.get("prompt_tokens"), int)]
    comp_toks = [x["completion_tokens"] for x in steps if isinstance(x.get("completion_tokens"), int)]
    llm_s = sum(x["llm_s"] or 0 for x in steps)
    tool_s = sum(x["tool_s"] or 0 for x in steps if x["tool_s"] and x["tool_s"] > 0)
    submitted = any(x["tool"] == "submit_patch" for x in tool_steps)
    kinds = Counter(x.get("kind") for x in tool_steps)
    add, rem = patch_size(agent_patch)
    gadd, grem = patch_size(gold)
    scratch = [f for f in agent_files if f not in gold_files and (re.search(r"(^|/)(tmp|repro|debug|scratch)", f) or f.endswith((".orig", ".rej", ".bak")))]
    touched_tests = [f for f in agent_files if TEST_PATH_RE.search(f)]
    forbidden = [f for f in agent_files if FORBIDDEN_RE.search(f)]

    # end reason
    e = err.lower()
    if "runner crash" in e or "sandbox execution error" in e:
        end = "crash"
    elif "session timeout" in e or "timed out" in e:
        end = "time-limit"
    elif "turns budget" in e:
        end = "turn-limit"
    elif "tool call budget" in e:
        end = "tool-limit"
    elif submitted:
        end = "submitted"
    elif sum(1 for x in steps[-4:] if x["tool"] is None) >= 3:
        end = "no-tool-call-turns"
    else:
        end = "stopped-without-submit"

    labels = auto_labels(s, end, agent_patch, gold_files, agent_files, loc, tests, malformed, tool_steps,
                         edits, ok_edits, tests_after_edit, streak, events, first_edit, touched_tests,
                         forbidden, scratch, budget)
    if pyg_measurement:
        labels.append("measurement:pygments (target tests pass; only sandbox-version test failures)")
    if r.get("test_exit_code") == 124:
        labels.append("grading-timeout (grader pytest hit its cap - not agent time)")
    if no_bug:
        labels.append("no-bug-conclusion (final text) - never valid: the hidden tests fail on this checkout")
    return {
        "instance_id": s.get("instance_id"), "repo": s.get("repo"), "resolved": bool(s.get("resolved")),
        "end": end, "error": err[:200], "submitted": submitted,
        "primary": labels[0] if labels else "", "labels": labels,
        "tool_calls_counted": s.get("tool_calls"), "tool_calls_emitted": len(tool_steps),
        "malformed_calls": len(malformed), "malformed_first_call": first_bad, "malformed_recovered": recovered,
        "malformed_shapes": dict(Counter(x["shape"] for x in malformed)),
        "malformed_edits": len(bad_edits), "edit_recovered_after_malformed": edit_recovered,
        "cycle": {"period": cyc[0], "reps": cyc[1]},
        "env_error_steps": sum(1 for x in tool_steps if "env-error" in x["flags"]),
        "thought_steps": sum(1 for x in steps if x["thought"].strip()),
        "llm_calls": len(bundle.get("llm_calls") or []),
        "wall_s": s.get("wall_seconds"), "llm_s": round(llm_s, 1), "tool_s": round(tool_s, 1),
        "first_edit_call": first_edit, "first_shell_edit_call": first_shell_edit,
        "edits": len(edits), "edits_ok": len(ok_edits),
        "edit_errors": len([x for x in edits if x["status"] != "ok"]),
        "edit_attempts": len(edit_attempt_steps), "shell_edits": len(shell_edits),
        "runaway_completions": len(runaway_steps), "runaway_calls": [x["call"] for x in runaway_steps],
        "hung_calls": len(hung_steps), "hung_first_call": hung_steps[0]["call"] if hung_steps else None,
        "zero_count_locate": len(zero_count), "ranked_searches": len(ranked),
        "no_bug_conclusion": no_bug, "grading_timeout": r.get("test_exit_code") == 124,
        "measurement_pygments": pyg_measurement,
        "tests_run": len(tests_run), "tests_after_last_edit": len(tests_after_edit),
        "max_repeat_streak": streak, "repeats": sum(1 for x in tool_steps if any(f.startswith("repeat#") for f in x["flags"])),
        "compactions": sum(1 for ev in events if ev["event"] == "compaction-summary-request"),
        "nudges": sum(1 for ev in events if ev["event"] == "nudge"),
        "no_tool_turns": sum(1 for x in steps if x["tool"] is None),
        "max_prompt_tokens": max(prompt_toks, default=None), "max_completion_tokens": max(comp_toks, default=None),
        "length_stops": sum(1 for x in steps if str(x["finish"]).lower() in ("length", "max_tokens")),
        "kinds": dict(kinds), "gold_files": gold_files, "agent_files": agent_files, "localization": loc,
        "patch_lines": [add, rem], "gold_lines": [gadd, grem], "tests": tests,
        "touched_tests": touched_tests, "forbidden_files": forbidden, "scratch_files": scratch,
        "_steps": steps, "_events": events,
    }


def auto_labels(s, end, patch, gold_files, agent_files, loc, tests, malformed, tool_steps, edits, ok_edits,
                tests_after_edit, streak, events, first_edit, touched_tests, forbidden, scratch, budget) -> list[str]:
    """Rule-based first guess; the analyst confirms. Primary label first, then secondary tags."""
    L: list[str] = []
    has_patch = bool(patch.strip())
    hit = set(agent_files) & set(gold_files)
    if s.get("resolved"):
        L.append("resolved")
    elif end == "crash":
        L.append("infra-crash")
    elif len(malformed) >= 3 and (not has_patch or end in ("turn-limit", "tool-limit", "time-limit")):
        L.append("malformed-tool-call-loop")
    elif not has_patch and end in ("turn-limit", "tool-limit", "time-limit"):
        if not edits:
            L.append(f"budget-exhausted-before-edit ({end})")
        elif not ok_edits:
            L.append(f"edit-never-applied ({end})")
        else:
            L.append(f"budget-exhausted-no-patch ({end})")
    elif not has_patch:
        L.append("no-patch (edits reverted or never made)" if ok_edits else "no-patch (never edited)")
    elif tests["env_errors"] and has_patch and hit:
        L.append("eval-env-broken (" + "; ".join(tests["env_errors"]) + ")")
    elif "patch-apply-failed" in tests["signals"]:
        L.append("patch-did-not-apply")
    elif not hit:
        L.append("wrong-file")
    elif set(gold_files) - set(agent_files) - set(f for f in gold_files if TEST_PATH_RE.search(f) or f.endswith((".md", ".rst"))):
        L.append("incomplete-fix (missed gold files)")
    elif tests["signals"] and ({"syntax-error", "import-error", "collection-error"} & set(tests["signals"])):
        L.append("broken-code (syntax/import/collection error)")
    elif tests["target_failed"] and not tests["other_failed"]:
        L.append("wrong-fix (target tests fail)")
    elif tests["other_failed"] and not tests["target_failed"]:
        L.append("regression (only non-target tests fail)")
    elif tests["failed"]:
        L.append("wrong-fix + regression")
    else:
        L.append("tests-failed (unparsed output)")
    # secondary tags
    if malformed and "malformed-tool-call-loop" not in L:
        L.append(f"malformed-calls x{len(malformed)}")
    if tests["env_errors"] and not L[0].startswith("eval-env"):
        L.append("eval-env-errors-in-hidden-tests")
    if not any(v["read"] is not None or v["edited"] is not None for v in loc.values()) and gold_files:
        L.append("gold-file-never-opened")
    if streak >= 3:
        L.append(f"identical-call-streak x{streak}")
    cyc = cycle_length([x["action"] + "|" + x["status"] for x in tool_steps])
    if cyc[0] > 1:
        L.append(f"action-cycle period {cyc[0]} x{cyc[1]}")
    if any("env-error" in x["flags"] for x in tool_steps):
        L.append("agent-hit-env-error x%d" % sum(1 for x in tool_steps if "env-error" in x["flags"]))
    if len(edits) - len(ok_edits) >= 3:
        L.append(f"edit-failures x{len(edits) - len(ok_edits)}")
    if first_edit is not None and first_edit > 20:
        L.append(f"late-first-edit (call {first_edit})")
    if ok_edits and not tests_after_edit:
        L.append("no-tests-after-last-edit")
    if any(ev["event"] == "compaction-summary-request" for ev in events):
        L.append("compacted x%d" % sum(1 for ev in events if ev["event"] == "compaction-summary-request"))
    if any(ev["event"] == "nudge" for ev in events):
        L.append("nudged")
    if touched_tests:
        L.append("patch-touches-tests")
    if forbidden:
        L.append("patch-touches-config")
    if scratch:
        L.append("scratch-in-patch")
    if any("timeout" in x["flags"] for x in tool_steps):
        L.append("command-timeout")
    if any("forbidden-cmd" in x["flags"] or "forbidden-git" in x["flags"] for x in tool_steps):
        L.append("forbidden-command")
    if any("undeclared-tool" in x["flags"] for x in tool_steps):
        L.append("undeclared-tool-call")
    return L


# --------------------------------------------------------------------------- rendering

def render_task(a: dict, bundle: dict, full: bool = False) -> str:
    task, r = bundle.get("task") or {}, bundle.get("result") or {}
    t = a["tests"]
    o = []
    o.append(f"# {a['instance_id']} — {'RESOLVED' if a['resolved'] else 'FAILED'} · {a['primary']}")
    o.append("")
    o.append(f"- repo `{a['repo']}` · end `{a['end']}`" + (f" · error: {a['error']}" if a['error'] else ""))
    o.append(f"- labels: {', '.join(a['labels'])}")
    o.append(f"- budget: tool calls counted {a['tool_calls_counted']} / emitted {a['tool_calls_emitted']} "
             f"(malformed {a['malformed_calls']}) · LLM calls {a['llm_calls']} · wall {a['wall_s']}s "
             f"(LLM {a['llm_s']}s, tools {a['tool_s']}s)")
    o.append(f"- context: max prompt {a['max_prompt_tokens']} tok · max completion {a['max_completion_tokens']} · "
             f"compactions {a['compactions']} · nudges {a['nudges']} · no-tool turns {a['no_tool_turns']} · length stops {a['length_stops']}")
    o.append(f"- work: first edit at call {a['first_edit_call']} · edit_file {a['edits_ok']}/{a['edits']} ok · "
             f"tests run {a['tests_run']} ({a['tests_after_last_edit']} after last edit) · max identical streak {a['max_repeat_streak']}")
    o.append(f"- fix-plan: edit attempts {a['edit_attempts']} (first at call {a['first_edit_call']}) · "
             f"runaways {a['runaway_completions']} · hung {a['hung_calls']} · "
             f"zero-count ranked {a['zero_count_locate']}/{a['ranked_searches']} · "
             f"no-bug final {'YES' if a['no_bug_conclusion'] else 'no'}"
             + (" · grading timeout (124)" if a['grading_timeout'] else ""))
    if a["malformed_calls"]:
        o.append(f"- malformed calls: {a['malformed_calls']} from call {a['malformed_first_call']} · recovered afterwards: "
                 f"{a['malformed_recovered']} (edit_file: {a['malformed_edits']} malformed, valid edit landed later: "
                 f"{a['edit_recovered_after_malformed']}) · shapes {a['malformed_shapes']}")
    o.append(f"- visible reasoning in {a['thought_steps']}/{len(a['_steps'])} responses · agent tool results with env errors: {a['env_error_steps']}"
             + (f" · longest action cycle: period {a['cycle']['period']} × {a['cycle']['reps']}" if a['cycle']['reps'] else ""))
    o.append(f"- command mix: {', '.join(f'{k}={v}' for k, v in sorted(a['kinds'].items(), key=lambda kv: -kv[1]))}")
    o.append(f"- files: gold {a['gold_files']} (+{a['gold_lines'][0]}/-{a['gold_lines'][1]}) · agent {a['agent_files']} (+{a['patch_lines'][0]}/-{a['patch_lines'][1]})")
    for g, v in a["localization"].items():
        o.append(f"  - `{g}`: first seen call {v['seen']}, read {v['read']}, edited {v['edited']}, in patch {v['in_patch']}")
    o.append(f"- hidden tests: {t['counts'] or 'no summary'} · target tests (added by test_patch): {len(t['new_tests'])} · "
             f"failed target {len(t['target_failed'])} · failed other {len(t['other_failed'])}" + (f" · signals {t['signals']}" if t['signals'] else ""))
    if t["env_errors"] or t["missing_modules"]:
        o.append(f"- ⚠ eval-environment errors in hidden tests: {t['env_errors']} missing modules {t['missing_modules']} — the verdict may not reflect the patch")
    for f in t["failed"][:12]:
        o.append(f"  - FAILED `{f}`{' (target)' if f in t['target_failed'] else ''}")
    o.append("")
    o.append("## Issue")
    o.append("```text\n" + clip(task.get("problem_statement"), 2500 if not full else 8000) + "\n```")
    o.append("## Gold patch")
    o.append("```diff\n" + clip(task.get("gold_patch"), 4000 if not full else 20000) + "\n```")
    tp = task.get("test_patch") or ""
    expects = [l[1:].strip() for l in tp.splitlines()
               if l.startswith("+") and re.search(r"match=|pytest\.raises|assert .*==|snapshot\(", l)]
    o.append("## Hidden-test expectations (added test_patch lines that pin exact behavior)")
    o.append("```text\n" + (clip("\n".join(expects[:25]), 2500) or "(none matched; see `task --full`)") + "\n```")
    if full:
        o.append("## Test patch")
        o.append("```diff\n" + clip(tp, 20000) + "\n```")
    o.append("## Agent patch")
    o.append("```diff\n" + (clip(r.get("agent_patch"), 4000 if not full else 20000) or "(empty)") + "\n```")
    if not a["resolved"] and (r.get("test_output") or "").strip():
        o.append("## Hidden-test failure excerpt")
        o.append("```text\n" + failure_excerpt(r.get("test_output") or "") + "\n```")
    o.append("## Timeline")
    o.append("`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.")
    ev_by_call: dict[int, list] = {}
    for ev in a["_events"]:
        ev_by_call.setdefault(ev["call"], []).append(ev)
    shown_ev = set()
    tl = 400 if not full else 2000
    prev_sig, run_calls = None, []

    def flush() -> None:
        if run_calls:
            o.append(f"  - ⟳ identical call and result repeated {len(run_calls)} more time(s): calls {run_calls[0]}–{run_calls[-1]}")
            run_calls.clear()

    for st in a["_steps"]:
        sig = (st["action"], st.get("raw_args"), st["status"], st["result"], st["thought"].strip())
        if not full and sig == prev_sig and not ev_by_call.get(st["call"]) and not ev_by_call.get(st["call"] - 1):
            run_calls.append(st["call"])
            continue
        flush()
        prev_sig = sig
        for ev in ev_by_call.get(st["call"] - 1, []) + ev_by_call.get(st["call"], []):
            k = id(ev)
            if k in shown_ev:
                continue
            shown_ev.add(k)
            line = f"  ── {ev['event']} @call {ev['call']}"
            if ev.get("text"):
                line += f": {ev['text']}"
            o.append(line)
            if ev.get("summary"):
                o.append("     summary the model will continue from: " + one_line(ev["summary"], 700 if not full else 3000))
        flags = f" {{{', '.join(st['flags'])}}}" if st["flags"] else ""
        o.append(f"- **{st['call']}** t+{st['t']} [{st['llm_s']}/{st['tool_s']}] {st['prompt_tokens']}tok"
                 f"{' fin=' + str(st['finish']) if st['finish'] not in ('tool_calls', None) else ''}{flags}")
        if st["thought"].strip():
            o.append(f"  - thought: {one_line(st['thought'], tl)}")
        o.append(f"  - {one_line(st['action'], 500 if not full else 3000)}")
        if st.get("raw_args"):
            o.append(f"  - raw args (missing {st['missing_args']}, unexpected {st['extra_args']}): `{one_line(st['raw_args'], 400)}`")
        if st["result"] or st["status"] not in ("ok",):
            o.append(f"  - → {st['status']}: {one_line(st['result'], 500 if not full else 3000)}")
    flush()
    return "\n".join(o) + "\n"


def pct(n: int, d: int) -> str:
    return f"{100 * n / d:.0f}%" if d else "-"


def render_summary(run: Path, manifest: dict, rows: list[dict]) -> str:
    n = len(rows)
    res = sum(r["resolved"] for r in rows)
    o = [f"# Run digest: {manifest.get('run_id', run.name)}", ""]
    o.append(f"- description: {manifest.get('description', '')} · status {manifest.get('status')} · created {manifest.get('created_at')}")
    o.append(f"- budget: {manifest.get('budget')} · compaction: {manifest.get('compaction')}")
    env = manifest.get("env") or {}
    o.append(f"- env: {env.get('gpu', '')[:40]} · max_model_len {env.get('max_model_len')} · versions {env.get('versions')}")
    o.append(f"- **resolved {res}/{n} ({pct(res, n)})** · 1 task = {100 / max(n, 1):.1f} pts on this set")
    o.append("")
    o.append("## Funnel")
    has_patch = sum(1 for r in rows if r["agent_files"])
    hit = sum(1 for r in rows if set(r["agent_files"]) & set(r["gold_files"]))
    opened = sum(1 for r in rows if any(v["read"] is not None or v["edited"] is not None for v in r["localization"].values()))
    seen = sum(1 for r in rows if any(v["seen"] is not None for v in r["localization"].values()))
    submitted = sum(r["submitted"] for r in rows)
    o.append("| stage | tasks | % |\n|---|---|---|")
    for name, v in (("gold file appeared in any tool output", seen), ("gold file opened/edited", opened),
                    ("non-empty patch", has_patch), ("patch touches a gold file", hit),
                    ("called submit_patch", submitted), ("resolved", res)):
        o.append(f"| {name} | {v} | {pct(v, n)} |")
    o.append("")
    o.append("## Fix-plan metrics (M1)")
    fe = sorted(r["first_edit_call"] for r in rows if r["first_edit_call"] is not None)
    med = fe[len(fe) // 2] if fe else None
    ran_ids = [r["instance_id"] for r in rows if r["runaway_completions"]]
    hung_ids = [r["instance_id"] for r in rows if r["hung_calls"]]
    zc_ids = [r["instance_id"] for r in rows if r["zero_count_locate"]]
    nb_ids = [r["instance_id"] for r in rows if r["no_bug_conclusion"]]
    gto_ids = [r["instance_id"] for r in rows if r["grading_timeout"]]
    pyg_ids = [r["instance_id"] for r in rows if r["measurement_pygments"]]
    corr = res + sum(1 for r in rows if r["measurement_pygments"] and not r["resolved"])
    o.append(f"- edit attempts (run_command edits + edit_file): {sum(r['edit_attempts'] for r in rows)} across "
             f"{sum(1 for r in rows if r['edit_attempts'])} tasks - first-edit call: median {med}, "
             f"none in {sum(1 for r in rows if r['first_edit_call'] is None)} tasks")
    o.append(f"- runaway completions (>=95% of max_output_tokens): {sum(r['runaway_completions'] for r in rows)} "
             f"in {', '.join(ran_ids) or 'none'}")
    o.append(f"- hung calls (>={HUNG_SECONDS}s unreturned, or timeout exit): {sum(r['hung_calls'] for r in rows)} "
             f"in {', '.join(hung_ids) or 'none'}")
    o.append(f"- ranked searches printing only ':0': {sum(r['zero_count_locate'] for r in rows)} in {len(zc_ids)} tasks "
             f"({', '.join(zc_ids) or 'none'}) of {sum(r['ranked_searches'] for r in rows)} ranked searches")
    o.append(f"- no-bug conclusions in the final text: {len(nb_ids)} ({', '.join(nb_ids) or 'none'})")
    o.append(f"- grading pytest timeouts (exit 124 - not agent time): {', '.join(gto_ids) or 'none'}")
    o.append(f"- measurement:pygments (targets pass; only sandbox-version failures): {', '.join(pyg_ids) or 'none'}")
    o.append(f"- **score: {res}/{n} raw - {corr}/{n} excluding measurement:pygments tasks**")
    o.append("")
    o.append("## Primary failure labels (rule-based — confirm by reading digests)")
    prim = Counter(r["primary"] for r in rows)
    o.append("| label | tasks | ids |\n|---|---|---|")
    for lab, c in prim.most_common():
        ids = ", ".join(r["instance_id"] for r in rows if r["primary"] == lab)
        o.append(f"| {lab} | {c} | {ids} |")
    o.append("")
    o.append("## Secondary tags")
    sec = Counter(re.sub(r" x\d+| \(call \d+\)", "", l) for r in rows for l in r["labels"][1:])
    o.append(", ".join(f"{k}: {v}" for k, v in sec.most_common()) or "(none)")
    o.append("")
    o.append("## By repo")
    o.append("| repo | tasks | resolved | primary labels |\n|---|---|---|---|")
    for repo in sorted({r["repo"] for r in rows}):
        rr = [r for r in rows if r["repo"] == repo]
        labs = Counter(re.sub(r" \(.*", "", r["primary"]) for r in rr)
        o.append(f"| {repo} | {len(rr)} | {sum(r['resolved'] for r in rr)} | "
                 + ", ".join(f"{k} {v}" for k, v in labs.most_common()) + " |")
    o.append("")
    o.append("## Mechanics")
    em = sum(r["tool_calls_emitted"] for r in rows)
    bad = sum(r["malformed_calls"] for r in rows)
    shapes = Counter()
    per_tool = Counter()
    tool_tot = Counter()
    for r in rows:
        shapes.update(r["malformed_shapes"])
        for st in r["_steps"]:
            if st["tool"]:
                tool_tot[st["tool"]] += 1
                if "malformed-args" in st["flags"]:
                    per_tool[st["tool"]] += 1
    mt = [r for r in rows if r["malformed_calls"]]
    o.append(f"- malformed tool calls: {bad}/{em} emitted ({pct(bad, em)}) in {len(mt)} tasks; "
             f"recovered afterwards in {sum(1 for r in mt if r['malformed_recovered'])}/{len(mt)}")
    o.append("- malformed rate by tool: " + ", ".join(f"{t} {per_tool[t]}/{tool_tot[t]}" for t in tool_tot))
    o.append("- malformation shapes: " + (", ".join(f"{k} {v}" for k, v in shapes.most_common()) or "none"))
    th = sum(r["thought_steps"] for r in rows)
    ns = sum(len(r["_steps"]) for r in rows)
    o.append(f"- responses with visible reasoning/text: {th}/{ns}")
    o.append(f"- tasks with identical-call streak ≥3: {sum(1 for r in rows if r['max_repeat_streak'] >= 3)} · "
             f"with a 2-3 action cycle ≥3 reps: {sum(1 for r in rows if r['cycle']['period'] > 1)}")
    o.append(f"- agent tool results containing a known sandbox env error: {sum(r['env_error_steps'] for r in rows)} in "
             f"{sum(1 for r in rows if r['env_error_steps'])} tasks ({', '.join(r['instance_id'] for r in rows if r['env_error_steps'])})")
    pre = sorted({t for r in rows for t in r.get("preexisting_suspects", [])})
    if pre:
        o.append("- hidden tests that likely fail regardless of the patch (fail with an empty patch, or in 2+ tasks):")
        for t in pre:
            o.append(f"  - `{t}` in {', '.join(r['instance_id'] for r in rows if t in r.get('preexisting_suspects', []))}")
    o.append("")
    o.append("## End reasons")
    o.append(", ".join(f"{k}: {v}" for k, v in Counter(r["end"] for r in rows).most_common()))
    o.append("")
    o.append("## Per task")
    o.append("| task | res | primary | end | tools cnt/emit/bad | llm | wall s | 1st edit | edits ok | tests (after edit) | max ptok | comp | gold→agent files |")
    o.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in sorted(rows, key=lambda r: (not r["resolved"], r["primary"], r["instance_id"])):
        gf = ",".join(g.rsplit("/", 1)[-1] for g in r["gold_files"])
        af = ",".join(g.rsplit("/", 1)[-1] for g in r["agent_files"]) or "∅"
        o.append(f"| {r['instance_id']} | {'✅' if r['resolved'] else '❌'} | {r['primary']} | {r['end']} | "
                 f"{r['tool_calls_counted']}/{r['tool_calls_emitted']}/{r['malformed_calls']} | {r['llm_calls']} | {r['wall_s']} | "
                 f"{r['first_edit_call']} | {r['edits_ok']}/{r['edits']} | {r['tests_run']} ({r['tests_after_last_edit']}) | "
                 f"{r['max_prompt_tokens']} | {r['compactions']} | {gf} → {af} |")
    o.append("")
    o.append("## Aggregates")
    def mean(k):
        v = [r[k] for r in rows if isinstance(r.get(k), (int, float))]
        return round(sum(v) / len(v), 1) if v else None
    for k in ("tool_calls_emitted", "malformed_calls", "llm_calls", "wall_s", "llm_s", "tool_s", "first_edit_call",
              "edits", "edit_errors", "edit_attempts", "runaway_completions", "hung_calls",
              "zero_count_locate", "tests_run", "max_prompt_tokens", "compactions", "no_tool_turns"):
        o.append(f"- mean {k}: {mean(k)}")
    kinds = Counter()
    for r in rows:
        kinds.update(r["kinds"])
    o.append(f"- action mix (all tasks): {', '.join(f'{k}={v}' for k, v in kinds.most_common())}")
    errs = Counter()
    for r in rows:
        for st in r["_steps"]:
            if st["status"] in ("error", "adk-error"):
                errs[f"{st['tool']}: {one_line(st['result'], 90)}"] += 1
    o.append("")
    o.append("## Most common tool errors")
    for k, v in errs.most_common(12):
        o.append(f"- {v}× {k}")
    wall_cap = ((manifest.get("budget") or {}).get("max_time_minutes") or 0) * 60
    if wall_cap:
        o.append("")
        o.append(f"## Time: sum wall {round(sum(r['wall_s'] or 0 for r in rows))}s for {n} tasks · cap {wall_cap}s/task · "
                 f"tasks using >80% of cap: {sum(1 for r in rows if (r['wall_s'] or 0) > 0.8 * wall_cap)}")
    o.append("")
    o.append("Per-task digests: `analysis/tasks/<instance_id>.md` (timeline, patches, failing tests).")
    return "\n".join(o) + "\n"


# --------------------------------------------------------------------------- commands

def load_run(ref: str) -> tuple[Path, dict, list[tuple[dict, dict]]]:
    d = run_dir(ref)
    m = load(d / "manifest.json")
    out = []
    ids = m.get("task_ids") or [p.stem for p in sorted((d / "tasks").glob("*.json"))]
    for iid in ids:
        p = d / "tasks" / f"{iid}.json"
        if p.is_file():
            b = load(p)
            out.append((b, analyze(b, m)))
    return d, m, out


def mark_preexisting(rows: list[dict]) -> dict[str, list[str]]:
    """Hidden-test failures that are probably not caused by the patch.

    A non-target test that fails in a task whose patch is empty fails on the untouched snapshot; a
    non-target test that fails in 2+ tasks of the same repo with different gold files is likely broken
    by the environment. Tasks whose only failures are such tests are relabelled for gold-patch checking.
    """
    by_test: dict[str, set] = {}
    empty_fail: set[str] = set()
    for r in rows:
        for t in r["tests"]["other_failed"]:
            by_test.setdefault(t, set()).add(r["instance_id"])
            if not r["agent_files"] and t.split("::")[0] not in r["tests"]["test_files"]:
                empty_fail.add(t)  # the task's own test files may test the missing fix
    suspects = {t for t, ids in by_test.items() if len(ids) >= 2 or t in empty_fail}
    for r in rows:
        other = set(r["tests"]["other_failed"])
        r["preexisting_suspects"] = sorted(other & suspects)
        if r["resolved"] or not r["agent_files"] or not other or r["tests"]["target_failed"]:
            continue
        if other <= suspects and not r["primary"].startswith("eval-env"):
            r["labels"].insert(1, f"was: {r['primary']}")
            r["primary"] = "suspect-preexisting-test-failure (verify with gold patch)"
            r["labels"][0] = r["primary"]
    return {t: sorted(by_test[t]) for t in suspects}


def cmd_summary(args) -> None:
    d, m, items = load_run(args.run)
    out = Path(args.out) if args.out else d / "analysis"
    (out / "tasks").mkdir(parents=True, exist_ok=True)
    rows = [a for _, a in items]
    mark_preexisting(rows)
    for b, a in items:
        (out / "tasks" / f"{a['instance_id']}.md").write_text(render_task(a, b), encoding="utf-8")
    text = render_summary(d, m, rows)
    (out / "summary.md").write_text(text, encoding="utf-8")
    slim = [{k: v for k, v in a.items() if not k.startswith("_")} for a in rows]
    (out / "summary.json").write_text(json.dumps({"run_id": m.get("run_id"), "manifest": {k: v for k, v in m.items() if k not in ("config", "results")}, "tasks": slim}, indent=1, default=str), encoding="utf-8")
    cfg_dir = out / "config"
    cfg_dir.mkdir(exist_ok=True)
    for name, body in (m.get("config") or {}).items():
        p = cfg_dir / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    print(text)
    print(f"\nwrote {out}/summary.md, summary.json, tasks/*.md ({len(rows)} tasks), config/ (agent config as run)")


def cmd_task(args) -> None:
    d = run_dir(args.run)
    m = load(d / "manifest.json")
    b = load(d / "tasks" / f"{args.instance_id}.json")
    print(render_task(analyze(b, m), b, full=args.full))


def cmd_grep(args) -> None:
    _, _, items = load_run(args.run)
    rx = re.compile(args.pattern, re.I)
    hits = 0
    for _, a in items:
        for st in a["_steps"]:
            fields = {"action": st["action"] + " " + st.get("raw_args", ""), "result": st.get("result_full") or st["result"],
                      "thought": st["thought"]}
            for name, text in fields.items():
                if args.field in (name, "all") and rx.search(text or ""):
                    hits += 1
                    print(f"{a['instance_id']} call {st['call']} [{name}] {one_line(text, 240)}")
                    break
    print(f"-- {hits} hits")


def cmd_compare(args) -> None:
    da, ma, ia = load_run(args.a)
    db, mb, ib = load_run(args.b)
    A = {a["instance_id"]: a for _, a in ia}
    B = {a["instance_id"]: a for _, a in ib}
    common = sorted(set(A) & set(B))
    ra, rb = sum(A[i]["resolved"] for i in common), sum(B[i]["resolved"] for i in common)
    print(f"# {ma.get('run_id')} vs {mb.get('run_id')} on {len(common)} common tasks: {ra} → {rb}\n")
    print("| task | A | B | A primary | B primary |\n|---|---|---|---|---|")
    for i in common:
        x, y = A[i], B[i]
        mark = "↑" if (y["resolved"] and not x["resolved"]) else "↓" if (x["resolved"] and not y["resolved"]) else ""
        print(f"| {i} {mark} | {'✅' if x['resolved'] else '❌'} | {'✅' if y['resolved'] else '❌'} | {x['primary']} | {y['primary']} |")
    only = sorted(set(A) ^ set(B))
    if only:
        print(f"\nnot in both: {', '.join(only)}")
    print("\n## Config diff")
    ca, cb = ma.get("config") or {}, mb.get("config") or {}
    for name in sorted(set(ca) | set(cb)):
        x, y = (ca.get(name) or "").splitlines(), (cb.get(name) or "").splitlines()
        if x != y:
            print("```diff\n" + "\n".join(difflib.unified_diff(x, y, f"A/{name}", f"B/{name}", lineterm="", n=1)) + "\n```")
    for k in ("budget", "compaction"):
        if ma.get(k) != mb.get(k):
            print(f"- {k}: {ma.get(k)} → {mb.get(k)}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("summary"); s.add_argument("run"); s.add_argument("--out"); s.set_defaults(fn=cmd_summary)
    s = sub.add_parser("task"); s.add_argument("run"); s.add_argument("instance_id"); s.add_argument("--full", action="store_true"); s.set_defaults(fn=cmd_task)
    s = sub.add_parser("grep"); s.add_argument("run"); s.add_argument("pattern"); s.add_argument("--field", default="all", choices=["action", "result", "thought", "all"]); s.set_defaults(fn=cmd_grep)
    s = sub.add_parser("compare"); s.add_argument("a"); s.add_argument("b"); s.set_defaults(fn=cmd_compare)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
