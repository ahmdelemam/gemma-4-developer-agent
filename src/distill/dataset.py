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

import hashlib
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


# Behaviour detectors (src/eval/behavior.py) that disqualify an otherwise solved attempt: the behaviour
# spreads over the run (B24/B25 looping thoughts) or changes what the run did (B17 pip install, curl,
# site-packages edits), so training on any of it would teach the behaviour.
# B11 is not used: it also fires on any model call over 60 s, which on a shared distillation GPU measures
# the server, not the model (it hit 380 of 418 solved attempts); length cut-offs are checked directly.
REJECT_ISSUES = {"B24": "thought loop", "B25": "repeated line in thought", "B17": "leaves the task"}
# Defects of a single turn: the attempt stays, the turn stays as context but gets weight 0 (not trained on).
MASK_ISSUES = {"B1": "malformed tool call", "B3": "tool call written as text", "B19": "chat-template tokens in text"}
ISSUE_LABELS = {**REJECT_ISSUES, **MASK_ISSUES}
THINK_BUDGET = 2048  # agent/configs/sampling.yaml thinking_budget
# Masks caused by the environment, not the model: they do not count toward MAX_MASKED.
# The distillation sandbox ran commands from / until 2026-10-04 (Kaggle runs them in /workspace), so a
# script that opened a repo-relative path failed and the model spent a call on `pwd` to find out why.
CWD_ERROR = "relative path failed (sandbox ran from /)"
ENV_MASKS = {CWD_ERROR}
# Tool calls after a successful submit_patch waste Kaggle time (some runs re-submit 30+ times): masked, and
# counted as defects so that a submit loop drops the attempt.
AFTER_SUBMIT = "call after submit_patch"
MAX_MASKED = 0.2  # an attempt with more defective turns than this share of its model calls is dropped
VAL_SHARE = 10    # 1 task in 10 goes to the validation split (by a hash of the task id: stable across rebuilds)
TEST_PATH = re.compile(r"(^|/)(tests?|testing)/|(^|/)test_[^/]*\.py$|_test\.py$|(^|/)conftest\.py$"
                       r"|(^|/)(pytest\.ini|tox\.ini|setup\.cfg|pyproject\.toml|noxfile\.py)$")
# Every reason a turn can get weight 0 (swegym.REPLAYED is added by sft_records, the rest by turn_masks).
MASK_REASONS = {
    swegym.REPLAYED: "a turn ADK kept from before a compaction: the previous conversation already trains it",
    CWD_ERROR: "the collection sandbox ran commands in / (Kaggle: /workspace): the failed command and the pwd after it",
    AFTER_SUBMIT: "a tool call after submit_patch was accepted (wasted Kaggle time)",
    "B1 malformed tool call": "a tool call with broken arguments",
    "B3 tool call written as text": "a tool call written into the reply instead of called",
    "B19 chat-template tokens in text": "chat-template control tokens leaked into the reply",
    "thinking hit the budget": "a thought cut at the 2,048-token thinking budget",
    "output cut at the length limit": "a reply cut at the output limit",
}

# The training-set build: which runs pass, which turns are masked, how many runs per task. The dashboard's
# Build dataset tab edits these, `export --hf` uses them, and every build saves them as config.json.
BUILD_DEFAULTS: dict = {
    "max_kaggle_minutes": 6.0,
    "tiers": ["A", "B"],
    "repos": [],                     # [] = every repo
    "hints": "any",                  # "any" | "unhinted" (only runs that never saw SWE-Gym hints)
    "reject_hint_mentions": True,
    "reject_hint_leak": True,
    "reject_test_edits": True,
    "patch_min_lines": 40,           # oversized patch: more changed lines than max(min, ratio x reference)
    "patch_ratio": 6,
    "reject_issues": sorted(REJECT_ISSUES),
    "max_masked_share": MAX_MASKED,  # more defective (non-environment) masked turns than this share: drop the run
    "mask": list(MASK_REASONS),
    "max_per_task": 3,
    "summaries_per_task": 1,         # compaction-summary conversations per task (-1 = all, 0 = none)
    "val_share": VAL_SHARE,
}


def build_config(cfg: dict | None = None) -> dict:
    """BUILD_DEFAULTS overridden by cfg (unknown keys are ignored)."""
    out = json.loads(json.dumps(BUILD_DEFAULTS))
    out.update({k: v for k, v in (cfg or {}).items() if k in BUILD_DEFAULTS})
    return out


