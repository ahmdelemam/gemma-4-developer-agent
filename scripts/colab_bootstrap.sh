#!/bin/bash
# Runs on the Colab VM. Gets the selected tasks' data from Kaggle (DATA_SOURCE=kaggle, files
# listed in /content/kaggle_files.txt) or the mounted Google Drive (no upload from the laptop),
# installs the scorer's pinned wheels, then runs colab_run_eval.py.
# Expects: /content/agent/ (submission), /content/colab_run_eval.py, /root/.kaggle/token,
# Drive mounted at /content/drive (drive mode), and RUN_ID / RUN_DESC / EVAL_TASK_IDS in the env file.
set -eu
[[ -f /content/run.env ]] && set -a && source /content/run.env && set +a
export LD_LIBRARY_PATH="/usr/lib64-nvidia:${LD_LIBRARY_PATH:-}"
export DRIVE_DATA="${DRIVE_DATA:-/content/drive/MyDrive/gemma/gemma-swe-competition/data}"
export DATA_SOURCE="${DATA_SOURCE:-drive}"
# Empty RUNS_DIR (kaggle mode) keeps results on the VM only.
export RUNS_DIR="${RUNS_DIR-/content/drive/MyDrive/gemma/runs}"
export DATA_DIR=/content/data
export SUBMISSION_DIR=/content/agent
export RESULTS_DIR=/content/results
export PYTHONUNBUFFERED=1
export MAX_MODEL_LEN=32768
export KAGGLE_API_TOKEN="$(cat /root/.kaggle/token)"
mkdir -p "$RESULTS_DIR" "$DATA_DIR"

progress() {
  python3 -c 'import json,sys; from pathlib import Path; Path("/content/results/progress.json").write_text(json.dumps({"phase":sys.argv[1],"index":0,"total":0,"instance_id":"","resolved_so_far":0,"tasks":[],"resolution":"","message":sys.argv[2],"run_id":sys.argv[3]})+"\n")' "$1" "$2" "${RUN_ID:-}"
}
trap 'progress error "bootstrap failed (see bootstrap.log)"' ERR

if [[ "$DATA_SOURCE" == "kaggle" ]]; then
progress starting_vllm "downloading task data from Kaggle"
python3 -m pip install -q -U kaggle
python3 - <<'PY'
import os, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from kaggle.api.kaggle_api_extended import KaggleApi

dst = Path(os.environ["DATA_DIR"])
if Path("/content/wheels.tgz").is_file():  # uploaded by the launcher; saves ~124 Kaggle calls
    import tarfile
    tarfile.open("/content/wheels.tgz").extractall(dst, filter="data")
wanted = dict(l.split("\t") for l in Path("/content/kaggle_files.txt").read_text().splitlines() if l.strip())
have = lambda rel: (dst / rel).is_file() and (dst / rel).stat().st_size == int(wanted[rel])
todo = [rel for rel in wanted if not have(rel)]
print(f"kaggle: {len(wanted) - len(todo)} of {len(wanted)} files already on the VM, fetching {len(todo)}", flush=True)

# No stdout/stderr redirection here: it is process-global and not thread-safe (it swallowed
# every error). Kaggle rate-limits bursts (429), so few workers and long backoff.
def fetch(rel: str) -> str:
    out = dst / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    api = KaggleApi(); api.authenticate()
    err = "size mismatch"
    for attempt in range(6):
        try:
            api.competition_download_file("gemma-4-developer-agent", rel, path=str(out.parent), force=True, quiet=True)
            if have(rel):
                return rel
        except Exception as e:
            err = f"{type(e).__name__}: {e}"
        wait = 60 * 2 ** attempt if "429" in err else 5 * 2 ** attempt
        print(f"retry {rel} in {wait}s ({err[:120]})", flush=True)
        time.sleep(wait)
    raise RuntimeError(f"kaggle download failed: {rel} ({err})")

with ThreadPoolExecutor(4) as pool:
    for i, rel in enumerate(pool.map(fetch, todo), 1):
        print(f"[{i}/{len(todo)}] {rel}", flush=True)
print("DATA_OK", len(wanted), "files", flush=True)
PY
else
if [[ ! -f "$DRIVE_DATA/tasks.jsonl" ]]; then
  progress error "Drive data not found at $DRIVE_DATA (is Drive mounted?)"
  exit 1
fi
# Only after the Drive check: creating RUNS_DIR on an unmounted /content/drive blocks drive.mount().
mkdir -p "$RUNS_DIR"

