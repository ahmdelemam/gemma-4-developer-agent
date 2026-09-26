#!/usr/bin/env bash
# One submission per day. Packs agent/ then uploads to Kaggle.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi
export KAGGLE_KEY="${KAGGLE_KEY:-${KAGGLE_API_TOKEN:-}}"
export KAGGLE_API_TOKEN="${KAGGLE_API_TOKEN:-${KAGGLE_KEY:-}}"
export PATH="$ROOT/.venv/bin:$PATH"
# Why: user must approve after we have local/Colab numbers that can beat 0.13. Do not burn the 1/day slot on guesswork.
if [[ "${SUBMIT_APPROVED:-false}" != "true" ]]; then
  echo "SUBMIT_APPROVED is not true. Set it in .env after you approve a zip with measured numbers > 0.13."
  exit 1
fi
# Why: 1 submit/day. Last zip (56557867) used 2026-09-25 and scored 0.00 on compile.
if [[ "${KAGGLE_LAST_SUBMIT_DATE:-}" == "$(date -u +%Y-%m-%d)" ]]; then
  echo "Already submitted ${KAGGLE_LAST_SUBMIT_ID:-?} on ${KAGGLE_LAST_SUBMIT_DATE}. Wait until tomorrow UTC."
  exit 1
fi
bash scripts/pack_submission.sh
# Kaggle agent competitions take a zip as a competition submission.
kaggle competitions submit -c gemma-4-developer-agent \
  -f submissions/submission.zip \
  -m "${1:-v2: thoughts off, no thinking_level, 300s pytest timeout, 5min, grep+graph}"
kaggle competitions submissions -c gemma-4-developer-agent | head
TODAY="$(date -u +%Y-%m-%d)"
# Record the UTC day so the quota guard cannot double-submit.
if grep -q '^KAGGLE_LAST_SUBMIT_DATE=' .env; then
  sed -i '' "s/^KAGGLE_LAST_SUBMIT_DATE=.*/KAGGLE_LAST_SUBMIT_DATE=${TODAY}/" .env
else
  printf '\nKAGGLE_LAST_SUBMIT_DATE=%s\n' "${TODAY}" >> .env
fi