def rft_rejections(r: dict, cfg: dict | None = None) -> list[str]:
    """Why an attempt is not RFT data ([] = candidate) under a build config (default: BUILD_DEFAULTS).
    Turn-level defects (turn_masks) do not reject the attempt unless there are too many of them."""
    c = build_config(cfg)
    why = []
    if not r.get("resolved"):
        return ["unsolved"]
    if c["repos"] and (r.get("repo") or "").split("/")[-1] not in c["repos"]:
        why.append("repo not selected")
    if rft_tier(r) not in c["tiers"]:
        why.append(f"tier {rft_tier(r)} not selected")
    if c["hints"] == "unhinted" and r.get("hints_used"):
        why.append("saw the hints")
    if c["reject_hint_mentions"] and r.get("mentions_hint"):
        why.append("mentions the hints")
    if c["reject_hint_leak"] and r.get("hint_leak"):
        why.append("hint text leaked")
    if (r.get("kaggle_minutes") or 0) > c["max_kaggle_minutes"]:
        why.append(f"over {c['max_kaggle_minutes']:g} Kaggle minutes")
    if c["reject_test_edits"] and r.get("touches_tests"):
        why.append("edits tests or test config")
    for issue in r.get("issues") or []:
        if issue in c["reject_issues"]:
            why.append(f"{issue} {ISSUE_LABELS.get(issue) or 'behaviour'}")
    gold, agent = r.get("gold_lines") or 0, r.get("agent_lines") or 0
    if agent > max(c["patch_min_lines"], c["patch_ratio"] * gold):
        why.append("oversized patch")
    if "masked_calls" in r:  # defective turns that this config masks (the environment's do not count)
        bad = sum(1 for w in r["masked_calls"].values() if w in c["mask"] and w not in ENV_MASKS)
    else:
        bad = r.get("masked_turns") or 0
    if bad > max(2, c["max_masked_share"] * (r.get("n_llm_calls") or 0)):
        why.append("too many masked turns")
    return why


def split_of(instance_id: str, val_share: int = VAL_SHARE) -> str:
    """train / validation by task, never by attempt: attempts of one task are near-duplicates."""
    if val_share <= 0:
        return "train"
    return "validation" if int(hashlib.sha1(instance_id.encode()).hexdigest()[:8], 16) % val_share == 0 else "train"


_REL_MISSING = re.compile(r"No such file or directory: '([^'/][^']*)'")


def _tool_results(calls: list[dict]) -> dict[str, str]:
    """tool_call_id -> the tool message's content (a result arrives in a later call's appended messages)."""
    out: dict[str, str] = {}
    for c in calls:
        for m in c.get("append") or []:
            if m.get("role") == "tool" and m.get("tool_call_id"):
                out.setdefault(m["tool_call_id"], str(m.get("content") or ""))
    return out


def _args(tc: dict) -> dict:
    try:
        a = json.loads((tc.get("function") or {}).get("arguments") or "{}")
    except (json.JSONDecodeError, TypeError):
        return {}
    return a if isinstance(a, dict) else {}


def turn_masks(bundle: dict, hits: list[dict], per_call: list[int] | None) -> dict[int, str]:
    """Model calls whose turn must not be trained on: {call index: reason}. The turn stays in the
    conversation (later turns depend on it) with weight 0 (swegym.sft_records)."""
    calls = bundle.get("llm_calls") or []
    out: dict[int, str] = {}
    for o in hits:
        if o["issue"] in MASK_ISSUES:
            for i in o["calls"]:
                out.setdefault(i, f"{o['issue']} {MASK_ISSUES[o['issue']]}")
    for i, n in enumerate(per_call or []):
        if n >= 0.95 * THINK_BUDGET:
            out.setdefault(i, "thinking hit the budget")
    for i, c in enumerate(calls):
        if _finish(c).lower() in ("length", "max_tokens"):
            out.setdefault(i, "output cut at the length limit")
    res = _tool_results(calls)
    result = bundle.get("result") or {}
    tops = {f.split("/")[0] for f in list(_patch_by_file(result.get("agent_patch") or ""))
            + list(_patch_by_file((bundle.get("task") or {}).get("gold_patch") or ""))}
    cwd_seen = submitted = False
    for i, c in enumerate(calls):
        tcs = _msg(c).get("tool_calls") or []
        if submitted and tcs:
            out.setdefault(i, AFTER_SUBMIT)
            continue
        for tc in tcs:
            name, r = (tc.get("function") or {}).get("name"), res.get(tc.get("id") or "", "")
            if name == "run_command":
                miss = _REL_MISSING.search(r)
                cmd = str(_args(tc).get("command") or "").strip()
                if miss and miss.group(1).split("/")[0] in tops:
                    out.setdefault(i, CWD_ERROR)
                    cwd_seen = True
                elif cwd_seen and cmd.split()[:1] == ["pwd"] and len(cmd) < 40:
                    out.setdefault(i, CWD_ERROR)
            elif name == "submit_patch" and '"status": "ok"' in r:
                submitted = True
    return out


