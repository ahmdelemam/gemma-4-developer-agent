"""Read eval runs (manifest + per-task bundles) and derive debug metrics for the score page.

A run dir looks like <runs>/<run_id>/{manifest.json, notes.json, tasks/<instance_id>.json}.
scripts/run_eval.py writes it on the VM and into Google Drive; Drive for Desktop syncs it here.
notes.json holds edits made on the page (description) so the runner never overwrites them.
"""
from __future__ import annotations

import datetime as dt
import difflib
import json
import os
import re
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_cache: dict[str, tuple[float, dict]] = {}
_lock = threading.Lock()


def runs_dirs() -> list[Path]:
    dirs = []
    env = os.environ.get("GEMMA_RUNS_DIR", "")
    if env:
        dirs.append(Path(env))
    dirs += [Path("G:/My Drive/gemma/runs"), ROOT / "experiments" / "runs"]
    seen, out = set(), []
    for d in dirs:
        key = str(d.resolve()) if d.exists() else str(d)
        if d.is_dir() and key not in seen:
            seen.add(key)
            out.append(d)
    return out


def _read(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _run_dir(run_id: str) -> Path | None:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", run_id or ""):
        return None
    for base in runs_dirs():
        d = base / run_id
        if (d / "manifest.json").is_file():
            return d
    return None


def _notes(d: Path) -> dict:
    return _read(d / "notes.json") or {}


def set_notes(run_id: str, description: str) -> dict:
    d = _run_dir(run_id)
    if d is None:
        raise FileNotFoundError(run_id)
    notes = _notes(d)
    notes["description"] = description
    tmp = d / "notes.json.part"
    tmp.write_text(json.dumps(notes, indent=1), encoding="utf-8")
    os.replace(tmp, d / "notes.json")
    return notes


def list_runs() -> list[dict]:
    runs = []
    for base in runs_dirs():
        for d in base.iterdir():
            m = _read(d / "manifest.json") if d.is_dir() else None
            if not m:
                continue
            res = m.get("results") or []
            runs.append({
                "run_id": m.get("run_id", d.name),
                "description": _notes(d).get("description", m.get("description", "")),
                "label": m.get("label", ""),
                "created_at": m.get("created_at", ""),
                "status": m.get("status", ""),
                "total": len(m.get("task_ids") or []),
                "done": len(res),
                "resolved": sum(1 for r in res if r.get("resolved")),
                "source": str(base),
                **run_times(m),
            })
    runs.sort(key=lambda r: r["created_at"], reverse=True)
    return runs


# --------------------------------------------------------------------------- analysis

def _files(patch: str) -> list[str]:
    return sorted(set(re.findall(r"^\+\+\+ b/(\S+)", patch or "", re.M)))


def _parse_result(text: object) -> dict | None:
    if isinstance(text, dict):
        return text
    if not isinstance(text, str):
        return None
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.S)
        if not m:
            return None
        try:
            data = json.loads(m.group(0))
        except json.JSONDecodeError:
            return None
    if isinstance(data, dict) and "result" in data and isinstance(data["result"], str):
        inner = _parse_result(data["result"])
        return inner or data
    return data if isinstance(data, dict) else None


def rebuild_messages(calls: list[dict]) -> list[list]:
    """Undo the prefix delta stored by RawCapture: full message list per call."""
    out, prev = [], []
    for c in calls:
        msgs = prev[: int(c.get("keep") or 0)] + list(c.get("append") or [])
        out.append(msgs)
        prev = msgs
    return out


def end_reason(bundle: dict, submitted: bool) -> str:
    err = ((bundle.get("result") or {}).get("error") or "").lower()
    patch = (bundle.get("result") or {}).get("agent_patch") or ""
    if "runner crash" in err or "sandbox execution error" in err:
        return "crash"
    if "session timeout" in err or "timed out" in err:
        return "time limit"
    if "turns budget" in err or "llm turns" in err:
        return "turn limit"
    if submitted:
        return "submitted"
    if "without calling submit_patch" in err and not patch:
        return "gave up (no patch)"
    return "stopped without submit"


