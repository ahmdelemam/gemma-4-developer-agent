"""The distilled dataset: clean, unify and index the SWE-Gym attempt bundles for RFT filtering.

`python scripts/modal.py unify` reads data/distilled_data/<run_id>/tasks/*.json (written by `pull` /
`follow`; only read here, so it is safe while sessions still run) and writes one folder:

    data/distilled_dataset/
      manifest.json      run_eval-style manifest (run_id "distilled"), so run_store-based tools can read it
      tasks/<id>.a<k>.json   one bundle per kept attempt (copied; unchanged)
      attempts.jsonl     one row per kept attempt: grade, end reason, analysis numbers, behaviour hits,
                         Kaggle-time estimate, hint flags, training-segment counts (what the UI filters on)
      tasks.jsonl        one row per SWE-Gym task: attempts, resolved count, gold check
      report.json        what was kept and why the rest was dropped

Dropped: attempts made with an older workspace prep on repos it broke (re-run on resume, so only
leftovers of a session that ran out of budget), duplicates of the same (task, attempt) across runs
(the newest prep wins), and attempts on tasks whose reference patch fails under the current grader.
The dashboard's "Distilled" tabs read this folder through load() and task().
"""
from __future__ import annotations

import json
import os
import re
import shutil
import threading
from collections import Counter
from pathlib import Path

from distill import swegym

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "distilled_data"
DATASET_DIR = ROOT / "data" / "distilled_dataset"
# Calibration and gold-only runs are not training data.
DEFAULT_RUN = re.compile(r"^sg_a\d+$")
# Same rule as modal_app._load_ledger (kept here so unify does not import modal).
PREP1_VALID_REPOS = {"getmoto/moto", "python/mypy", "conan-io/conan"}
PREP_VERSION = 2

_lock = threading.Lock()
_cache: dict[str, tuple[float, object]] = {}


