#!/bin/bash
# Runs on the Colab VM. Expects /content/eval_slice.tgz, /content/agent.tgz,
# /content/colab_run_eval.py, and /root/.kaggle/kaggle.json.
set -eu
export LD_LIBRARY_PATH="/usr/lib64-nvidia:${LD_LIBRARY_PATH:-}"
export EVAL_TASK_IDS="httpx_3672,requests_7505,requests_7309,rich_4070,rich_3675,fastapi_15589,fastapi_15280"
export DATA_DIR=/content/data
export SUBMISSION_DIR=/content/agent
export RESULTS_DIR=/content/results
export PYTHONUNBUFFERED=1
export MAX_MODEL_LEN=32768
mkdir -p /content/results /content/data /content/agent

write_progress() {
  python3 -c 'import json,sys; from pathlib import Path; Path("/content/results/progress.json").write_text(json.dumps({"phase":"starting_vllm","index":0,"total":7,"instance_id":"","resolved_so_far":0,"tasks":[],"resolution":"","message":sys.argv[1]})+"\n")' "$1"
}

fail() {
  trap - ERR
  python3 -c 'import json,sys; from pathlib import Path; Path("/content/results/progress.json").write_text(json.dumps({"phase":"error","index":0,"total":7,"instance_id":"","resolved_so_far":0,"tasks":[],"resolution":"","message":sys.argv[1]})+"\n")' "$1"
  exit 1
}
trap 'fail "bootstrap failed"' ERR

if [[ ! -f /content/agent/agent.yaml && -f /content/agent.tgz ]]; then
  rm -rf /content/agent
  mkdir -p /content/agent
  tar -xzf /content/agent.tgz -C /content
fi
if [[ ! -f /content/data/snapshots/httpx_3672.tgz ]]; then
  write_progress "unpacking dataset"
  tar -xzf /content/eval_slice.tgz -C /content/data
else
  echo "slice already on vm"
fi
if ! python3 -c "import swegemma,vllm,adk_submission" >/dev/null 2>&1; then
  write_progress "installing packages"
  python3 -m pip install -U kagglehub vllm
  python3 - <<'PY'
import subprocess, sys
from pathlib import Path
import kagglehub
p = Path(kagglehub.dataset_download("metric/gemma-4-developer-agent-wheelhouse"))
print("WH", p)
subprocess.check_call([
    sys.executable, "-m", "pip", "install", "--find-links", str(p),
    "swegemma==0.2.7", "adk-submission==0.2.11",
])
print("INSTALL_OK")
PY
  python3 -m pip install --force-reinstall 'protobuf==6.33.6' 'mcp>=2,<3' 'pytest-httpbin' 'httpbin'
  apt-get update -qq && apt-get install -y -qq python3.13-venv || true
  python3 -m pip uninstall -y torchaudio >/dev/null 2>&1 || true
else
  echo "packages already installed"
fi
write_progress "downloading weights"
trap - ERR
set +e
python3 /content/colab_run_eval.py
code=$?
set -e
trap 'fail "bootstrap failed"' ERR
if [[ "$code" -ne 0 ]]; then
  exit "$code"
fi
echo EVAL_DONE