def outcome(bundle: dict) -> str:
    s = bundle.get("summary") or {}
    r = bundle.get("result") or {}
    if s.get("resolved"):
        return "resolved"
    if not (r.get("agent_patch") or "").strip():
        return "empty patch"
    if "failed to apply" in (r.get("error") or "").lower():
        return "patch did not apply"
    return "tests failed"


SHELL_EDIT_RE = re.compile(r"OLD_EOF|\.write_text\(|\bsed\s+-i\b|cat\s+>\s*(?!/tmp/)[\w./-]+\.py\b")


def _is_shell_edit(args) -> bool:
    """A run_command that changes source: the prompt's heredoc EDIT template, sed -i, or a new file in the repo."""
    cmd = (args or {}).get("command") if isinstance(args, dict) else args
    return isinstance(cmd, str) and bool(SHELL_EDIT_RE.search(cmd))


def analyze_task(bundle: dict) -> dict:
    trace = bundle.get("trace") or {}
    entries = trace.get("entries") if isinstance(trace, dict) else trace
    entries = entries if isinstance(entries, list) else []
    calls = bundle.get("llm_calls") or []

    tools: dict[str, dict] = {}
    seen: dict[str, int] = {}
    repeats = 0
    first_edit = None
    n_tool = 0
    pending: list[dict] = []
    for e in entries:
        t = e.get("type")
        if t == "tool_call":
            n_tool += 1
            name = e.get("tool", "?")
            key = name + json.dumps(e.get("args"), sort_keys=True, default=str)
            seen[key] = seen.get(key, 0) + 1
            if seen[key] > 1:
                repeats += 1
            if first_edit is None and (name == "edit_file" or (name == "run_command" and _is_shell_edit(e.get("args")))):
                first_edit = n_tool
            st = tools.setdefault(name, {"calls": 0, "errors": 0, "truncated": 0, "chars": 0, "error_types": {}})
            st["calls"] += 1
            pending.append(e)
        elif t == "tool_response":
            name = e.get("tool", "?")
            st = tools.setdefault(name, {"calls": 0, "errors": 0, "truncated": 0, "chars": 0, "error_types": {}})
            res = e.get("result") or ""
            st["chars"] += len(res) if isinstance(res, str) else len(json.dumps(res, default=str))
            parsed = _parse_result(res) or {}
            if parsed.get("status") == "error":
                st["errors"] += 1
                et = parsed.get("error_type") or "error"
                st["error_types"][et] = st["error_types"].get(et, 0) + 1
            if parsed.get("is_truncated") or (isinstance(res, str) and len(res) >= 5000):
                st["truncated"] += 1

    submitted = any(e.get("type") == "tool_call" and e.get("tool") == "submit_patch" for e in entries)
    prompt_tokens, completion_tokens, finish, latency = [], [], [], []
    for c in calls:
        resp = c.get("response") or {}
        usage = resp.get("usage") or {}
        prompt_tokens.append(usage.get("prompt_tokens"))
        completion_tokens.append(usage.get("completion_tokens"))
        ch = (resp.get("choices") or [{}])[0] or {}
        finish.append(ch.get("finish_reason"))
        latency.append(c.get("latency_s"))
    agent_files = _files((bundle.get("result") or {}).get("agent_patch", ""))
    gold_files = _files((bundle.get("task") or {}).get("gold_patch", ""))
    hit = bool(set(agent_files) & set(gold_files)) if agent_files else False
    s = bundle.get("summary") or {}
    return {
        **s,
        "outcome": outcome(bundle),
        "end_reason": end_reason(bundle, submitted),
        "submitted": submitted,
        "agent_files": agent_files,
        "gold_files": gold_files,
        "file_hit": hit,
        "tools": tools,
        "tool_errors": sum(t["errors"] for t in tools.values()),
        "repeated_calls": repeats,
        "first_edit_call": first_edit,
        "nudges": sum(1 for e in entries if e.get("type") == "continuation_nudge"),
        # A compaction restarts the context: a later call keeps nothing and re-sends the system prompt.
        "compactions": max(
            sum(1 for e in entries if e.get("type") == "compaction"),
            sum(1 for c in calls[1:] if not c.get("keep") and any(m.get("role") == "system" for m in c.get("append") or [])),
        ),
        "n_llm_calls": len(calls),
        # the agent loop alone (what max_time_minutes caps): wall_seconds also covers sandbox setup and grading
        "agent_seconds": round(trace["duration_s"], 1) if isinstance(trace, dict) and trace.get("duration_s") else None,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "finish_reasons": finish,
        "latency": latency,
        "max_prompt_tokens": max([p for p in prompt_tokens if isinstance(p, int)], default=None),
        "max_output_tokens": max([p for p in completion_tokens if isinstance(p, int)], default=None),
        "output_limit": max([(c.get("params") or {}).get("max_completion_tokens") or 0 for c in calls], default=0) or None,
        "length_stops": sum(1 for f in finish if f and str(f).lower() in ("length", "max_tokens")),
        "llm_errors": sum(1 for c in calls if c.get("error")),
    }


