"""SWE-Gym task data, grading and SFT export for the Modal self-distillation runs.

Pure Python (no modal, no swegemma) so it runs both on Modal and locally (`scripts/modal.py export`).

SWE-Gym (https://huggingface.co/datasets/SWE-Gym/SWE-Gym, 2438 tasks) ships one prebuilt SWE-bench
style image per task: the repo is at /testbed at base_commit and its deps are in the conda env
`testbed`. A task is resolved when every FAIL_TO_PASS and PASS_TO_PASS test passes after the
agent patch and the test patch are applied (the SWE-bench rule), not the competition's
"exit code of the test files" rule, because these repos often have unrelated failing tests.
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

DATASET = "SWE-Gym/SWE-Gym"
PARQUET = "data/train-00000-of-00001.parquet"
IMAGE_PREFIX = "xingyaoww/sweb.eval.x86_64."
# More node ids than this and the tests run per file instead (pandas P2P lists reach thousands).
MAX_NODE_IDS = 300
# Bump when grading rules change: cached gold failures from older versions are re-run.
# 2: path-embedded ids (_testbed_ -> _workspace_) and network access while grading.
# 3: ANSI colors, pytest-pretty/sugar summaries, cacheprovider-dependent plugins, escaped and unicode
#    ids, P2P tests the reference fix itself fails (environment-broken) left out of grading.
GRADER_VERSION = 3


def image_tag(instance_id: str) -> str:
    """SWE-Gym's Docker Hub image for a task ("getmoto__moto-7365" -> ...getmoto_s_moto-7365)."""
    return IMAGE_PREFIX + instance_id.replace("__", "_s_").lower()


def load_rows(parquet_path: Path) -> dict[str, dict]:
    import pyarrow.parquet as pq

    rows = {}
    for r in pq.read_table(parquet_path).to_pylist():
        for key in ("FAIL_TO_PASS", "PASS_TO_PASS"):
            v = r.get(key)
            r[key] = json.loads(v) if isinstance(v, str) else list(v or [])
        r["hints_text"] = r.get("hints_text") or ""
        rows[r["instance_id"]] = r
    return rows


def select_tasks(rows: dict[str, dict], *, shard: str = "", task_ids: list[str] | None = None,
                 limit: int = 0, seed: int = 0) -> list[str]:
    """Task ids for one session. The full list is shuffled with a fixed seed so every shard gets a
    mix of repos; shard "2/5" takes every 5th task starting at the 2nd, so shards never overlap.
    An account with more budget can take several slices: "1-4/27" or "1,5,9/27"."""
    ids = sorted(rows)
    random.Random(seed).shuffle(ids)
    if task_ids:  # a chosen subset, still split across accounts by --shard
        unknown = [t for t in task_ids if t not in rows]
        if unknown:
            raise ValueError(f"unknown SWE-Gym ids: {unknown[:5]}")
        wanted = set(task_ids)
        ids = [t for t in ids if t in wanted]
    if shard:
        ids = [t for k in shard_slices(shard) for t in ids[k[0] - 1::k[1]]]
    return ids[:limit] if limit else ids


def patch_size(patch: str) -> tuple[int, int]:
    """(files, changed lines) of a unified diff."""
    lines = patch.splitlines()
    files = sum(1 for l in lines if l.startswith("diff --git"))
    changed = sum(1 for l in lines if l[:1] in "+-" and not l.startswith(("+++", "---")))
    return files, changed


def shard_slices(shard: str) -> list[tuple[int, int]]:
    """"1-4/27" -> [(1, 27), (2, 27), (3, 27), (4, 27)]; "2/5" -> [(2, 5)]."""
    spec, n = shard.split("/")
    n = int(n)
    ks: list[int] = []
    for part in spec.split(","):
        a, _, b = part.partition("-")
        ks += range(int(a), int(b or a) + 1)
    if not ks or any(not 1 <= k <= n for k in ks) or len(set(ks)) != len(ks):
        raise ValueError(f"shard {shard}: want k/n, a-b/n or a,b,c/n with 1 <= k <= n, no repeats")
    return [(k, n) for k in ks]


def hint_section(hints: str) -> str:
    """The exact block swegemma's build_agent_prompt adds for hints (plus the "\\n" join)."""
    return f"## Hints:\n{hints.strip()}\n\n" if hints and hints.strip() else ""