def _read(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


# Behaviour detectors (src/eval/behavior.py) that disqualify an otherwise solved attempt: training on
# it would teach the behaviour. B1/B3/B19 = broken tool-call format; B11/B24/B25 = runaway or looping
# generation; B17 = leaves the task (pip install, curl, site-packages).
# B11 is not used: it also fires on any model call over 60 s, which on a shared distillation GPU measures
# the server, not the model (it hit 380 of 418 solved attempts); length cut-offs are checked directly.
REJECT_ISSUES = {"B1": "malformed tool call", "B3": "tool call written as text", "B19": "chat-template tokens in text",
                 "B24": "thought loop", "B25": "repeated line in thought", "B17": "leaves the task"}
THINK_BUDGET = 2048  # agent/configs/sampling.yaml thinking_budget
TEST_PATH = re.compile(r"(^|/)(tests?|testing)/|(^|/)test_[^/]*\.py$|_test\.py$|(^|/)conftest\.py$"
                       r"|(^|/)(pytest\.ini|tox\.ini|setup\.cfg|pyproject\.toml|noxfile\.py)$")


def rft_rejections(r: dict, max_minutes: float = 6.0) -> list[str]:
    """Why an attempt is not RFT data ([] = candidate). Each reason is a filter the dashboard shows."""
    why = []
    if not r.get("resolved"):
        return ["unsolved"]
    if r.get("mentions_hint"):
        why.append("mentions the hints")
    if r.get("hint_leak"):
        why.append("hint text leaked")
    if (r.get("kaggle_minutes") or 0) > max_minutes:
        why.append(f"over {max_minutes:g} Kaggle minutes")
    if (r.get("think_max") or 0) >= 0.95 * THINK_BUDGET:
        why.append("thinking hit the budget")
    if r.get("touches_tests"):
        why.append("edits tests or test config")
    if r.get("length_stops"):
        why.append("output cut at the length limit")
    for issue in r.get("issues") or []:
        if issue in REJECT_ISSUES:
            why.append(f"{issue} {REJECT_ISSUES[issue]}")
    gold, agent = r.get("gold_lines") or 0, r.get("agent_lines") or 0
    if agent > max(40, 6 * gold):
        why.append("oversized patch")
    return why


def is_rft(r: dict, max_minutes: float = 6.0) -> bool:
    """RFT candidate: solved cleanly (see rft_rejections)."""
    return not rft_rejections(r, max_minutes)


def rft_tier(r: dict) -> str:
    """A = the model called submit_patch; B = solved, but our wall clock (slow on a shared GPU) ended the
    run before it submitted: the work is right and fits Kaggle time, the conversation just has no ending."""
    return "A" if r.get("end_reason") == "submitted" else "B"


_TOKENIZER: list = []


def _tokenizer():
    """Gemma's own tokenizer, so thinking is counted in real tokens. Only tokenizer.json is needed:
    kagglehub.model_download(<handle>, path="tokenizer.json") fetches that one file (~31 MB) for free.
    GEMMA_TOKENIZER overrides the path. None when it is not available (counts fall back to characters)."""
    if not _TOKENIZER:
        tok = None
        try:
            from tokenizers import Tokenizer

            path = os.environ.get("GEMMA_TOKENIZER") or next(
                iter(sorted((Path.home() / ".cache" / "kagglehub" / "models" / "google" / "gemma-4").glob(
                    "other/gemma-4-31b-it-qat-w4a16-ct/*/tokenizer.json"))), "")
            tok = Tokenizer.from_file(str(path)) if path else None
        except Exception:
            tok = None
        _TOKENIZER.append(tok)
    return _TOKENIZER[0]


def thinking_tokens(calls: list[dict]) -> list[int] | None:
    """Thinking tokens of each model call (reasoning_content through the Gemma tokenizer). vLLM's
    usage has no separate reasoning count: completion_tokens also holds the text and tool-call arguments."""
    tok = _tokenizer()
    if tok is None:
        return None
    texts = [((((c.get("response") or {}).get("choices") or [{}])[0] or {}).get("message") or {}).get("reasoning_content") or ""
             for c in calls]
    return [len(e.ids) if t else 0 for t, e in zip(texts, tok.encode_batch(texts, add_special_tokens=False))]


def _think_stats(per_call: list[int] | None) -> dict:
    """Totals over the attempt and per-call max / mean / min over the calls that thought at all."""
    if per_call is None:
        return {"think_tokens": None, "think_max": None, "think_mean": None, "think_min": None}
    used = [n for n in per_call if n]
    return {"think_tokens": sum(per_call), "think_max": max(used, default=0),
            "think_mean": round(sum(used) / len(used), 1) if used else 0, "think_min": min(used, default=0)}


def _patch_files(a: dict) -> list[str]:
    return list(a.get("agent_files") or [])


def _row(bundle: dict, run_id: str, gold: dict | None) -> dict:
    from eval import behavior, run_store

    a = run_store.analyze_task(bundle)
    d = bundle.get("distill") or {}
    task = bundle.get("task") or {}
    calls = bundle.get("llm_calls") or []
    recs = swegym.sft_records(bundle)
    hits = behavior.detect(bundle)
    gold_files, gold_lines = swegym.patch_size(task.get("gold_patch") or "")
    agent_files, agent_lines = swegym.patch_size((bundle.get("result") or {}).get("agent_patch") or "")
    grading = (bundle.get("result") or {}).get("grading") or {}
    per_call = thinking_tokens(calls)
    keep = ("instance_id", "repo", "resolved", "tool_calls", "n_llm_calls", "outcome", "end_reason", "submitted",
            "file_hit", "first_edit_call", "tool_errors", "repeated_calls", "nudges", "compactions", "length_stops",
            "max_prompt_tokens", "max_output_tokens", "agent_seconds", "wall_seconds")
    row = {k: a.get(k) for k in keep}
    row.update(
        id=a.get("instance_id"), instance_id=d.get("instance_id"), attempt=d.get("attempt"), run_id=run_id,
        prep=int(d.get("prep") or 1), hints_used=bool(d.get("hints_used")),
        # Recomputed: the flag saved in the bundle came from a cruder detector (it caught "type hints").
        mentions_hint=bool(d.get("hints_used")) and swegym.mentions_hint(calls),
        touches_tests=bool(set(_patch_files(a)) and any(TEST_PATH.search(f) for f in _patch_files(a))),
        hint_leak=any(r["hint_leak"] for r in recs), kaggle_minutes=round(swegym.kaggle_seconds(calls) / 60, 2),
        segments=len(recs), agent_segments=sum(r["kind"] == "agent" for r in recs),
        thinking_chars=swegym.brevity(calls, a.get("tool_calls"))[1],
        **_think_stats(per_call),
        output_tokens=sum(((c.get("response") or {}).get("usage") or {}).get("completion_tokens") or 0 for c in calls),
        gold_files=gold_files, gold_lines=gold_lines, agent_files=agent_files, agent_lines=agent_lines,
        f2p=f"{grading.get('f2p_passed')}/{grading.get('f2p_total')}" if grading.get("f2p_total") else "",
        p2p_broken=len((gold or {}).get("p2p_broken") or []),
        issues=sorted({o["issue"] for o in hits}), issue_calls={o["issue"]: len(o["calls"]) for o in hits},
    )
    if row["resolved"]:  # unify keeps the entries of the reasons that actually reject the attempt
        row["rft_evidence"] = _evidence(bundle, hits, recs, per_call)
    return row


# ---------------------------------------------------------------- where each RFT rejection happens
EVIDENCE_MAX = 3  # snippets kept per reason (the count says how many places there were)


def _snip(text: str, start: int, end: int, pad: int = 220) -> dict:
    """A window of text around [start, end), with the match's offsets inside the window."""
    a, b = max(0, start - pad), min(len(text), end + pad)
    pre = "…" if a else ""
    return {"text": pre + text[a:b] + ("…" if b < len(text) else ""), "mark": [len(pre) + start - a, len(pre) + end - a]}


def _tail(text: str, n: int = 450) -> dict:
    return {"text": ("…" if len(text) > n else "") + text[-n:], "mark": None}


def _msg(call: dict) -> dict:
    return (((call.get("response") or {}).get("choices") or [{}])[0] or {}).get("message") or {}


def _finish(call: dict) -> str:
    return str((((call.get("response") or {}).get("choices") or [{}])[0] or {}).get("finish_reason") or "")


def _cmd_text(call: dict) -> str:
    return "\n".join(f"{(tc.get('function') or {}).get('name')}({(tc.get('function') or {}).get('arguments')})"
                     for tc in _msg(call).get("tool_calls") or [])


def _texts(m: dict) -> list[tuple[str, str]]:
    return [("thinking", str(m.get("reasoning_content") or "")), ("reply", str(m.get("content") or ""))]


def _content_text(m: dict) -> str:
    c = m.get("content")
    parts = [c] if isinstance(c, str) else [p.get("text", "") for p in c or [] if isinstance(p, dict)]
    return "\n".join(parts + [str(m.get("reasoning_content") or "")]
                     + [str((tc.get("function") or {}).get("arguments")) for tc in m.get("tool_calls") or []])


def _patch_by_file(patch: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for chunk in re.split(r"(?m)^(?=diff --git )", patch):
        m = re.match(r"diff --git a/(\S+)", chunk)
        if m:
            out[m.group(1)] = chunk
    return out


def _evidence(bundle: dict, hits: list[dict], recs: list[dict], per_call: list[int] | None) -> dict[str, dict]:
    """For every RFT rejection rule that fires on this solved attempt: where exactly it happens.
    {reason label (as rft_rejections writes it): {"n": places, "note": summary, "items": [{call, where,
    text, mark, note}]}}. `call` is the model call index (0-based, like the Model I/O view)."""
    from eval import behavior

    calls = bundle.get("llm_calls") or []
    ev: dict[str, dict] = {}

    def add(reason: str, items: list[dict], note: str = "") -> None:
        if items or note:
            ev[reason] = {"n": len(items), "note": note, "items": items[:EVIDENCE_MAX]}

    # the model refers to the hints (same masking as swegym.mentions_hint, keeping offsets)
    if (bundle.get("distill") or {}).get("hints_used"):
        items = []
        for i, c in enumerate(calls):
            for where, text in _texts(_msg(c)):
                masked = swegym._PY_HINT.sub(lambda m: " " * len(m.group()), text)
                for m in swegym._TASK_HINT.finditer(masked):
                    items.append({"call": i, "where": where, **_snip(text, m.start(), m.end())})
        add("mentions the hints", items)

    # hint text survives in a training conversation
    hints = ((bundle.get("task") or {}).get("hints_text") or "").strip()
    if len(hints) >= 40:
        items = []
        for r in recs:
            if not r["hint_leak"]:
                continue
            for k, m in enumerate(r["messages"]):
                text = _content_text(m)
                at = text.find(hints[:40])
                if at >= 0:
                    items.append({"call": None, "where": f"conversation {r['segment'] + 1} ({r['kind']}), message {k} ({m.get('role')})",
                                  **_snip(text, at, at + 40)})
        add("hint text leaked", items)

    # Kaggle time: which calls cost the most, and how much is tools vs model
    model_s, prev_prompt, per = 0.0, 0, []
    for i, c in enumerate(calls):
        u = (c.get("response") or {}).get("usage") or {}
        p, o = int(u.get("prompt_tokens") or 0), int(u.get("completion_tokens") or 0)
        s = swegym.KAGGLE_SLOWDOWN * (swegym.A100_BASE_S + o / swegym.A100_DECODE_TPS + max(p - prev_prompt, 0) / swegym.A100_PREFILL_TPS)
        prev_prompt, model_s = p, model_s + s
        per.append((s, i, o))
    total = swegym.kaggle_seconds(calls)
    if total > 6 * 60:
        slow = sorted(per, reverse=True)[:EVIDENCE_MAX]
        add("over 6 Kaggle minutes",
            [{"call": i, "where": "model call", "text": f"≈{s:.0f} s: {o:,} output tokens", "mark": None} for s, i, o in slow],
            f"{total / 60:.1f} Kaggle min = model {model_s / 60:.1f} min over {len(calls)} calls + tools/harness "
            f"{max(total - model_s, 0) / 60:.1f} min")

    # a thought reached the thinking budget (cut there)
    if per_call:
        items = [{"call": i, "where": "thinking", "note": f"{n:,} thinking tokens (budget {THINK_BUDGET:,}): cut at the end",
                  **_tail(str(_msg(calls[i]).get("reasoning_content") or ""))}
                 for i, n in enumerate(per_call) if n >= 0.95 * THINK_BUDGET]
        add("thinking hit the budget", items)

    # a reply cut at the output limit
    items = []
    for i, c in enumerate(calls):
        if _finish(c).lower() in ("length", "max_tokens"):
            m = _msg(c)
            where, text = ("reply", str(m.get("content"))) if m.get("content") else ("thinking", str(m.get("reasoning_content") or ""))
            items.append({"call": i, "where": where, "note": "finish_reason=length: cut at the end", **_tail(text)})
    add("output cut at the length limit", items)

    # the patch edits tests or test config
    patch = (bundle.get("result") or {}).get("agent_patch") or ""
    files = _patch_by_file(patch)
    items = [{"call": None, "where": f"patch: {f}", "text": d[:1500] + ("…" if len(d) > 1500 else ""), "mark": None}
             for f, d in files.items() if TEST_PATH.search(f)]
    add("edits tests or test config", items)

    # oversized patch: lines per file next to the reference
    gold_files, gold_lines = swegym.patch_size((bundle.get("task") or {}).get("gold_patch") or "")
    _, agent_lines = swegym.patch_size(patch)
    if agent_lines > max(40, 6 * gold_lines):
        items = sorted(({"call": None, "where": f"patch: {f}", "text": f"{swegym.patch_size(d)[1]} changed lines", "mark": None,
                         "_n": swegym.patch_size(d)[1]} for f, d in files.items()), key=lambda x: -x["_n"])
        for x in items:
            x.pop("_n")
        add("oversized patch", items, f"{agent_lines} changed lines in {len(files)} file(s); the reference fix: "
                                      f"{gold_lines} lines in {gold_files} file(s)")

    # behaviour detectors: the calls they fired on, with the text that triggered them
    for o in hits:
        if o["issue"] not in REJECT_ISSUES:
            continue
        items = []
        for i in o["calls"]:
            if not (0 <= i < len(calls)):
                continue
            m, item = _msg(calls[i]), None
            if o["issue"] in ("B1", "B17"):
                text = _cmd_text(calls[i])
                hit = behavior.ESCAPE_RE.search(text) if o["issue"] == "B17" else None
                item = {"where": "tool call", **(_snip(text, hit.start(), hit.end(), 300) if hit else {"text": text[:900], "mark": None})}
            elif o["issue"] in ("B3", "B19"):
                rx = behavior.TEXT_CALL_RE if o["issue"] == "B3" else behavior.CHANNEL_RE
                for where, text in _texts(m)[::-1]:
                    hit = rx.search(text)
                    if hit:
                        item = {"where": where, **_snip(text, hit.start(), hit.end())}
                        break
            elif o["issue"] == "B24":
                prev = str(_msg(calls[i - 1]).get("reasoning_content") or "")[:400] if i else ""
                item = {"where": "thinking", "text": str(m.get("reasoning_content") or "")[:400], "mark": None,
                        "note": "nearly the same as the previous thought: " + prev[:160].replace("\n", " ") + "…"}
            elif o["issue"] == "B25":
                text, best, best_at = str(m.get("reasoning_content") or ""), (0, ""), 0
                lines, pos, run, start = text.split("\n"), 0, 0, 0
                for k, line in enumerate(lines):
                    if k and line.strip() and line == lines[k - 1]:
                        run += 1
                    else:
                        run, start = 1, pos
                    if run > best[0]:
                        best, best_at = (run, line), start
                    pos += len(line) + 1
                item = {"where": "thinking", "note": f"one line repeated ×{best[0]}",
                        **_snip(text, best_at, best_at + len(best[1]) * min(best[0], 3) + 2, 120)}
            items.append({"call": i, **(item or {"where": "", "text": "", "mark": None})})
        add(f"{o['issue']} {REJECT_ISSUES[o['issue']]}", items, o.get("note") or "")
    return ev


def _ts(s: object) -> float | None:
    import datetime as dt

    try:
        d = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00").replace(" ", "T"))
    except ValueError:
        return None
    return (d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)).timestamp()


def _hangs(run_dir: Path) -> list[tuple[float, float]]:
    """vLLM hang windows of a run (vllm_hangs.jsonl, written by the watchdog or launch --hang-since)."""
    p = run_dir / "vllm_hangs.jsonl"
    out = []
    for line in (p.read_text(encoding="utf-8").splitlines() if p.is_file() else []):
        try:
            h = json.loads(line)
        except json.JSONDecodeError:
            continue
        a, b = _ts(h.get("start")), _ts(h.get("end"))
        if a and b:
            out.append((a, b))
    return out


def _during_hang(bundle: dict, hangs: list[tuple[float, float]]) -> bool:
    """The attempt ran from its first model call for wall_seconds (container clocks are UTC)."""
    calls = bundle.get("llm_calls") or []
    start = _ts(calls[0].get("t_start")) if calls else None
    if not hangs or start is None:
        return False
    end = start + float((bundle.get("summary") or {}).get("wall_seconds") or 0)
    return any(start < b and a < end for a, b in hangs)


def unify(runs: list[str] | None = None, *, raw: Path = RAW_DIR, out: Path = DATASET_DIR, log=print) -> dict:
    """Rebuild out/ from the pulled runs. Bundles are copied only when new or changed; rows are recomputed."""
    gold_dir = raw / "gold"
    run_dirs = [raw / r for r in runs] if runs else sorted(
        p for p in raw.iterdir() if p.is_dir() and (p / "tasks").is_dir() and DEFAULT_RUN.match(p.name))
    best: dict[str, tuple[tuple, Path, str, dict]] = {}
    dropped: Counter = Counter()
    for rd in run_dirs:
        hangs = _hangs(rd)
        for bf in sorted((rd / "tasks").glob("*.json")):
            b = _read(bf)
            if not b or not (b.get("distill") and b.get("llm_calls")):
                dropped["unreadable or no model calls"] += 1
                continue
            if _during_hang(b, hangs):
                dropped["ran while vLLM was hung (re-run on resume)"] += 1
                continue
            d, s = b["distill"], b.get("summary") or {}
            prep = int(d.get("prep") or 1)
            if prep < PREP_VERSION and s.get("repo") not in PREP1_VALID_REPOS:
                dropped["older workspace prep (broken env for this repo)"] += 1
                continue
            rank = (prep, bf.stat().st_mtime)
            key = bf.stem
            if key in best and best[key][0] >= rank:
                dropped["duplicate attempt (older copy)"] += 1
                continue
            if key in best:
                dropped["duplicate attempt (older copy)"] += 1
            best[key] = (rank, bf, rd.name, b)

    (out / "tasks").mkdir(parents=True, exist_ok=True)
    rows, golds = [], {}
    for key, (_, bf, run_id, b) in sorted(best.items()):
        iid = b["distill"]["instance_id"]
        if iid not in golds:
            golds[iid] = _read(gold_dir / f"{iid}.json")
        g = golds[iid]
        if g is not None and not g.get("resolved"):
            dropped["reference patch fails (gold check)"] += 1
            continue
        dst = out / "tasks" / bf.name
        if not dst.is_file() or dst.stat().st_size != bf.stat().st_size or dst.stat().st_mtime < bf.stat().st_mtime:
            shutil.copy2(bf, dst)
        rows.append(_row(b, run_id, g))
    keep = {r["id"] for r in rows}
    for stale in (out / "tasks").glob("*.json"):
        if stale.stem not in keep:
            stale.unlink()

    # rft_rank: 1 = the best RFT candidate of its task: tier A first, then fewest tool calls, then least thinking;
    # export --max-per-task N keeps ranks 1..N. Different attempts of a task are separate examples.
    by_task: dict[str, list[dict]] = {}
    for r in rows:
        r["rft_rank"] = None
        r["rft_reject"] = rft_rejections(r)
        ev = r.pop("rft_evidence", None) or {}
        r["rft_evidence"] = {w: ev[w] for w in r["rft_reject"] if w in ev}
        r["rft_tier"] = rft_tier(r) if not r["rft_reject"] else None
        if not r["rft_reject"]:
            by_task.setdefault(r["instance_id"], []).append(r)
    for group in by_task.values():
        key = lambda r: (r["rft_tier"], r["tool_calls"] or 0, r["think_tokens"] if r["think_tokens"] is not None else r["thinking_chars"])
        for i, r in enumerate(sorted(group, key=key), 1):
            r["rft_rank"] = i

    tasks: dict[str, dict] = {}
    for r in rows:
        t = tasks.setdefault(r["instance_id"], {"instance_id": r["instance_id"], "repo": r["repo"], "attempts": 0,
                                                "resolved": 0, "resolved_attempts": [], "gold_lines": r["gold_lines"],
                                                "runs": []})
        t["attempts"] += 1
        if r["resolved"]:
            t["resolved"] += 1
            t["resolved_attempts"].append(r["attempt"])
        t["rft_candidates"] = t.get("rft_candidates", 0) + (1 if r["rft_rank"] else 0)
        if r["run_id"] not in t["runs"]:
            t["runs"].append(r["run_id"])
    for iid, t in tasks.items():
        g = golds.get(iid) or {}
        t["gold_checked"] = bool(g)
        t["p2p_broken"] = len(g.get("p2p_broken") or [])

    def dump(name: str, items: list[dict]) -> None:
        tmp = out / (name + ".part")
        tmp.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in items), encoding="utf-8")
        os.replace(tmp, out / name)

    dump("attempts.jsonl", rows)
    dump("tasks.jsonl", sorted(tasks.values(), key=lambda t: t["instance_id"]))
    report = {
        "runs": [rd.name for rd in run_dirs], "attempts_kept": len(rows), "tasks": len(tasks),
        "resolved_attempts": sum(r["resolved"] for r in rows),
        "tasks_solved_once": sum(1 for t in tasks.values() if t["resolved"]), "dropped": dict(dropped),
    }
    manifest = {"run_id": "distilled", "description": "unified SWE-Gym distillation attempts (scripts/modal.py unify)",
                "label": "swegym-distill", "mode": "distill", "status": "done", "task_ids": [r["id"] for r in rows],
                "results": [{k: r.get(k) for k in ("instance_id", "attempt", "repo", "resolved", "tool_calls")} for r in rows]}
    for name, obj in (("report.json", report), ("manifest.json", manifest)):
        tmp = out / (name + ".part")
        tmp.write_text(json.dumps(obj, indent=1), encoding="utf-8")
        os.replace(tmp, out / name)
    log(f"{len(rows)} attempts on {len(tasks)} tasks -> {out}  (dropped: {dict(dropped) or 'none'})")
    return report