def is_rft(r: dict, cfg: dict | None = None) -> bool:
    """RFT candidate: solved cleanly (see rft_rejections)."""
    return not rft_rejections(r, cfg)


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
    hits = behavior.detect(bundle)
    per_call = thinking_tokens(calls)
    masks = turn_masks(bundle, hits, per_call)
    recs = swegym.sft_records(bundle, masks=masks)
    gold_files, gold_lines = swegym.patch_size(task.get("gold_patch") or "")
    agent_files, agent_lines = swegym.patch_size((bundle.get("result") or {}).get("agent_patch") or "")
    grading = (bundle.get("result") or {}).get("grading") or {}
    weights = [m["weight"] for r in recs for m in r["messages"] if m.get("role") == "assistant"]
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
        # Turn-level masks: {call: reason}; masked_turns counts the model's own defects (not the environment's).
        masked_calls={str(i): w for i, w in sorted(masks.items())}, mask_counts=dict(Counter(masks.values())),
        masked_turns=sum(1 for w in masks.values() if w not in ENV_MASKS),
        train_turns=sum(weights), replayed_turns=sum(1 for r in recs for x in r["masked"] if x["reason"] == swegym.REPLAYED),
        # Our 12-minute wall clock ended the run while it still had Kaggle time and tool calls left:
        # an unresolved cut-off run is unfinished, not a failure.
        cut_off=a.get("end_reason") == "time limit" and (a.get("tool_calls") or 0) < 35
                and swegym.kaggle_seconds(calls) <= 6 * 60,
        split=split_of(d.get("instance_id") or ""),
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
        if o["issue"] not in ISSUE_LABELS:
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
        add(f"{o['issue']} {ISSUE_LABELS[o['issue']]}", items, o.get("note") or "")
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
        # the evidence of what rejects the attempt and of what is masked inside it (audited in the dashboard)
        r["rft_evidence"] = {w: ev[w] for w in r["rft_reject"] + list(r.get("mask_counts") or {}) if w in ev}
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


# ------------------------------------------------------------------------------- Hugging Face dataset
DATA_DIR = ROOT / "data"
HF_DIR = DATA_DIR / "gemma-4-swe-gym-rft-trajectories"  # `export --hf` default folder (and the Hugging Face dataset name)
_HF_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
_HF_SUMMARY_DROP = ("messages", "tools")


def _text(content) -> str:
    if isinstance(content, list):
        return "\n".join(p.get("text", "") for p in content if isinstance(p, dict))
    return "" if content is None else str(content)


def hf_message(m: dict, mask_reason: str | None = None) -> dict:
    """One message with the same keys in every row (Arrow needs one schema): OpenAI chat format plus
    `weight` on assistant turns (1 = train, 0 = context only) and why a turn is masked. Tool-call arguments
    stay JSON strings."""
    tcs = [{"id": tc.get("id") or "", "type": tc.get("type") or "function",
            "function": {"name": (tc.get("function") or {}).get("name") or "",
                         "arguments": (tc.get("function") or {}).get("arguments") or "{}"}}
           for tc in m.get("tool_calls") or []]
    return {"role": m.get("role"), "content": _text(m.get("content")),
            "reasoning_content": m.get("reasoning_content") or None, "tool_calls": tcs or None,
            "tool_call_id": m.get("tool_call_id"), "weight": m.get("weight"), "mask_reason": mask_reason}