def _load_bundle(path: Path) -> dict | None:
    key = str(path)
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return None
    with _lock:
        hit = _cache.get(key)
        if hit and hit[0] == mtime:
            return hit[1]
    data = _read(path)
    if data is None:
        return None
    data["_analysis"] = analyze_task(data)
    with _lock:
        _cache[key] = (mtime, data)
    return data


def _aggregate(rows: list[dict]) -> dict:
    n = len(rows) or 1
    tools: dict[str, dict] = {}
    reasons: dict[str, int] = {}
    outcomes: dict[str, int] = {}
    for r in rows:
        reasons[r["end_reason"]] = reasons.get(r["end_reason"], 0) + 1
        outcomes[r["outcome"]] = outcomes.get(r["outcome"], 0) + 1
        for name, st in r["tools"].items():
            agg = tools.setdefault(name, {"calls": 0, "errors": 0, "truncated": 0, "chars": 0, "error_types": {}})
            for k in ("calls", "errors", "truncated", "chars"):
                agg[k] += st[k]
            for et, c in st["error_types"].items():
                agg["error_types"][et] = agg["error_types"].get(et, 0) + c

    def mean(key: str) -> float | None:
        vals = [r[key] for r in rows if isinstance(r.get(key), (int, float)) and not isinstance(r.get(key), bool)]
        return round(sum(vals) / len(vals), 1) if vals else None

    return {
        "tasks": len(rows),
        "resolved": sum(1 for r in rows if r.get("resolved")),
        "submitted": sum(1 for r in rows if r["submitted"]),
        "empty_patch": outcomes.get("empty patch", 0),
        "file_hit": sum(1 for r in rows if r["file_hit"]),
        "mean_tool_calls": mean("tool_calls"),
        "mean_llm_calls": mean("n_llm_calls"),
        "mean_wall_seconds": mean("wall_seconds"),
        "mean_agent_seconds": mean("agent_seconds"),
        "mean_max_prompt_tokens": mean("max_prompt_tokens"),
        "mean_first_edit_call": mean("first_edit_call"),
        "repeated_calls": sum(r["repeated_calls"] for r in rows),
        "nudges": sum(r["nudges"] for r in rows),
        "compactions": sum(r["compactions"] for r in rows),
        "length_stops": sum(r["length_stops"] for r in rows),
        "tool_errors": sum(r["tool_errors"] for r in rows),
        "end_reasons": reasons,
        "outcomes": outcomes,
        "tools": tools,
        "resolve_rate": round(100 * sum(1 for r in rows if r.get("resolved")) / n, 1),
    }


