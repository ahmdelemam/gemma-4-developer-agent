#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/submissions/submission.zip"
mkdir -p "$ROOT/submissions"
rm -f "$OUT"
# Only files the root agent.yaml references. Extra skills/sub_agents in the zip
# can still be loaded by ADK and were in the 0.00 run.
(cd "$ROOT/agent" && zip -r "$OUT" agent.yaml eval_config.yaml configs/sampling.yaml prompts/system.md -x '*.DS_Store')
echo "Wrote $OUT"
unzip -l "$OUT"
# Why: 0.00 LB was compile_submission failing on thinking_budget: 0. Fail the pack if the host schema rejects the zip.
"$ROOT/.venv/bin/python" "$ROOT/src/eval/compile_check.py"
"$ROOT/.venv/bin/python" "$ROOT/src/eval/validate_bundle.py"
