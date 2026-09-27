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

`scripts/colab_run_eval.py` writes `/content/results/progress.json` when vLLM starts, before and after each task, and when the run finishes or errors. Phases are `starting_vllm`, `task`, `done`, and `error`. The bootstrap script writes `/content/results/bootstrap.log`.

Start the local page and leave it running. It does not create a Colab session or allocate a GPU:

```bash
python scripts/colab_ui.py
```

Open http://127.0.0.1:8765. `scripts/colab_ui.py` serves `scripts/colab_status.html` and polls `src/eval/colab_progress.py`, which downloads the two remote files into:

- `experiments/scores/latest/progress.json`
- `experiments/scores/latest/bootstrap.log`

The page reads those local files. A missing remote file does not erase them. A finished or failed run is also copied to `experiments/scores/<timestamp>/`.

What you see:

- **Score.** Resolved tasks over the slice, as a percent. The chart marks the 2/7 gate.
- **Current status.** Phase, task index, the progress message, and the latest log line. A real failure (checksum mismatch, traceback, `EVAL_ERROR`) is shown in full.
- **Live log.** The tail of `experiments/scores/latest/bootstrap.log`, with download-bar spam collapsed to the latest line.
- **This run.** Per-task resolved, tool calls, and patch length. Until the current install scores a task, the table shows the last finished run instead of an empty list.
- **Past runs.** Each archived score, resolution, phase, and error message.
- **Session line.** `gemma-eval` hardware, IDLE or BUSY, and the compute-unit balance from `colab status` and `colab usage`.

The same one-line progress in a terminal:

```bash
python scripts/colab_follow.py          # until phase is done
python scripts/colab_follow.py --once   # one poll
```

A task line looks like `task 2/7 requests_7505 resolved_so_far=1`. The seven-task gate is at least 2 resolved.

If the page says the VM no longer has `/content/results`, the session disk was replaced. Check it with:

```bash
colab --auth=adc status -s gemma-eval
colab --auth=adc log -s gemma-eval -n 30
```

`colab exec` times out after 30 seconds, so a long eval has to be started in the background on the VM. The page does not attach to vLLM.

## What this is not

vLLM in `scripts/colab_run_eval.py` binds `127.0.0.1:8000` on the VM. That address is not reachable from this Mac, and a chat completion is not the contest score. The score is the `RESOLUTION a/b` line in the progress file after `swegemma` fail-to-pass. Do not point a local client at port 8000 to watch the run.