# --------------------------------------------------------------------------- grading
def test_command(test_files: list[str], node_ids: list[str], *, by_file: bool) -> str:
    import shlex

    targets = test_files if by_file or len(node_ids) > MAX_NODE_IDS else node_ids
    # pretty/sugar replace the -rA summary; colors break the parser. Keep the cache plugin: some repo
    # plugins need it (hydra's pytest-snail crashes at configure without it).
    return ("python -m pytest -rA --tb=no --color=no -p no:pretty -p no:sugar "
            + " ".join(shlex.quote(t) for t in targets))


_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_STATUS = re.compile(r"^(PASSED|FAILED|ERROR|XFAIL|XPASS|SKIPPED)\s+(\S.*?)(?:\s+-\s+.*)?$")


def parse_pytest(output: str) -> dict[str, str]:
    """node id -> status from the `-rA` short summary (the same lines SWE-bench parses)."""
    found: dict[str, str] = {}
    for line in _ANSI.sub("", output).splitlines():
        m = _STATUS.match(line.strip())
        if m and "::" in m.group(2):
            found.setdefault(m.group(2).strip(), m.group(1))
    return found


def _status(statuses: dict[str, str], test: str) -> str | None:
    """SWE-Gym's ids were cut at the first space by the SWE-bench log parser ("...[data13-timestamp[us,"
    for "...[data13-timestamp[us, UTC]]"); such an id matches the full pytest ids it starts with."""
    # Other spellings of the same id: the repo path embedded in params (MONAI "..._testbed_tests_..." is
    # "_workspace_" here), regex escapes SWE-Gym kept ("Period\\('2017',"), and non-ASCII params, which
    # pytest prints escaped ("the-unicode-\\U0001f4a9-key").
    unescaped = re.sub(r"\\(.)", r"\1", test)
    for cand in dict.fromkeys([test, unescaped]):
        moved = cand.replace("_testbed_", "_workspace_").replace("/testbed/", "/workspace/")
        for c in dict.fromkeys([cand, moved, moved.encode("unicode_escape").decode("ascii")]):
            if c in statuses:
                return statuses[c]
        if moved.count("[") > moved.count("]"):  # cut at the first space
            hits = {s for k, s in statuses.items() if k.startswith(moved + " ")}
            if hits:
                return "PASSED" if hits <= {"PASSED", "XFAIL"} else "FAILED"
    return None