def hf_record(rec: dict, row: dict, task_rank: int, task_weight: float, split: str) -> dict:
    """A training conversation (swegym.sft_records) as a flat Hugging Face row."""
    reasons = {x["message"]: x["reason"] for x in rec["masked"]}
    msgs = [hf_message(m, reasons.get(k)) for k, m in enumerate(rec["messages"])]
    w = [m["weight"] for m in msgs if m["role"] == "assistant"]
    return {
        "id": rec["id"], "instance_id": rec["instance_id"], "attempt": rec["attempt"], "segment": rec["segment"],
        "kind": rec["kind"], "repo": rec["repo"], "split": split,
        "tier": rft_tier(row), "task_rank": task_rank, "task_weight": round(task_weight, 4),
        "hints_used": rec["hints_used"], "kaggle_minutes": rec["kaggle_minutes"], "tool_calls": row.get("tool_calls"),
        "think_tokens": row.get("think_tokens"), "compactions": row.get("compactions"),
        "train_turns": sum(w), "masked_turns": len(w) - sum(w),
        "mask_reasons": sorted({x["reason"] for x in rec["masked"]}),
        "messages": msgs, "tools": json.dumps(rec["tools"] or [], ensure_ascii=False),
    }


def describe_config(cfg: dict | None = None) -> list[list[str]]:
    """The build config in plain words: [[label, value], ...] (dataset card and dashboard)."""
    c = build_config(cfg)
    n_mask = len([m for m in c["mask"] if m in MASK_REASONS])
    summ = {-1: "all", 0: "none"}.get(c["summaries_per_task"], f"≤ {c['summaries_per_task']}")
    hints = "only runs that never saw hints" if c["hints"] == "unhinted" else "any run"
    drops = [x for x, on in (("mentions them", c["reject_hint_mentions"]), ("leaks their text", c["reject_hint_leak"])) if on]
    return [
        ["Runs", f"solved · tier {' + '.join(c['tiers']) or 'none'} · {', '.join(c['repos']) if c['repos'] else 'every repo'}"],
        ["Kaggle time", f"≤ {c['max_kaggle_minutes']:g} min"],
        ["Hints", hints + (f"; drop if it {' or '.join(drops)}" if drops else "")],
        ["Test edits", "dropped" if c["reject_test_edits"] else "allowed"],
        ["Patch size", f"≤ max({c['patch_min_lines']}, {c['patch_ratio']:g} × reference) lines"],
        ["Behaviours", "drop runs with " + ", ".join(c["reject_issues"]) if c["reject_issues"] else "none dropped"],
        ["Defective turns", f"≤ {c['max_masked_share'] * 100:g}% of model calls"],
        ["Masked turns", f"{n_mask} of {len(MASK_REASONS)} reasons"],
        ["Per task", f"≤ {c['max_per_task']} runs, {summ} summary conversations"],
        ["Validation", f"1 task in {c['val_share']}" if c["val_share"] > 0 else "none"],
    ]


def _rank_key(r: dict) -> tuple:
    return (rft_tier(r), r.get("tool_calls") or 0,
            r["think_tokens"] if r.get("think_tokens") is not None else r.get("thinking_chars") or 0)


def _pick(rows: list[dict], c: dict) -> tuple[dict[str, list[dict]], dict]:
    """The runs that pass config c, best first per task and at most max_per_task each, plus why the other
    solved runs were dropped (a run can have several reasons; `sole` counts runs with exactly one)."""
    by_task: dict[str, list[dict]] = {}
    why, sole, solved = Counter(), Counter(), 0
    for r in rows:
        if not r.get("resolved"):
            continue
        solved += 1
        rej = rft_rejections(r, c)
        if rej:
            why.update(rej)
            if len(rej) == 1:
                sole[rej[0]] += 1
            continue
        by_task.setdefault(r["instance_id"], []).append(r)
    over = 0
    for g in by_task.values():
        g.sort(key=_rank_key)
        if 0 < c["max_per_task"] < len(g):
            over += len(g) - c["max_per_task"]
            del g[c["max_per_task"]:]
    return by_task, {"solved": solved, "rejected": dict(why.most_common()), "sole": dict(sole), "over_cap": over}


