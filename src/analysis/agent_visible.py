#!/usr/bin/env python3
"""What the agent actually sees (problem + hints). Tests are applied only after submit_patch."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "data" / "tasks.jsonl"
OUT = ROOT / "experiments" / "14_agent_visible_fields.md"


def main() -> None:
    n = 0
    hints_n = 0
    hints_path = 0
    f2p_n = 0
    feature = 0
    for raw in TASKS.read_text().splitlines():
        if not raw.strip():
            continue
        row = json.loads(raw)
        n += 1
        h = (row.get("hints_text") or "").strip()
        if h:
            hints_n += 1
            gold = [
                ln[6:]
                for ln in (row.get("patch") or "").splitlines()
                if ln.startswith("+++ b/")
            ]
            if any(Path(g).name in h or g in h for g in gold):
                hints_path += 1
        if row.get("FAIL_TO_PASS"):
            f2p_n += 1
        stmt = (row.get("problem_statement") or "").lower()
        if stmt.startswith("✨") or "add support" in stmt or "add a" in stmt:
            feature += 1
    OUT.write_text(
        "\n".join(
            [
                "# Agent-visible task fields (public 129)",
                "",
                f"- tasks: {n}",
                f"- non-empty `hints_text` (injected as `## Hints:`): **{hints_n}/{n}**",
                f"- hints mention a gold path/filename: {hints_path}/{hints_n or 1}",
                f"- tasks with FAIL_TO_PASS in jsonl: {f2p_n}/{n} (NOT copied into the agent user message)",
                f"- feature-ish issues (✨ / add support): {feature}/{n}",
                "",
                "Harness (`agent_runner.py`): user message = repo + problem_statement + optional hints + budget. "
                "`test_patch` is applied only in Phase 2 after `submit_patch`. Read existing tests; do not wait for hidden ones.",
                "",
            ]
        )
        + "\n"
    )
    print(OUT.read_text())


if __name__ == "__main__":
    main()