def grade(statuses: dict[str, str], f2p: list[str], p2p: list[str], *, gold: bool = False) -> dict:
    """SWE-bench rule: every FAIL_TO_PASS and PASS_TO_PASS test passes. For the reference patch
    (gold=True), a few PASS_TO_PASS failures with every FAIL_TO_PASS passing mean those tests are broken
    in this environment (S3, timezones...): they go to p2p_broken and attempts are graded without them."""
    ok = lambda t: _status(statuses, t) in ("PASSED", "XFAIL")  # noqa: E731
    f2p_fail = [t for t in f2p if not ok(t)]
    p2p_fail = [t for t in p2p if not ok(t)]
    broken: list[str] = []
    if gold and f2p and not f2p_fail and p2p_fail and len(p2p_fail) <= max(3, len(p2p) // 20):
        broken, p2p_fail = p2p_fail, []
    return {
        "resolved": bool(f2p) and not f2p_fail and not p2p_fail, "p2p_broken": broken,
        "f2p_passed": len(f2p) - len(f2p_fail), "f2p_total": len(f2p),
        "p2p_passed": len(p2p) - len(p2p_fail), "p2p_total": len(p2p),
        "f2p_failed": f2p_fail[:50], "p2p_failed": p2p_fail[:50],
    }


# --------------------------------------------------------------------------- SFT export
def conversations(llm_calls: list[dict]) -> list[tuple[list[dict], list | None, dict, list[int]]]:
    """Rebuild (messages, tools, last response, call indices) segments from run_eval.RawCapture's
    delta-coded calls.

    Each call stores the messages it shares with the previous call by count (`keep`) plus the new
    ones (`append`). A call that keeps less than the previous call sent starts a new segment: ADK
    compaction rewrote the history, so the model saw a different conversation from there on.
    """
    segments = []
    messages: list[dict] = []
    tools = None
    last_resp = None
    idx: list[int] = []
    for i, call in enumerate(llm_calls):
        if call.get("tools") is not None:
            tools = call["tools"]
        if messages and call.get("keep", 0) < len(messages) and last_resp is not None:
            segments.append((messages, tools, last_resp, idx))
            idx = []
        messages = messages[: call.get("keep", 0)] + list(call.get("append") or [])
        last_resp = call.get("response")
        idx.append(i)
    if messages and last_resp is not None:
        segments.append((messages, tools, last_resp, idx))
    return segments


def _assistant(response: dict) -> dict | None:
    try:
        msg = dict(response["choices"][0]["message"])
    except (KeyError, IndexError, TypeError):
        return None
    out = {"role": "assistant", "content": msg.get("content") or ""}
    if msg.get("reasoning_content"):
        out["reasoning_content"] = msg["reasoning_content"]
    if msg.get("tool_calls"):
        out["tool_calls"] = msg["tool_calls"]
    return out


_ALLOWANCE = re.compile(r"- Time allowance: [\d.]+ minutes")


def _strip(content, section: str, minutes: str):
    """Drop the hints section and state the Kaggle time budget (distillation runs used a longer one)."""
    fix = lambda s: _ALLOWANCE.sub(f"- Time allowance: {minutes} minutes", s.replace(section, "") if section else s)  # noqa: E731
    if isinstance(content, str):
        return fix(content)
    if isinstance(content, list):
        return [{**p, "text": fix(p["text"])} if isinstance(p, dict) and isinstance(p.get("text"), str) else p
                for p in content]
    return content


SUMMARY_PROMPT = "The following is a conversation history between a user and an AI agent."


def _kind(messages: list[dict]) -> str:
    """"summary" for ADK's compaction calls (the model summarizes the history every ~5 events, as on
    Kaggle), "agent" for the agent's own turns, which after a compaction start from that summary."""
    first = messages[0].get("content") if messages else ""
    text = first if isinstance(first, str) else " ".join(p.get("text", "") for p in first or [] if isinstance(p, dict))
    return "summary" if text.lstrip().startswith(SUMMARY_PROMPT) else "agent"


REPLAYED = "replayed after compaction"


def sft_records(bundle: dict, prompt_minutes: str = "6", masks: dict[int, str] | None = None,
                mask_replays: bool = True) -> list[dict]:
    """Training conversations from one attempt bundle: hints removed from the prompt and the time
    allowance set to the Kaggle budget (eval_config max_time_minutes, rendered like swegemma does).

    Every assistant message gets `weight` (1 = train on it, 0 = context only; OpenAI's fine-tuning
    convention) and each record lists the masked turns in `masked` ({message index, call, reason}).
    Masked: the turns ADK keeps from before a compaction (the model produced them in the previous
    conversation, which already trains them) and the model calls in `masks` (dataset.turn_masks)."""
    d = bundle.get("distill") or {}
    section = d.get("hint_section") or ""
    hints = ((bundle.get("task") or {}).get("hints_text") or "").strip()
    masks = masks or {}
    out = []
    for j, (messages, tools, resp, idx) in enumerate(conversations(bundle.get("llm_calls") or [])):
        final = _assistant(resp)
        msgs = [dict(m) for m in messages] + ([final] if final else [])
        for m in msgs:
            if m.get("role") in ("user", "system"):
                m["content"] = _strip(m.get("content"), section, prompt_minutes)
            if m.get("role") == "assistant" and m.get("reasoning") == m.get("reasoning_content"):
                m.pop("reasoning", None)  # vLLM echoes the thought under both names
        # The last len(own) assistant messages are this segment's own calls; any before them are replays.
        asst = [k for k, m in enumerate(msgs) if m.get("role") == "assistant"]
        own = idx if final else idx[:-1]
        replays = max(len(asst) - len(own), 0)
        masked = []
        for n, k in enumerate(asst):
            call = own[n - replays] if n >= replays and n - replays < len(own) else None
            why = (REPLAYED if mask_replays else None) if n < replays else masks.get(call) if call is not None else None
            msgs[k]["weight"] = 0 if why else 1
            if why:
                masked.append({"message": k, "call": call, "reason": why})
        text = json.dumps(msgs, ensure_ascii=False)
        out.append({
            "id": f"{bundle['summary']['instance_id']}.s{j}",
            "instance_id": d.get("instance_id"),
            "attempt": d.get("attempt"),
            "segment": j,
            "kind": _kind(messages),
            "repo": bundle["summary"].get("repo"),
            "resolved": bool(bundle["summary"].get("resolved")),
            "hints_used": bool(section),
            # The hint text survived somewhere (e.g. the model quoted it): filter these out.
            "hint_leak": bool(section) and len(hints) >= 40 and hints[:40] in text,
            "mentions_hint": bool(section) and mentions_hint(bundle.get("llm_calls") or []),
            "kaggle_minutes": round(kaggle_seconds(bundle.get("llm_calls") or []) / 60, 2),
            "calls": own,
            "masked": masked,
            "messages": msgs,
            "tools": tools,
        })
    return out


# Per-call latency of one agent alone on the Colab A100 (fit on v9-v11_fail21, 1990 calls, R^2 0.997):
# 0.03 s + output tokens / 43.8 + new prompt tokens / 1916. Kaggle's 4xL4 is ~1-2x slower than that.
A100_BASE_S, A100_DECODE_TPS, A100_PREFILL_TPS = 0.03, 43.8, 1916.0
KAGGLE_SLOWDOWN = 1.5


def kaggle_seconds(llm_calls: list[dict], slowdown: float = KAGGLE_SLOWDOWN) -> float:
    """How long this trajectory would take on Kaggle: every model call replayed at single-agent
    speed (our shared GPU is slower, which is noise, not the model's doing) plus the measured
    time between calls (tool execution). Compare with the 6 min budget, not our wall time."""
    import datetime as dt

    total, prev_prompt, prev_end = 0.0, 0, None
    for c in llm_calls:
        u = (c.get("response") or {}).get("usage") or {}
        p, o = int(u.get("prompt_tokens") or 0), int(u.get("completion_tokens") or 0)
        total += slowdown * (A100_BASE_S + o / A100_DECODE_TPS + max(p - prev_prompt, 0) / A100_PREFILL_TPS)
        prev_prompt = p
        try:
            start = dt.datetime.fromisoformat(str(c["t_start"]).replace(" ", "T"))
        except (KeyError, ValueError):
            start = None
        if start is not None and prev_end is not None:
            total += max((start - prev_end).total_seconds(), 0.0)  # tools + harness between two calls
        if start is not None and c.get("latency_s") is not None:
            prev_end = start + dt.timedelta(seconds=float(c["latency_s"]))
    return round(total, 1)


def brevity(llm_calls: list[dict], tool_calls: int | None) -> tuple[int, int]:
    """Sort key for picking among a task's successful attempts: fewest tool calls (steps), then the
    least thinking (characters of reasoning). Kaggle allows ~6 minutes per task, so training on the
    shortest successful runs teaches the model to be fast."""
    thinking = 0
    for c in llm_calls:
        msg = (((c.get("response") or {}).get("choices") or [{}])[0] or {}).get("message") or {}
        thinking += len(msg.get("reasoning_content") or "")
    return int(tool_calls or 0), thinking


# Python's own "hints" (type hints, return hints...) are not the task's hints.
_PY_HINT = re.compile(r"\b(type|typing|return|argument|arg|parameter|param|annotation|kwarg)[\s_-]?hint(s|ed|ing)?\b"
                      r"|\btypehints?\b|\bget_type_hints\b|\bhint(s)?\s+(for|on)\s+(the\s+)?(type|return|argument|parameter)", re.I)
# References to the provided "## Hints:" section: "the hint says", "according to the hints", "as hinted"...
_TASK_HINT = re.compile(
    r"##\s*hints"
    r"|\b(the|these|those|this|provided|given|maintainer'?s?|issue'?s?|above)\s+hints?\b"
    r"|\bhints?\s+(say|says|said|suggest|suggests|suggested|mention|mentions|mentioned|indicate|indicates|point|points|"
    r"show|shows|state|states|section|text|provided|given|above|tell|tells)\b"
    r"|\b(according\s+to|per|as\s+per|based\s+on|following|from|in|use|using)\s+(the\s+)?hints?\b"
    r"|\bas\s+hinted\b|\bhinted\s+(at|that|by)\b", re.I)


def mentions_hint(llm_calls: list[dict]) -> bool:
    """Does the model refer to the task's hints in its own words? Those turns would teach it to cite
    hints that will not be in the training prompt. Python type hints and the like do not count."""
    for call in llm_calls:
        a = _assistant(call.get("response") or {}) or {}
        for text in (str(a.get("content") or ""), str(a.get("reasoning_content") or "")):
            if _TASK_HINT.search(_PY_HINT.sub(" ", text)):
                return True
    return False