def build_preview(cfg: dict | None = None) -> dict:
    """What a build with cfg would keep, from attempts.jsonl alone (fast: no bundle is read, so the
    conversation and turn counts are estimates)."""
    c = build_config(cfg)
    by_task, drop = _pick(load().get("attempts", []), c)
    runs = [r for g in by_task.values() for r in g]
    masked: Counter = Counter()
    total = 0
    for r in runs:
        mc = list((r.get("masked_calls") or {}).values())
        masked.update(w for w in mc if w in c["mask"])
        if swegym.REPLAYED in c["mask"]:
            masked[swegym.REPLAYED] += r.get("replayed_turns") or 0
        total += (r.get("train_turns") or 0) + (r.get("replayed_turns") or 0) + len(mc)
    summaries = 0
    for g in by_task.values():
        n = sum(max((r.get("segments") or 0) - (r.get("agent_segments") or 0), 0) for r in g)
        summaries += n if c["summaries_per_task"] < 0 else min(n, c["summaries_per_task"])
    split = Counter(split_of(t, c["val_share"]) for t in by_task)
    return {
        "config": c, "describe": describe_config(c), **drop,
        "runs": len(runs), "tasks": len(by_task), "tiers": dict(Counter(rft_tier(r) for r in runs)),
        "repos": dict(Counter((r.get("repo") or "").split("/")[-1] for r in runs).most_common()),
        "split_tasks": dict(split), "conversations": sum(r.get("agent_segments") or 0 for r in runs) + summaries,
        "summaries": summaries, "masked": dict(masked.most_common()),
        "turns_masked": sum(masked.values()), "turns_trained": max(total - sum(masked.values()), 0),
    }


def build_hf(cfg: dict | None = None, out: Path = HF_DIR, log=print, progress=None) -> dict:
    """Write the training set for config cfg: data/train.jsonl + data/validation.jsonl, README.md (dataset
    card), stats.json and config.json (exactly the filters used). progress(done, total) is called per run."""
    c = build_config(cfg)
    by_task, drop = _pick(load().get("attempts", []), c)
    (out / "data").mkdir(parents=True, exist_ok=True)
    parts = {s: out / "data" / f"{s}.jsonl.part" for s in ("train", "validation")}
    files = {s: p.open("w", encoding="utf-8", newline="\n") for s, p in parts.items()}
    stats = {"conversations": 0, "attempts": 0, "tasks": len(by_task), "train_turns": 0, "masked_turns": 0,
             "summaries_dropped": 0, "text_with_call_dropped": 0, "no_train_turns_dropped": 0, "split": Counter(), "repo": Counter(), "kind": Counter(), "tier": Counter(),
             "mask_reasons": Counter(), **drop}
    total, done = sum(len(g) for g in by_task.values()), 0
    try:
        for iid, group in sorted(by_task.items()):
            split, summaries = split_of(iid, c["val_share"]), 0
            for rank, row in enumerate(group, 1):
                done += 1
                bundle = _read(DATASET_DIR / "tasks" / f"{row['id']}.json")
                if bundle is None:
                    continue
                stats["attempts"] += 1
                stats["tier"][rft_tier(row)] += 1
                masks = {int(k): v for k, v in (row.get("masked_calls") or {}).items() if v in c["mask"]}
                for rec in swegym.sft_records(bundle, masks=masks, mask_replays=swegym.REPLAYED in c["mask"]):
                    # We train an agent, not a summarizer: keep only a few compaction-summary conversations
                    # (the best runs come first), enough for the summaries the model also writes on Kaggle.
                    if rec["kind"] == "summary":
                        if 0 <= c["summaries_per_task"] <= summaries:
                            stats["summaries_dropped"] += 1
                            continue
                        summaries += 1
                    r = hf_record(rec, row, rank, 1 / len(group), split)
                    # Gemma's chat template renders a turn's text after its tool results, so a turn with both
                    # does not render as generated and shifts the turns after it: drop the conversation.
                    if any(m["role"] == "assistant" and m["content"].strip() and m["tool_calls"] for m in r["messages"]):
                        stats["text_with_call_dropped"] += 1
                        continue
                    if not r["train_turns"]:  # every turn masked (replays + a defective turn): nothing to learn
                        stats["no_train_turns_dropped"] += 1
                        continue
                    files[split].write(json.dumps(r, ensure_ascii=False) + "\n")
                    stats["conversations"] += 1
                    stats["train_turns"] += r["train_turns"]
                    stats["masked_turns"] += r["masked_turns"]
                    stats["split"][split] += 1
                    stats["repo"][r["repo"]] += 1
                    stats["kind"][r["kind"]] += 1
                    stats["mask_reasons"].update(x["reason"] for x in rec["masked"])
                if progress:
                    progress(done, total)
    finally:
        for f in files.values():
            f.close()
    for s, p in parts.items():
        os.replace(p, out / "data" / f"{s}.jsonl")
    import datetime as dt

    stats["built"] = dt.datetime.now().isoformat(timespec="seconds")
    (out / "config.json").write_text(json.dumps(c, indent=1), encoding="utf-8")
    (out / "stats.json").write_text(json.dumps(stats, indent=1), encoding="utf-8")
    (out / "README.md").write_text(hf_card(stats, c), encoding="utf-8", newline="\n")
    log(f"{stats['attempts']} runs on {stats['tasks']} tasks -> {stats['conversations']} conversations "
        f"({dict(stats['split'])}, {dict(stats['kind'])}), turns trained {stats['train_turns']} / masked "
        f"{stats['masked_turns']} -> {out}")
    return stats


