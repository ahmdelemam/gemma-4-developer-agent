# Colab inference and local progress

`gemma-4-31b-it-qat-w4a16-ct` runs on a Colab GPU. This Mac does not load the weights. A single L4 (22GB) OOMs this 31B QAT model in vLLM; use the existing A100 session `gemma-eval`.

## Auth

```bash
python scripts/colab_auth_status.py
```

If that prints `COLAB_AUTH=needed`, mint Application Default Credentials in a local terminal (browser login), using this repo's Cloud SDK:

```bash
export PATH="$PWD/vendor/google-cloud-sdk/bin:$PATH"
gcloud auth application-default login --scopes=openid,https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/colaboratory
```

Do not run `colab new` when `gemma-eval` is already listed. A new session spends compute units.

## Sync only what changed

The seven-task dataset (~900MB of snapshots, graphs, embeddings, and wheels) stays on the VM after the first upload. Later evals use `rsync` over `colab ssh` and send only the agent tree and the two runner scripts:

```bash
python scripts/colab_start_full.py
```

If `colab_run_eval.py` is already running, that command syncs the agent and does not start a second eval. The Colab editor extension attaches a notebook to this same VM. It is not the path for the dataset; the kernel API has been returning HTTP 404, so file sync stays on the CLI SSH tunnel.

## Watch the run

`scripts/colab_run_eval.py` writes `/content/results/progress.json` and flushes it when vLLM starts, before and after each task, and when the run finishes or errors. Phases are `starting_vllm`, `task`, `done`, and `error`.

Leave one of these running while the eval is in progress:

```bash
python scripts/colab_ui.py
python scripts/colab_follow.py
```

The page is `http://127.0.0.1:8765`. Both commands run `colab --auth=adc download -s gemma-eval /content/results/progress.json` every few seconds and store the file in `experiments/scores/latest/`. The page also shows `colab status`, `colab sessions`, and `colab usage`: hardware, IDLE or BUSY, compute-unit balance, and the other live assignments. A finished run is copied to `experiments/scores/<timestamp>/` and listed on the page as `RESOLUTION a/b`.

A task line looks like `task 2/7 requests_7505 resolved_so_far=1`. The contest gate for a seven-task slice is at least 2 resolved. A one-task smoke (`httpx_3672`) only reports that task.

If the download fails because the file is not there yet:

```bash
colab --auth=adc status -s gemma-eval
colab --auth=adc log -s gemma-eval -n 30
```

`colab exec` times out after 30 seconds, so a long eval has to be started in the background on the VM (`colab ssh`, or `colab run --keep` with a long `--timeout`). The page only downloads the progress file.

## What this is not

vLLM in `scripts/colab_run_eval.py` binds `127.0.0.1:8000` on the VM. That address is not reachable from this Mac, and a chat completion is not the contest score. The score is the `RESOLUTION a/b` line in the progress file after `swegemma` fail-to-pass. Do not point a local client at port 8000 to watch the run.