# ---------------------------------------------------------------------------------------------- dashboard
def load(out: Path = DATASET_DIR) -> dict:
    """attempts + tasks + report for the UI, cached until attempts.jsonl changes."""
    path = out / "attempts.jsonl"
    if not path.is_file():
        return {"error": f"no dataset at {out}: run `python scripts/modal.py unify` first", "attempts": [], "tasks": []}
    stamp = path.stat().st_mtime
    with _lock:
        hit = _cache.get("load")
        if hit and hit[0] == stamp:
            return hit[1]  # type: ignore[return-value]

    def lines(name: str) -> list[dict]:
        p = out / name
        return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.is_file() else []

    from eval import behavior

    data = {"attempts": lines("attempts.jsonl"), "tasks": lines("tasks.jsonl"), "report": _read(out / "report.json") or {},
            "catalog": behavior.load_catalog(), "dir": str(out)}
    with _lock:
        _cache["load"] = (stamp, data)
    return data


def task(attempt_id: str, out: Path = DATASET_DIR) -> dict | None:
    """One attempt in the shape the dashboard's task detail panel renders (run_store.get_task),
    plus its training records' flags (without the messages)."""
    from eval import run_store

    if not re.fullmatch(r"[A-Za-z0-9_.-]+", attempt_id or ""):
        return None
    b = _read(out / "tasks" / f"{attempt_id}.json")
    if b is None:
        return None
    t = dict(b)
    t["analysis"] = run_store.analyze_task(b)
    t["messages"] = run_store.rebuild_messages(b.get("llm_calls") or [])
    t["trajectory"] = run_store.trajectory(b.get("llm_calls") or [])
    # The training conversations exactly as `export` writes them (hints removed, 6-minute allowance).
    t["sft"] = [{k: v for k, v in r.items() if k != "tools"} for r in swegym.sft_records(b)]
    row = next((r for r in load(out).get("attempts", []) if r.get("id") == attempt_id), None)
    t["rft"] = {"row": row, "candidate": bool(row and is_rft(row))}
    return t