def hf_card(stats: dict, cfg: dict | None = None) -> str:
    """README.md (dataset card) for a built folder."""
    c = build_config(cfg)
    by = lambda d: "\n".join(f"| {k} | {v} |" for k, v in sorted(d.items(), key=lambda kv: -kv[1]))  # noqa: E731
    filters = "\n".join(f"| {k} | {v} |" for k, v in describe_config(c))
    masks = "\n".join(f"| {k} | {MASK_REASONS[k]} | {stats['mask_reasons'].get(k, 0)} |" for k in c["mask"] if k in MASK_REASONS)
    return f"""---
pretty_name: gemma-4-swe-gym-rft-trajectories
license: other
task_categories: [text-generation]
tags: [agent, software-engineering, tool-use, swe-gym, rejection-sampling, gemma]
configs:
- config_name: default
  data_files:
  - split: train
    path: data/train.jsonl
  - split: validation
    path: data/validation.jsonl
---

# gemma-4-swe-gym-rft-trajectories

Gemma 4 31B SWE-Gym self-distillation trajectories for rejection-sampling fine-tuning (RFT).

Successful, filtered runs of our competition SWE agent (Gemma 4 31B QAT w4a16, served by vLLM, ADK loop with
compaction, 35 tool calls, 32k context) on SWE-Gym tasks. Each row is one **conversation**: everything the
model saw for one context window, ending with its reply. A run with compactions gives several conversations
(`kind` = `agent`), and each compaction call gives one `kind` = `summary` conversation. This is agent data:
summary conversations are capped per task ({stats['kind'].get('summary', 0)} kept, {stats['summaries_dropped']} dropped).

| | |
|---|---|
| Conversations | {stats['conversations']} (train {stats['split'].get('train', 0)}, validation {stats['split'].get('validation', 0)}) |
| Runs | {stats['attempts']} on {stats['tasks']} tasks (tier A {stats['tier'].get('A', 0)}, tier B {stats['tier'].get('B', 0)}) |
| Assistant turns trained / masked | {stats['train_turns']} / {stats['masked_turns']} |
| Built | {stats.get('built', '')} (filters in `config.json`) |

## Filters

Every run solved its task (all FAIL_TO_PASS and PASS_TO_PASS tests pass). Then:

| Filter | Setting |
|---|---|
{filters}

## Masked turns (`weight: 0`)

A masked turn stays in the conversation as context (later turns depend on it) but is not trained on.

| Reason | Meaning | Turns |
|---|---|---|
{masks}

## Columns

- `messages`: OpenAI chat format. `role`, `content`, `reasoning_content` (the model's thought for that turn),
  `tool_calls` (`arguments` is a JSON string), `tool_call_id`, **`weight`** on assistant turns (`1` = train on
  this turn, `0` = context only; other roles have `null`) and `mask_reason` (why a turn has weight 0).
- `tools`: the tool schemas the model was given, as a JSON string (`json.loads` it for `apply_chat_template(tools=...)`).
- `kind`: `agent` or `summary` (the compaction summarizer; drop these to train the agent turns only).
- `split`: `train` / `validation`, assigned **per task**, so no task is in both.
- `tier`: `A` = the run called `submit_patch`; `B` = solved, but our wall clock ended it before it submitted.
- `task_rank`: 1 = this task's best clean run (tier A first, then fewest tool calls, then least thinking).
- `task_weight`: 1 / (kept runs of the task), so every task can count the same.
- `train_turns` / `masked_turns`: assistant turns with weight 1 / weight 0 in this conversation.

Prompts: hints removed, time allowance rewritten to the Kaggle 6 minutes.

## Training notes

Past thoughts **are** part of the prompt at inference (vLLM replays `reasoning_content` of earlier turns), so
render them in the history when applying the chat template, and check one row: the rendered prompt before each
assistant turn should match the token count vLLM reported. Conversations only grow between compactions, so
training a whole conversation with loss on every `weight: 1` assistant turn equals one sample per model call.
Every row renders prefix-stably with Gemma 4's template (`enable_thinking=True`): rendering the messages up to a
turn extends the rendering up to the turn before it. Conversations where a turn has both text and a tool call
are left out ({stats.get('text_with_call_dropped', 0)} dropped), because the template moves that text after the tool results.
So are conversations with no `weight: 1` turn ({stats.get('no_train_turns_dropped', 0)} dropped).

## Per repo (conversations)

| Repo | Conversations |
|---|---|
{by(stats['repo'])}

**Privacy:** the system prompt is our competition agent's prompt. Keep the repo private until it may be shared.
Source tasks: SWE-Gym (https://huggingface.co/datasets/SWE-Gym/SWE-Gym); generated by Gemma 4 (Gemma terms of use).
"""


