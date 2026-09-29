#!/usr/bin/env python3
"""Compare several runs side by side, and show which tasks flipped between two of them.

The question behind an A/B is never "what was the score" but "which bucket moved, and which tasks
changed verdict". `digest.py summary` answers that for ONE run; this answers it across runs.

    python compare_runs.py v5_rich48_a100 v7_rich48_t4                 # side-by-side buckets
    python compare_runs.py v5_rich48_a100 v8_rich48_full --flips       # + task-level verdict changes
    python compare_runs.py --all                                       # every run with a summary.json

Reads `experiments/runs/<run_id>/analysis/summary.json` (written by `digest.py summary`); pass
`--digest` to run the digest first for any run that is missing one.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]  # .agents/skills/analyze-run/scripts -> repo root
RUNS = ROOT / "experiments" / "runs"


def load(run_id: str, allow_digest: bool) -> dict | None:
    p = RUNS / run_id / "analysis" / "summary.json"
    if not p.is_file() and allow_digest:
        subprocess.run([sys.executable, str(Path(__file__).with_name("digest.py")), "summary", run_id],
                       cwd=ROOT, capture_output=True, text=True)
    if not p.is_file():
        return None
    return json.loads(p.read_text())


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
    data = {r: load(r, args.digest) for r in ids}
    for r, d in data.items():
        if d is None:
            print(f"! {r}: no analysis/summary.json (run: python digest.py summary {r})")
    ok = {r: d for r, d in data.items() if d}
    if not ok:
        return 1

    print(f"{'run':<24}{'tasks':>6}{'resolved':>10}{'empty':>8}{'patched':>9}{'streak>=3':>11}"
          f"{'no tests':>10}{'compacted':>11}{'calls/task':>12}")
    per_task = {}
    for r, d in ok.items():
        tasks = d.get("tasks") or []
        bs = [bucket(t) for t in tasks]
        per_task[r] = {t["instance_id"]: bucket(t) for t in tasks}
        n = len(bs) or 1
        print(f"{r:<24}{len(bs):>6}"
              f"{sum(b['resolved'] for b in bs):>5} ({100 * sum(b['resolved'] for b in bs) / n:>4.0f}%)"
              f"{sum(b['empty_patch'] for b in bs):>8}"
              f"{sum(b['patched'] for b in bs):>9}"
              f"{sum(b['streak3'] for b in bs):>11}"
              f"{sum(b['no_tests'] for b in bs):>10}"
              f"{sum(b['compacted'] for b in bs):>11}"
              f"{sum(b['calls'] for b in bs) / n:>12.1f}")

    if args.flips and len(ok) >= 2:
        base, new = list(ok)[-2], list(ok)[-1]
        a, b = per_task[base], per_task[new]
        gained = [t for t in b if b[t]["resolved"] and not (a.get(t) or {}).get("resolved")]
        lost = [t for t in b if not b[t]["resolved"] and (a.get(t) or {}).get("resolved")]
        fixed_empty = [t for t in b if not b[t]["empty_patch"] and (a.get(t) or {}).get("empty_patch")]
        print(f"\nflips {base} -> {new}")
        print(f"  gained ({len(gained)}): {', '.join(sorted(gained)) or '-'}")
        print(f"  lost   ({len(lost)}): {', '.join(sorted(lost)) or '-'}")
        print(f"  empty->patched ({len(fixed_empty)}): {', '.join(sorted(fixed_empty)) or '-'}")
        still = [t for t in b if b[t]["empty_patch"] and (a.get(t) or {}).get("empty_patch")]
        print(f"  still empty ({len(still)}): {', '.join(sorted(still)) or '-'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