def get_run(run_id: str) -> dict | None:
    d = _run_dir(run_id)
    if d is None:
        return None
    m = _read(d / "manifest.json") or {}
    rows = []
    for iid in m.get("task_ids") or []:
        b = _load_bundle(d / "tasks" / f"{iid}.json")
        if b is not None:
            rows.append(b["_analysis"])
    done = {r["instance_id"] for r in rows}
    pending = [i for i in (m.get("task_ids") or []) if i not in done]
    return {
        "run_id": m.get("run_id", run_id),
        "description": _notes(d).get("description", m.get("description", "")),
        "label": m.get("label", ""),
        "created_at": m.get("created_at", ""),
        "finished_at": m.get("finished_at", ""),
        "status": m.get("status", ""),
        "budget": m.get("budget"),
        "compaction": m.get("compaction"),
        "env": m.get("env"),
        "config": m.get("config") or {},
        "task_ids": m.get("task_ids") or [],
        "pending": pending,
        "rows": rows,
        "summary": _aggregate(rows),
        "dir": str(d),
        **run_times(m),
    }


def get_task(run_id: str, instance_id: str) -> dict | None:
    d = _run_dir(run_id)
    if d is None or not re.fullmatch(r"[A-Za-z0-9_.-]+", instance_id or ""):
        return None
    b = _load_bundle(d / "tasks" / f"{instance_id}.json")
    if b is None:
        return None
    out = {k: v for k, v in b.items() if k != "_analysis"}
    out["analysis"] = b["_analysis"]
    out["messages"] = rebuild_messages(b.get("llm_calls") or [])
    out["trajectory"] = trajectory(b.get("llm_calls") or [])
    return out


def trajectory(calls: list[dict]) -> list[dict]:
    """The whole loop once: every message in the order it was first sent, tagged with the call
    that sent it; a context reset (compaction) is marked instead of repeating the history."""
    out = []
    for c in calls:
        if c.get("i", 0) and not c.get("keep"):
            fresh = any(m.get("role") == "system" for m in c.get("append") or [])
            out.append({"call": c.get("i"), "event": "compaction: new context starts here" if fresh
                        else "compaction: summary request (separate context)"})
        out += [{"call": c.get("i"), **m} for m in c.get("append") or []]
    return out


def run_times(m: dict) -> dict:
    """Start/end of the task loop from the manifest; elapsed counts to now while running."""
    start, end = _ts(m.get("created_at")), _ts(m.get("finished_at"))
    now = dt.datetime.now(dt.timezone.utc)
    return {
        "started_at": m.get("created_at", ""),
        "finished_at": m.get("finished_at", ""),
        "elapsed_seconds": round(((end or now) - start).total_seconds()) if start else None,
    }


def _ts(s: object) -> dt.datetime | None:
    try:
        return dt.datetime.fromisoformat(str(s)) if s else None
    except ValueError:
        return None


def compare(a: str, b: str) -> dict | None:
    ra, rb = get_run(a), get_run(b)
    if ra is None or rb is None:
        return None
    diffs = {}
    for name in sorted(set(ra["config"]) | set(rb["config"])):
        x = (ra["config"].get(name) or "").splitlines()
        y = (rb["config"].get(name) or "").splitlines()
        if x != y:
            diffs[name] = list(difflib.unified_diff(x, y, f"{a}/{name}", f"{b}/{name}", lineterm="", n=2))
    by_a = {r["instance_id"]: r for r in ra["rows"]}
    by_b = {r["instance_id"]: r for r in rb["rows"]}
    tasks = []
    for iid in sorted(set(by_a) | set(by_b)):
        x, y = by_a.get(iid), by_b.get(iid)
        tasks.append({
            "instance_id": iid,
            "a": {k: x[k] for k in ("outcome", "end_reason", "tool_calls", "wall_seconds", "file_hit")} if x else None,
            "b": {k: y[k] for k in ("outcome", "end_reason", "tool_calls", "wall_seconds", "file_hit")} if y else None,
        })
    return {"a": {k: ra[k] for k in ("run_id", "description", "summary", "budget", "env")},
            "b": {k: rb[k] for k in ("run_id", "description", "summary", "budget", "env")},
            "config_diff": diffs, "tasks": tasks}
