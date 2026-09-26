#!/bin/bash
# Evaluates all 129 tasks on Colab A100 runtime matching official Kaggle configuration.
set -euo pipefail

export LD_LIBRARY_PATH="/usr/lib64-nvidia:${LD_LIBRARY_PATH:-}"
export DATA_DIR="/content/data"
export SUBMISSION_DIR="/content/agent"
export RESULTS_DIR="/content/results"
export EVAL_TASK_IDS="ALL"
export MAX_MODEL_LEN=32768
export GPU_MEMORY_UTILIZATION=0.80
export PYTHONUNBUFFERED=1

mkdir -p "$DATA_DIR" "$RESULTS_DIR" "$SUBMISSION_DIR"

# 1. Verify / Download Full 129-task dataset from Kaggle
if [[ ! -f "$DATA_DIR/tasks.jsonl" || $(wc -l < "$DATA_DIR/tasks.jsonl") -lt 120 ]]; then
    echo "Downloading full 129-task dataset from Kaggle..."
    mkdir -p /content/data_full
    kaggle competitions download -c gemma-4-developer-agent -p /content/data_full
    echo "Unpacking dataset into $DATA_DIR..."
    unzip -q -o /content/data_full/gemma-4-developer-agent.zip -d "$DATA_DIR"
    rm -rf /content/data_full
fi

echo "Total tasks in $DATA_DIR/tasks.jsonl: $(wc -l < "$DATA_DIR/tasks.jsonl")"
echo "Total snapshots: $(ls -1 "$DATA_DIR/snapshots"/*.tgz 2>/dev/null | wc -l)"

# 2. Run evaluation on all 129 tasks
python3 /content/colab_run_eval.py > /content/results/eval_129.log 2>&1
