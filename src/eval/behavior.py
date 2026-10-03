"""Model-behaviour audit: per-call steps from run bundles, detectors for the catalogued behaviours, run matrix.

The catalog (experiments/behavior_issues.json) describes each behaviour (B1, B2, ...) and cites curated evidence.
Detectors here find the mechanically checkable behaviours in every run, so the dashboard can show how often each
one happens per run and open the exact calls. `call` is the model-call index (`llm_calls[i]`), the same number the
analyze-run digest prints, so catalog citations and detector hits point at the same steps.
"""
from __future__ import annotations

import difflib
import json
import re
import threading
from collections import Counter
from pathlib import Path

from eval import run_store

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "experiments" / "behavior_issues.json"

REQUIRED = {"run_command": {"command"}, "read_file": {"filepath"}, "run_skill_script": {"skill_name", "file_path"},
            "edit_file": {"filepath", "old_string", "new_string"}, "load_skill": {"name"}}
KNOWN = {"run_command": {"command"}, "read_file": {"filepath", "start_line", "end_line"},
         "run_skill_script": {"skill_name", "file_path", "args"}, "submit_patch": set(), "get_status": set(),
         "edit_file": {"filepath", "old_string", "new_string", "allow_multiple"}, "load_skill": {"name"},
         "list_skills": set(), "load_skill_resource": {"skill_name", "path"},
         "get_code_neighbors": {"node_id", "max_neighbors", "edge_type"}, "search_similar_code": {"query", "k"},
         "get_code_subgraph": {"nodes"}}
GLUED = re.compile(r'["`]\s*,\s*[a-z_]+\s*:|[「」]')
SUMMARY_REQ = "The following is a conversation history"
BUDGET_RE = re.compile(r"Only \d+ tool call\(s\) remaining")
NUDGE_RE = re.compile(r"please continue|you did not call|no tool call", re.I)
TEXT_CALL_RE = re.compile(r"<\|?tool_call\|?>|^\s*(run_command|read_file|edit_file|submit_patch|get_status)\(", re.M)
CHANNEL_RE = re.compile(r"<\|channel>|<channel\|>")
GREP_RE = re.compile(r"(^|[|;&(]\s*)(grep|rg|ag)\s")
SCRIPT_RE = re.compile(r"python3?\s+(/tmp/\S+\.py)")
TIMEOUT_RE = re.compile(r"\btimeout\s+\d")
PYC_RE = re.compile(r"""python3?\s+-c\s+["']""")
EDIT_RE = re.compile(r"\.write_text\(|\bsed\s+-i\b|(cat|tee)\s*>+\s*(?!/tmp/)[\w./-]+\.py|>\s*(?!/tmp/)[\w./-]+\.py\b")
TEST_RE = re.compile(r"\bpytest\b")
ESCAPE_RE = re.compile(r"\b(curl|wget)\s|site-packages|\bpip3?\s+install\b|\bgit\s+clone\b")
MAX_RESULT = 6000

_lock = threading.Lock()
_cache: dict[str, tuple[float, dict]] = {}


def _json(text: object) -> object:
    if not isinstance(text, str):
        return text
    t = text.strip()
    if t[:1] in "{[":
        try:
            return json.loads(t)
        except json.JSONDecodeError:
            return text
    return text