def hf_dir(name: str) -> Path | None:
    """data/<name> for a dataset folder name from the dashboard (None if the name is not a plain folder name)."""
    return DATA_DIR / name if _HF_NAME.fullmatch(name or "") and name not in ("distilled_data", "distilled_dataset") else None


def hf_datasets() -> list[dict]:
    """Built training sets: folders under data/ with data/train.jsonl, newest first."""
    out = []
    for d in sorted(DATA_DIR.iterdir()) if DATA_DIR.is_dir() else []:
        f = d / "data" / "train.jsonl"
        if f.is_file():
            st = _read(d / "stats.json") or {}
            out.append({"name": d.name, "built": st.get("built") or "", "conversations": st.get("conversations"),
                        "runs": st.get("attempts"), "tasks": st.get("tasks"), "mtime": f.stat().st_mtime})
    return sorted(out, key=lambda x: -x["mtime"])


def hf_index(out: Path = HF_DIR) -> dict:
    """A built set's rows without their messages (the Dataset tab's list), its config and stats, plus where
    each row starts in its file so hf_row can read one row without parsing the rest. Cached per folder until
    a data file changes."""
    files = [f for f in (out / "data" / f"{s}.jsonl" for s in ("train", "validation")) if f.is_file()]
    if not files:
        return {"error": f"no built dataset at {out}: build one in the Build dataset tab "
                         f"(or python scripts/modal.py export --hf {out.relative_to(ROOT)})", "rows": []}
    stamp = tuple(f.stat().st_mtime for f in files)
    key = "hf:" + str(out)
    with _lock:
        hit = _cache.get(key)
        if hit and hit[0] == stamp:
            return hit[1]  # type: ignore[return-value]
    rows, where = [], {}
    for f in files:
        with f.open("rb") as fh:
            while True:
                pos, line = fh.tell(), fh.readline()
                if not line:
                    break
                if not line.strip():
                    continue
                r = json.loads(line)
                s = {k: v for k, v in r.items() if k not in _HF_SUMMARY_DROP}
                s.update(n_messages=len(r.get("messages") or []), chars=len(line))
                rows.append(s)
                where[r["id"]] = (f, pos)
    cfg = _read(out / "config.json")
    data = {"name": out.name, "dir": str(out), "rows": rows, "stats": _read(out / "stats.json") or {},
            "config": cfg, "describe": describe_config(cfg) if cfg else None, "_where": where}
    with _lock:
        _cache[key] = (stamp, data)
    return data


def hf_row(row_id: str, out: Path = HF_DIR) -> dict | None:
    """One built row in full, plus the run's unify row (why it is a candidate, its masks)."""
    loc = (hf_index(out).get("_where") or {}).get(row_id)
    if not loc:
        return None
    with loc[0].open("rb") as fh:
        fh.seek(loc[1])
        r = json.loads(fh.readline())
    aid = f"{r['instance_id']}.a{r['attempt']}"
    attempt = next((a for a in load().get("attempts", []) if a.get("id") == aid), None)
    return {"row": r, "attempt": attempt}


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
    row = next((r for r in load(out).get("attempts", []) if r.get("id") == attempt_id), None)
    masks = {int(k): v for k, v in ((row or {}).get("masked_calls") or {}).items()}
    t["sft"] = [{k: v for k, v in r.items() if k != "tools"} for r in swegym.sft_records(b, masks=masks)]
    t["rft"] = {"row": row, "candidate": bool(row and is_rft(row))}
    return t
