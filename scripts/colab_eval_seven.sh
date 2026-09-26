#!/usr/bin/env bash
set -euo pipefail

BASE=/content
mkdir -p "$BASE/data/snapshots" "$BASE/data/graphs" "$BASE/data/embeddings" \
  "$BASE/data/wheels" "$BASE/agent" "$BASE/results" /root/.kaggle

if [[ -f "$BASE/kaggle.json" ]]; then
  cp "$BASE/kaggle.json" /root/.kaggle/kaggle.json
  chmod 600 /root/.kaggle/kaggle.json
fi
export KAGGLE_API_TOKEN="$BASE/access_token"

for task in rich_4070 rich_3675 fastapi_15589 fastapi_15280; do
  if [[ ! -f "$BASE/data/snapshots/$task.tgz" ]]; then
    cat "$BASE/$task.tgz.part."* > "$BASE/data/snapshots/$task.tgz"
  fi
done

for task in httpx_3672 requests_7505 requests_7309; do
  if [[ -f "$BASE/$task.tgz" ]]; then
    mv "$BASE/$task.tgz" "$BASE/data/snapshots/$task.tgz"
  elif [[ ! -f "$BASE/data/snapshots/$task.tgz" ]]; then
    echo "MISSING_SNAPSHOT $task" >&2
    exit 1
  fi
done

for graph in "$BASE"/*.json; do
  [[ -f "$graph" ]] && mv "$graph" "$BASE/data/graphs/"
done
for embedding in "$BASE"/*.npz; do
  [[ -f "$embedding" ]] && mv "$embedding" "$BASE/data/embeddings/"
done

unzip -oq "$BASE/agent_slice.zip" -d "$BASE/agent"
unzip -oq "$BASE/wheels.zip" -d "$BASE"
if [[ -f "$BASE/tasks.jsonl" ]]; then
  mv "$BASE/tasks.jsonl" "$BASE/data/tasks.jsonl"
elif [[ ! -f "$BASE/data/tasks.jsonl" ]]; then
  echo "MISSING_TASK_INDEX" >&2
  exit 1
fi

python3 - "$BASE/data/tasks.jsonl" <<'PY'
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
ids = {
    "httpx_3672", "requests_7505", "requests_7309", "rich_4070",
    "rich_3675", "fastapi_15589", "fastapi_15280",
}
rows = [json.loads(line) for line in path.read_text().splitlines()]
selected = [row for row in rows if row.get("instance_id") in ids]
if len(selected) != len(ids):
    raise SystemExit(f"expected {len(ids)} tasks, found {len(selected)}")
path.write_text("".join(json.dumps(row) + "\n" for row in selected))
print("TASK_SLICE", len(selected))
PY

python3 -m pip install -U kagglehub vllm
python3 - <<'PY'
import kagglehub
from pathlib import Path
import subprocess
import sys

wheelhouse = Path(kagglehub.dataset_download("metric/gemma-4-developer-agent-wheelhouse"))
print("WHEELHOUSE", wheelhouse)
subprocess.check_call([
    sys.executable, "-m", "pip", "install", "--find-links", str(wheelhouse),
    "swegemma==0.2.7", "adk-submission==0.2.11", "google-adk==1.36.1",
])
PY
python3 -m pip install --force-reinstall 'protobuf==6.33.6' 'mcp>=2,<3'
python3 - <<'PY'
import google.protobuf
import torch
import swegemma
import adk_submission

print("IMPORTS_OK", google.protobuf.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))
PY
python3 - <<'PY'
import kagglehub
from pathlib import Path

weights = kagglehub.model_download("google/gemma-4/other/gemma-4-31b-it-qat-w4a16-ct")
Path("/content/gemma_weights.txt").write_text(weights)
print("MODEL_READY", Path(weights).exists())
PY

export GEMMA_WEIGHTS="$(cat "$BASE/gemma_weights.txt")"
export DATA_DIR="$BASE/data"
export SUBMISSION_DIR="$BASE/agent"
export EVAL_TASK_IDS=httpx_3672,requests_7505,requests_7309,rich_4070,rich_3675,fastapi_15589,fastapi_15280
export RESULTS_DIR="$BASE/results"
export MAX_MODEL_LEN=32768
export PYTHONUNBUFFERED=1
python3 "$BASE/colab_run_eval.py"