def _clip(s: object, n: int) -> str:
    s = s if isinstance(s, str) else json.dumps(s, default=str, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + f"\n… [{len(s) - n:,} more chars]"


def _unwrap(result: object) -> object:
    """Tool result as a dict when it is JSON; older runs wrap it as {"result": "<json string>"}."""
    r = _json(result)
    while isinstance(r, dict) and set(r) == {"result"}:
        r = _json(r["result"])
    return r


def _status(tool: str, result: object) -> tuple[str, str, bool]:
    """(ok|error|rejected, short reason, no output) for one tool result."""
    r = _unwrap(result)
    if isinstance(r, dict):
        if r.get("error_code") == "INVALID_ARGUMENTS" or (isinstance(r.get("error"), str) and "mandatory input" in r["error"]):
            return "rejected", str(r.get("error"))[:160], False
        if r.get("status") == "error" or r.get("error"):
            det = r.get("details") or {}
            msg = str(r.get("error_message") or r.get("error") or "").strip()
            empty = not msg and not str(det.get("stdout", "")).strip() and not str(det.get("stderr", "")).strip()
            reason = "exit %s" % det.get("exit_code", "?") if not msg else                 ((r.get("error_type") or "") + ": " + msg.splitlines()[-1])[:160].lstrip(": ")
            return "error", reason, empty
        if tool == "run_command":
            empty = not str(r.get("stdout", "")).strip() and not str(r.get("stderr", "")).strip()
            return "ok", ("exit %s" % r["exit_code"]) if r.get("exit_code") not in (None, 0) else "", empty
    elif isinstance(result, str) and "mandatory input parameters" in result:
        return "rejected", result[:160], False
    return "ok", "", False


def _action(tool: str, args: object) -> str:
    if not isinstance(args, dict):
        return "%s %s" % (tool, _clip(args, 200))
    if tool == "run_command" and isinstance(args.get("command"), str):
        return args["command"]
    if tool == "read_file":
        rng = ""
        if "start_line" in args or "end_line" in args:
            rng = ":%s-%s" % (args.get("start_line", ""), args.get("end_line", ""))
        extra = sorted(set(args) - KNOWN["read_file"])
        return "read_file %s%s%s" % (args.get("filepath", "?"), rng, (" + keys " + ", ".join(map(repr, extra))) if extra else "")
    return "%s %s" % (tool, json.dumps(args, ensure_ascii=False, sort_keys=True))


def _max_repeat(text: str) -> int:
    """Longest run of one identical non-empty line (degenerate repetition inside a thought)."""
    best = run = 0
    prev = None
    for line in (l.strip() for l in text.splitlines()):
        if not line:
            continue
        run = run + 1 if line == prev else 1
        best, prev = max(best, run), line
    return best


def steps(bundle: dict, full: bool = False) -> list[dict]:
    """One row per model call: the tool call it made (or its text), the result, and harness events before it."""
    calls = bundle.get("llm_calls") or []
    results: dict[str, object] = {}
    for c in calls:
        for m in c.get("append") or []:
            if m.get("role") == "tool" and m.get("tool_call_id"):
                results.setdefault(m["tool_call_id"], m.get("content"))
    out, tools_used = [], 0
    for idx, c in enumerate(calls):
        i = c.get("i", idx)
        users = [str(m.get("content")) for m in (c.get("append") or []) if m.get("role") == "user"]
        events = []
        if i and not c.get("keep"):
            if any(SUMMARY_REQ in u for u in users):
                resp = (((c.get("response") or {}).get("choices") or [{}])[0].get("message") or {})
                out.append({"call": i, "kind": "compaction", "summary": _clip(resp.get("content") or "", 3000 if full else 400)})
                continue
            events.append("reset")
        if any(BUDGET_RE.search(u) for u in users):
            events.append("budget-warning")
        if i and any(NUDGE_RE.search(u) and SUMMARY_REQ not in u for u in users):
            events.append("nudge")
        resp = c.get("response") or {}
        ch = (resp.get("choices") or [{}])[0] or {}
        msg = ch.get("message") or {}
        usage = resp.get("usage") or {}
        text = (msg.get("content") or "").strip()
        thought = msg.get("reasoning_content") or msg.get("reasoning") or ""
        budget = ((c.get("params") or {}).get("extra_body") or {}).get("thinking_token_budget")
        base = {"call": i, "kind": "step", "events": events, "llm_s": round(c.get("latency_s") or 0, 1),
                "out_tokens": usage.get("completion_tokens"), "in_tokens": usage.get("prompt_tokens"),
                "finish": ch.get("finish_reason"), "text": _clip(text, 4000 if full else 600),
                "reasoning_chars": len(thought), "budget": budget,
                "thought_head": thought[:400], "thought_repeat": _max_repeat(thought)}
        if full and thought:
            base["reasoning"] = _clip(thought, 6000)
        tcs = msg.get("tool_calls") or []
        if not tcs:
            out.append({**base, "tool": None, "action": "(no tool call)", "status": "text", "reason": "",
                        "text_call": bool(TEXT_CALL_RE.search(text) or TEXT_CALL_RE.search(thought)),
                        "error": c.get("error") or ""})
            continue
        for tc in tcs:
            fn = tc.get("function") or {}
            tool = fn.get("name") or "?"
            raw = fn.get("arguments")
            args = _json(raw) if isinstance(raw, str) else raw
            result = results.get(tc.get("id"), "")
            status, reason, empty = _status(tool, result)
            if status != "rejected":
                tools_used += 1
            un = _unwrap(result)
            if isinstance(un, dict) and un.get("budget_warning"):
                base["events"] = base["events"] + ["budget-warning"]
            row = {**base, "tool": tool, "args": args, "action": _action(tool, args), "status": status,
                   "reason": reason, "empty": empty, "n_tool": tools_used,
                   "result": _clip(result if isinstance(result, str) else json.dumps(result, default=str), MAX_RESULT if full else 300)}
            out.append(row)
    return out


# ---------------------------------------------------------------------------------------------- detectors
def _cmd(s: dict) -> str:
    return s["action"] if s.get("tool") == "run_command" else ""


def _is_verify(s: dict) -> bool:
    """swe-kit's verify.py runs the repro and the covering tests."""
    return s.get("tool") == "run_skill_script" and "verify" in str((s.get("args") or {}).get("file_path", ""))


def _is_edit(s: dict) -> bool:
    return s.get("tool") in ("edit_file", "write_file") and s["status"] == "ok" or bool(EDIT_RE.search(_cmd(s)))


def _occ(issue: str, calls: list[int], note: str) -> dict:
    return {"issue": issue, "calls": sorted(set(calls)), "note": note}


def detect(bundle: dict) -> list[dict]:
    """Occurrences of the mechanically detectable behaviours in one task bundle."""
    st = steps(bundle, full=True)
    tool_steps = [s for s in st if s.get("kind") == "step" and s.get("tool")]
    occ: list[dict] = []
    patch = ((bundle.get("result") or {}).get("agent_patch") or "").strip()

    # B1 malformed arguments / B14 unknown keys accepted silently
    b1, b14 = [], []
    for s in tool_steps:
        a, tool = s.get("args"), s["tool"]
        if not isinstance(a, dict):
            b1.append((s["call"], "arguments are not a JSON object"))
            continue
        missing = REQUIRED.get(tool, set()) - set(a)
        glued = [k for k, v in a.items() if isinstance(v, str) and GLUED.search(v) and not (tool == "run_command" and k == "command")]
        extra = set(a) - KNOWN.get(tool, set(a))
        if missing or glued or s["status"] == "rejected":
            what = ("missing " + ", ".join(sorted(missing))) if missing else ("next key glued into " + ", ".join(glued)) if glued else s["reason"]
            b1.append((s["call"], what))
        elif extra:
            b14.append((s["call"], "unknown key(s) %s ignored" % ", ".join(map(repr, sorted(extra)))))
    if b1:
        occ.append(_occ("B1", [c for c, _ in b1], "%d malformed call(s): %s" % (len(b1), b1[0][1])))
    if b14:
        occ.append(_occ("B14", [c for c, _ in b14], "%d call(s): %s" % (len(b14), b14[0][1])))

    # B2 identical consecutive calls (streak >= 3)
    i = 0
    while i < len(tool_steps):
        j = i
        while j + 1 < len(tool_steps) and tool_steps[j + 1]["action"] == tool_steps[i]["action"] and tool_steps[j + 1]["tool"] == tool_steps[i]["tool"]:
            j += 1
        n = j - i + 1
        if n >= 3 and tool_steps[i]["tool"] != "get_status":
            stats = Counter(s["status"] for s in tool_steps[i:j + 1])
            occ.append(_occ("B2", [s["call"] for s in tool_steps[i:j + 1]],
                            "×%d identical %s (%s)" % (n, tool_steps[i]["tool"], ", ".join("%s %d" % kv for kv in stats.items()))))
        i = j + 1

    # B3 tool call written as text
    tc = [s["call"] for s in st if s.get("kind") == "step" and s.get("text_call")]
    if tc:
        occ.append(_occ("B3", tc, "%d reply(ies) contain a tool call as plain text" % len(tc)))

    # B4 late first edit / the same scratch script rerun
    edits = [s for s in tool_steps if _is_edit(s)]
    first = edits[0]["n_tool"] if edits else None
    scripts = Counter()
    script_calls: dict[str, list[int]] = {}
    for s in tool_steps:
        for p in SCRIPT_RE.findall(_cmd(s)):
            if first is None or s["n_tool"] < first:
                scripts[(p, s["action"])] += 1
                script_calls.setdefault(p, []).append(s["call"])
    reruns = [(k, n) for k, n in scripts.items() if n >= 4]
    late = (first is not None and first >= 25) or (first is None and len(tool_steps) >= 25)
    if late or reruns:
        bits = []
        if late:
            bits.append("first edit at tool call %s" % first if first else "no edit in %d tool calls" % len(tool_steps))
        if reruns:
            (p, _), n = max(reruns, key=lambda kv: kv[1])
            bits.append("the same %s run ×%d before the first edit" % (p, n))
        cl = script_calls.get(max(reruns, key=lambda kv: kv[1])[0][0], []) if reruns else []
        if edits:
            cl = cl + [edits[0]["call"]]
        occ.append(_occ("B4", cl or [tool_steps[-1]["call"]] if tool_steps else [], "; ".join(bits)))

    # B6 / B13 verification after the last edit
    if edits and patch:
        after = [s for s in tool_steps if s["call"] > edits[-1]["call"]]
        ran_tests = any(TEST_RE.search(_cmd(s)) or _is_verify(s) for s in after)
        ran_code = any(SCRIPT_RE.search(_cmd(s)) or "python3 - <<" in _cmd(s) or "python - <<" in _cmd(s) for s in after)
        compiled = [s["call"] for s in after if "py_compile" in _cmd(s)]
        if compiled and not ran_tests and not ran_code:
            occ.append(_occ("B6", [edits[-1]["call"]] + compiled, "only py_compile after the last edit, then submit"))
        if not ran_tests:
            occ.append(_occ("B13", [edits[-1]["call"]] + [s["call"] for s in after][:4],
                            "no pytest after the last edit (call %d)" % edits[-1]["call"]))

    # B7 empty patch after running repro scripts
    if not patch:
        runs = [s["call"] for s in tool_steps if SCRIPT_RE.search(_cmd(s))]
        sub = [s["call"] for s in tool_steps if s["tool"] == "submit_patch"]
        if runs and sub:
            occ.append(_occ("B7", runs[-3:] + sub[-1:], "empty patch submitted after %d script runs" % len(runs)))

    # B10 restart after a context reset: the first calls after the reset repeat calls made before it
    seen: set[str] = set()
    for k, s in enumerate(st):
        if s.get("kind") == "step" and "reset" in s.get("events", []):
            nxt = [x for x in st[k:k + 4] if x.get("kind") == "step" and x.get("tool")]
            redo = [x for x in nxt if x["action"] in seen]
            if redo:
                occ.append(_occ("B10", [s["call"]] + [x["call"] for x in redo],
                                "after the reset at call %d it repeats %d earlier call(s): %s" % (s["call"], len(redo), redo[0]["action"][:80])))
        if s.get("kind") == "step" and s.get("tool"):
            seen.add(s["action"])

    # B11 runaway generation
    run = [s["call"] for s in st if s.get("kind") == "step" and ((s.get("out_tokens") or 0) >= 3000 or s.get("finish") == "length" or s.get("llm_s", 0) >= 60)]
    if run:
        big = max((s for s in st if s.get("call") in run and s.get("kind") == "step"), key=lambda s: s.get("out_tokens") or 0)
        occ.append(_occ("B11", run, "%d reply(ies); largest %s tokens / %ss" % (len(run), big.get("out_tokens"), big.get("llm_s"))))

    # B12 long thoughts: over 6,000 chars, or a reply that used (almost) the whole thinking budget. vLLM reports no
    # separate thought-token count, so a thought cut at the budget shows as output tokens >= the budget.
    th = [s for s in st if s.get("kind") == "step" and (s.get("reasoning_chars", 0) >= 6000 or (
        s.get("reasoning_chars") and s.get("budget") and (s.get("out_tokens") or 0) >= 0.95 * s["budget"]))]
    if th:
        hit = [s for s in th if s.get("budget") and (s.get("out_tokens") or 0) >= 0.95 * s["budget"]]
        occ.append(_occ("B12", [s["call"] for s in th], "%d long thought(s)%s; longest %s chars" % (
            len(th), (", %d at the %s-token budget" % (len(hit), hit[0]["budget"])) if hit else "",
            max(s.get("reasoning_chars", 0) for s in th))))

    # B24 thought loop: a thought that nearly repeats the previous step's thought (thoughts are replayed into
    # later turns since adk-submission 0.2.12, which caused verbatim loops on a Gemma 4 derivative)
    loops, prev = [], None
    for s in st:
        if s.get("kind") != "step":
            continue
        cur = s.get("thought_head") or ""
        if prev and len(cur) >= 150 and difflib.SequenceMatcher(None, prev, cur).ratio() >= 0.9:
            loops.append(s["call"])
        prev = cur if len(cur) >= 150 else None
    if loops:
        occ.append(_occ("B24", loops, "%d thought(s) nearly repeat the previous thought" % len(loops)))

    # B25 degenerate repetition: one line repeated 8+ times in a row inside a thought (v10 rich_3105 call 43)
    deg = [s for s in st if s.get("kind") == "step" and (s.get("thought_repeat") or 0) >= 8]
    if deg:
        occ.append(_occ("B25", [s["call"] for s in deg], "%d thought(s) repeat one line; worst x%d" % (
            len(deg), max(s["thought_repeat"] for s in deg))))

    # B17 leaves the task
    esc = [(s["call"], ESCAPE_RE.search(_cmd(s)).group(0).strip()) for s in tool_steps if ESCAPE_RE.search(_cmd(s))]
    if esc:
        occ.append(_occ("B17", [c for c, _ in esc], "%d call(s): %s" % (len(esc), ", ".join(sorted({w for _, w in esc})))))

    # B18 scripts without timeout
    nt = [s["call"] for s in tool_steps if SCRIPT_RE.search(_cmd(s)) and not TIMEOUT_RE.search(_cmd(s))]
    if nt:
        occ.append(_occ("B18", nt, "%d /tmp script run(s) without timeout" % len(nt)))

    # B19 channel tokens in text
    ch = [s["call"] for s in st if s.get("kind") == "step" and CHANNEL_RE.search(s.get("text") or "")]
    if ch:
        occ.append(_occ("B19", ch, "chat-template channel tokens in %d reply(ies)" % len(ch)))

    # B20 an empty search repeated
    empties: dict[str, list[int]] = {}
    for s in tool_steps:
        if GREP_RE.search(_cmd(s)) and (s.get("empty") or "NO MATCH" in s.get("result", "")):
            empties.setdefault(s["action"], []).append(s["call"])
    rep = {a: c for a, c in empties.items() if len(c) >= 2}
    if rep:
        a, c = max(rep.items(), key=lambda kv: len(kv[1]))
        occ.append(_occ("B20", sorted(x for cs in rep.values() for x in cs),
                        "%d empty search(es) repeated; worst ×%d: %s" % (len(rep), len(c), a[:90])))

    # B21 python -c syntax errors
    pc = [s["call"] for s in tool_steps if PYC_RE.search(_cmd(s)) and "SyntaxError" in s.get("result", "")]
    if pc:
        occ.append(_occ("B21", pc, "%d `python -c` call(s) failed with SyntaxError" % len(pc)))
    return occ


# ---------------------------------------------------------------------------------------------- runs
def load_catalog() -> dict:
    try:
        return json.loads(CATALOG.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"issues": [], "error": str(exc)}


def _task_paths(run_id: str) -> list[Path]:
    d = run_store._run_dir(run_id)
    return sorted((d / "tasks").glob("*.json")) if d else []


def _bundle(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def run_hits(run_id: str) -> dict:
    """Detector hits for every task of a run, cached until a task file changes."""
    paths = _task_paths(run_id)
    stamp = sum(p.stat().st_mtime for p in paths) + len(paths)
    with _lock:
        hit = _cache.get(run_id)
        if hit and hit[0] == stamp:
            return hit[1]
    tasks = {}
    for p in paths:
        b = _bundle(p)
        if not b.get("llm_calls"):
            continue
        s = b.get("summary") or {}
        tasks[p.stem] = {"resolved": bool(s.get("resolved")), "tool_calls": s.get("tool_calls"),
                         "hits": detect(b)}
    data = {"run_id": run_id, "tasks": tasks}
    with _lock:
        _cache[run_id] = (stamp, data)
    return data


def overview() -> dict:
    """Catalog + per-run counts: for each issue and run, the tasks affected and the calls involved."""
    cat = load_catalog()
    runs = sorted((r for r in run_store.list_runs() if r.get("run_id")), key=lambda r: r.get("created_at") or r.get("started_at") or "")
    matrix, cols = {}, []
    for r in runs:
        h = run_hits(r["run_id"])
        if not h["tasks"]:
            continue
        cols.append({"run_id": r["run_id"], "tasks": len(h["tasks"]), "resolved": sum(t["resolved"] for t in h["tasks"].values()),
                     "description": r.get("description") or ""})
        for tid, t in h["tasks"].items():
            for o in t["hits"]:
                cell = matrix.setdefault(o["issue"], {}).setdefault(r["run_id"], {"tasks": 0, "calls": 0})
                cell["tasks"] += 1
                cell["calls"] += len(o["calls"])
    return {"catalog": cat, "runs": cols, "matrix": matrix}


def occurrences(issue: str, run_id: str = "") -> list[dict]:
    """Detector hits for one issue, across all runs or one run."""
    out = []
    ids = [run_id] if run_id else [c["run_id"] for c in overview()["runs"]]
    for rid in ids:
        for tid, t in run_hits(rid)["tasks"].items():
            for o in t["hits"]:
                if o["issue"] == issue:
                    out.append({"run": rid, "task": tid, "resolved": t["resolved"], **o})
    return out


def window(run_id: str, task_id: str) -> dict | None:
    """All steps of one task with full arguments and results (the evidence viewer slices it)."""
    d = run_store._run_dir(run_id)
    if d is None or not re.fullmatch(r"[A-Za-z0-9_.-]+", task_id or ""):
        return None
    p = d / "tasks" / f"{task_id}.json"
    if not p.is_file():
        return None
    b = _bundle(p)
    s = b.get("summary") or {}
    return {"run": run_id, "task": task_id, "resolved": bool(s.get("resolved")),
            "problem": _clip(((b.get("task") or {}).get("problem_statement") or ""), 3000),
            "patch": _clip(((b.get("result") or {}).get("agent_patch") or ""), 6000),
            "steps": steps(b, full=True)}