progress starting_vllm "copying task data from Drive"
python3 - <<'PY'
import json, os, shutil
from pathlib import Path

src = Path(os.environ["DRIVE_DATA"]); dst = Path(os.environ["DATA_DIR"])
ids = [x.strip() for x in os.environ["EVAL_TASK_IDS"].split(",") if x.strip()]
rows = [json.loads(l) for l in (src / "tasks.jsonl").read_text().splitlines() if l.strip()]
(dst / "tasks.jsonl").write_text((src / "tasks.jsonl").read_text())
for sub in ("snapshots", "graphs", "embeddings"):
    (dst / sub).mkdir(parents=True, exist_ok=True)

def copy(a: Path, b: Path) -> None:
    if b.is_file() and b.stat().st_size == a.stat().st_size:
        return
    shutil.copyfile(a, b.with_suffix(b.suffix + ".part"))
    os.replace(b.with_suffix(b.suffix + ".part"), b)

for row in rows:
    if row["instance_id"] not in ids:
        continue
    iid, commit = row["instance_id"], row["base_commit"]
    copy(src / "snapshots" / f"{iid}.tgz", dst / "snapshots" / f"{iid}.tgz")
    for sub, ext in (("graphs", "json"), ("embeddings", "npz")):
        for p in (src / sub).glob(f"*_{commit}.{ext}"):
            copy(p, dst / sub / p.name)
    print("staged", iid, flush=True)
if not (dst / "wheels").is_dir():
    shutil.copytree(src / "wheels", dst / "wheels", ignore=shutil.ignore_patterns("desktop.ini"))
print("DATA_OK", flush=True)
PY
fi

# transformers/tokenizers pinned to the wheelhouse versions: newer transformers (e.g. Colab's 5.16)
# breaks vLLM 0.19.1 on Gemma 4 (AmbiguousGlobalPerLayerAttributeError on head_dim).
# prometheus-fastapi-instrumentator 8.1.0 (wheelhouse): Colab ships 7.1.0, which with Colab's starlette 1.x
# makes every vLLM request fail ('_IncludedRouter' object has no attribute 'path').
if ! python3 -c "import swegemma, vllm, adk_submission, transformers as t, prometheus_fastapi_instrumentator as pfi; assert t.__version__ == '5.13.1' and pfi.__version__ == '8.1.0'" >/dev/null 2>&1; then
  progress starting_vllm "installing scorer wheels (vllm 0.19.1, swegemma 0.2.7)"
  python3 -m pip install -q -U kagglehub
  # tail: on Colab kagglehub prints "Using Colab cache ..." to stdout before the path.
  WH="$(python3 -c 'import kagglehub; print(kagglehub.dataset_download("metric/gemma-4-developer-agent-wheelhouse"))' | tail -n 1)"
  [[ -d "$WH" ]] || { echo "bad wheelhouse path: $WH"; exit 1; }
  echo "WHEELHOUSE $WH"
  if ! python3 -m pip install --find-links "$WH" \
      "vllm==0.19.1" "swegemma==0.2.7" "adk-submission==0.2.11" "google-adk==1.36.1" \
      "transformers==5.13.1" "tokenizers==0.22.2" \
      "prometheus-fastapi-instrumentator==8.1.0"; then
    echo "WARNING: pinned vllm 0.19.1 failed to install; falling back to latest vllm (differs from Kaggle)"
    python3 -m pip install -U vllm
    python3 -m pip install --find-links "$WH" "swegemma==0.2.7" "adk-submission==0.2.11" "google-adk==1.36.1"
  fi
  python3 -m pip install -q --force-reinstall 'protobuf==6.33.6' 'mcp>=2,<3'
  python3 -m pip install -q pytest-httpbin httpbin
  apt-get update -qq && apt-get install -y -qq python3.13-venv || true
  python3 -m pip uninstall -y torchaudio >/dev/null 2>&1 || true
fi

if [[ -z "${GEMMA_WEIGHTS:-}" && -f /content/gemma_weights.txt ]]; then
  export GEMMA_WEIGHTS="$(cat /content/gemma_weights.txt)"
fi
progress starting_vllm "downloading weights / starting vLLM"
trap - ERR
set +e
python3 /content/colab_run_eval.py
code=$?
set -e
if [[ "$code" -ne 0 ]]; then
  echo "EVAL_EXIT $code"
  exit "$code"
fi
echo EVAL_DONE
