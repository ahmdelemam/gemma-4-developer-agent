#!/usr/bin/env python3
"""Compare several runs side by side, and show which tasks flipped between two of them.

The question behind an A/B is never "what was the score" but "which bucket moved, and which tasks
changed verdict". `digest.py summary` answers that for ONE run; this answers it across runs.

    python compare_runs.py v5_rich48_a100 v7_rich48_t4                 # side-by-side buckets
    python compare_runs.py v5_rich48_a100 v8_rich48_full --flips       # + task-level verdict changes
    python compare_runs.py --all                                       # every run with a summary.json

Reads `experiments/runs/<run_id>/analysis/summary.json` (written by `digest.py summary`); pass
`--digest` to run the digest first for any run that is missing one.

Flips are computed over the tasks BOTH runs contain, and tasks present in only one of them are reported
separately instead of being counted as gains or dropped silently: on unequal task sets (an 11-task slice
against a 48-task run) a new-only task has no previous verdict to change.

A field missing from a summary (older digest version) is reported per run rather than silently counted
as the negative bucket - in this repo a number has to come from an artefact, not from absence of data.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]  # .agents/skills/analyze-run/scripts -> repo root
RUNS = ROOT / "experiments" / "runs"

# Field, width, alignment. Header and rows share these widths so the columns line up.
COLS = [("run", 26, "<"), ("tasks", 6, ">"), ("resolved", 10, ">"), ("empty", 8, ">"), ("patched", 9, ">"),
        ("streak>=3", 11, ">"), ("no tests", 10, ">"), ("compacted", 11, ">"), ("calls/task", 12, ">")]
TRACKED = ("patch_lines", "max_repeat_streak", "tests_run", "compactions", "wall_s")


def load(run_id: str, allow_digest: bool) -> dict | None:
    p = RUNS / run_id / "analysis" / "summary.json"
    if not p.is_file() and allow_digest:
        subprocess.run([sys.executable, str(Path(__file__).with_name("digest.py")), "summary", run_id],
                       cwd=ROOT, capture_output=True, text=True)
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text())
    except Exception as exc:  # a digest interrupted mid-write leaves a partial file: skip, don't abort
        print(f"! {run_id}: unreadable summary.json ({type(exc).__name__}) - skipped")
        return None
    if not isinstance(data, dict):
        print(f"! {run_id}: summary.json is not an object - skipped")
        return None
    return data


def bucket(t: dict) -> dict:
    empty = not t.get("patch_lines") or (t.get("patch_lines") or [0, 0])[0] == 0
    return {
        "resolved": bool(t.get("resolved")),
        "empty_patch": empty,
        "patched": not empty,
        "streak3": (t.get("max_repeat_streak") or 0) >= 3,
        "no_tests": not t.get("tests_run"),
        "compacted": (t.get("compactions") or 0) > 0,
        "calls": t.get("tool_calls_emitted") or 0,
        "wall_s": t.get("wall_s") or 0,
        "end": t.get("end_reason") or t.get("primary") or "?",
    }


def fmt(cells: list[str]) -> str:
    # Align goes BEFORE the width in a format spec ("<26", not "26<"): with the nested-field form
    # "{:{w}{a}}" Python would read the spec as width-then-type and reject '<' as a type code.
    out = []
    for c, (_, w, a) in zip(cells, COLS):
        out.append(f"{str(c):<{w}}" if a == "<" else f"{str(c):>{w}}")
    return "".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="*")
    ap.add_argument("--flips", action="store_true", help="list tasks whose verdict changed between the last two runs")
    ap.add_argument("--all", action="store_true", help="every run that has a summary.json")
    ap.add_argument("--digest", action="store_true", help="run digest.py first when a summary is missing")
    args = ap.parse_args()

    ids = args.runs
    if args.all or not ids:
        ids = sorted(p.parent.parent.name for p in RUNS.glob("*/analysis/summary.json"))
    if not ids:
        print("no runs with analysis/summary.json (run: python digest.py summary <run_id>)")
        return 1
    data = {r: load(r, args.digest) for r in ids}
    for r, d in data.items():
        if d is None and not (RUNS / r / "analysis" / "summary.json").is_file():
            print(f"! {r}: no analysis/summary.json (run: python digest.py summary {r})")
    ok = {r: d for r, d in data.items() if d}
    if not ok:
        return 1

    print(fmt([c for c, _, _ in COLS]))
    per_task: dict[str, dict[str, dict]] = {}
    gaps: dict[str, set[str]] = {}
    for r, d in ok.items():
        tasks = d.get("tasks") or []
        bs = [bucket(t) for t in tasks]
        per_task[r] = {(t.get("instance_id") or f"task#{i}"): bucket(t) for i, t in enumerate(tasks)}
        gaps[r] = {f for f in TRACKED if tasks and all(f not in t for t in tasks)}
        n = len(bs) or 1
        res = sum(b["resolved"] for b in bs)
        print(fmt([r, str(len(bs)), f"{res} ({100 * res / n:.0f}%)",
                   str(sum(b["empty_patch"] for b in bs)), str(sum(b["patched"] for b in bs)),
                   str(sum(b["streak3"] for b in bs)), str(sum(b["no_tests"] for b in bs)),
                   str(sum(b["compacted"] for b in bs)), f"{sum(b['calls'] for b in bs) / n:.1f}"]))
    for r, missing in gaps.items():
        if missing:
            print(f"! {r}: no data for {', '.join(sorted(missing))} in any task "
                  "(older digest?) - those columns understate the run")

    if args.flips:
        if len(ok) < 2:
            print("\nflips need two runs")
        else:
            base, new = list(ok)[-2], list(ok)[-1]
            a, b = per_task[base], per_task[new]
            common = set(a) & set(b)
            gained = sorted(t for t in common if b[t]["resolved"] and not a[t]["resolved"])
            lost = sorted(t for t in common if not b[t]["resolved"] and a[t]["resolved"])
            fixed_empty = sorted(t for t in common if not b[t]["empty_patch"] and a[t]["empty_patch"])
            still = sorted(t for t in common if b[t]["empty_patch"] and a[t]["empty_patch"])
            print(f"\nflips {base} -> {new} ({len(common)} shared tasks)")
            print(f"  gained ({len(gained)}): {', '.join(gained) or '-'}")
            print(f"  lost   ({len(lost)}): {', '.join(lost) or '-'}")
            print(f"  empty->patched ({len(fixed_empty)}): {', '.join(fixed_empty) or '-'}")
            print(f"  still empty ({len(still)}): {', '.join(still) or '-'}")
            only_new, only_base = sorted(set(b) - set(a)), sorted(set(a) - set(b))
            if only_new or only_base:
                print(f"  excluded: {len(only_new)} task(s) only in {new}, "
                      f"{len(only_base)} only in {base} - no previous verdict to compare")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
