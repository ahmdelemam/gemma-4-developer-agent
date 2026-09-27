# Colab inference and local progress

`gemma-4-31b-it-qat-w4a16-ct` runs on a Colab GPU. This Mac does not load the weights. A single L4 (22GB) OOMs this 31B QAT model in vLLM; use the existing A100 session `gemma-eval`.

## Auth

```bash
python scripts/colab.py auth
```

If that says you are not logged in, mint Application Default Credentials in a local terminal (browser login), using this repo's Cloud SDK:

```bash
export PATH="$PWD/vendor/google-cloud-sdk/bin:$PATH"
gcloud auth application-default login --scopes=openid,https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/colaboratory
```

Do not run `colab new` when `gemma-eval` is already listed. A new session spends compute units.

## Launch a run

```bash
python scripts/colab.py launch --run-id v1_dev30 --desc "v1 prompt" --agent agent --tasks experiments/dev30.txt [--data kaggle|drive] [--new]
```

`launch` uses only `colab upload` and `colab exec` (no ssh/rsync, so it also works on Windows). It uploads the agent, `scripts/run_eval.py` and a `run.env`, then starts `python3 run_eval.py` in the background. On the VM, `run_eval.py` first sets up (stages the task data, installs the pinned wheels), then runs the eval in a fresh interpreter. It refuses to start while an eval is running. `--tasks` takes a file, a comma list, or `ALL`.

- `--data kaggle` (default): the VM downloads only the selected tasks' files from the competition with the Kaggle API and skips files it already has. The small task wheels go up from `data/wheels` in one archive. Needs the competition data locally in `data/` (for file sizes and wheels).
- `--data drive`: reads the data from Google Drive; run `colab drivemount -s gemma-eval` first.

Setup pins vllm 0.19.1, transformers 5.13.1, tokenizers 0.22.2 and prometheus-fastapi-instrumentator 8.1.0 from the Kaggle wheelhouse; a fresh Colab image ships newer versions that break vLLM 0.19.1.

## Watch the run

`scripts/run_eval.py` writes `/content/results/progress.json` when vLLM starts, before and after each task, and when the run finishes or errors. Phases are `starting_vllm`, `task`, `done`, and `error`. Its whole output (setup and eval) goes to `/content/results/bootstrap.log`.

Start the local page and leave it running. It does not create a Colab session or allocate a GPU:

```bash
python scripts/ui/server.py
```

Open http://127.0.0.1:8765. `scripts/ui/server.py` serves the dashboard `scripts/ui/dashboard.html` (also at `/debug`) and polls `src/eval/colab_progress.py`, which downloads the two remote files into:

- `experiments/scores/latest/progress.json`
- `experiments/scores/latest/bootstrap.log`

The page reads those local files. A missing remote file does not erase them. A finished or failed run is also copied to `experiments/scores/<timestamp>/`.

What you see (hover the small ? icon next to any label, column header or tab for a hint on what it means and why it matters):

- **Live strip** (top of every tab). Live score, phase, gate, run time, last download and the Colab session line. It turns red on an error.
- **Live tab.** The sections below.
- **Score.** Resolved tasks over the slice, as a percent. The chart marks the 2/7 gate.
- **Current status.** Phase, task index, the progress message, and the latest log line. A real failure (checksum mismatch, traceback, `EVAL_ERROR`) is shown in full.
- **Live log.** The tail of `experiments/scores/latest/bootstrap.log`, with download-bar spam collapsed to the latest line.
- **This run.** Per-task resolved, tool calls, and patch length. Until the current install scores a task, the table shows the last finished run instead of an empty list.
- **Past runs.** Each archived score, resolution, phase, and error message.
- **Session line.** `gemma-eval` hardware, IDLE or BUSY, and the compute-unit balance from `colab status` and `colab usage`.
- **Tasks, Diagnostics, Config, Compare tabs.** Per-task traces and run-level debugging of the synced runs in `experiments/runs/`.
- **Charts.** Diagnostics: budget use per task (tool calls vs wall time against the caps) and outcome by repo. Task detail: prompt tokens per model call and the tool calls in order (errors, compactions, nudges); click a mark to open it.

The same one-line progress in a terminal:

```bash
python scripts/colab.py follow          # until phase is done, then saves /content/results locally
python scripts/colab.py follow --once   # one poll
python scripts/colab.py pull            # save /content/results to experiments/runs/<run_id>/ now
```

A task line looks like `task 2/7 requests_7505 resolved_so_far=1`. The seven-task gate is at least 2 resolved.

If the page says the VM no longer has `/content/results`, the session disk was replaced. Check it with:

```bash
colab --auth=adc status -s gemma-eval
colab --auth=adc log -s gemma-eval -n 30
```

`colab exec` times out after 30 seconds, so a long eval has to be started in the background on the VM. The page does not attach to vLLM.

## What this is not

vLLM in `scripts/run_eval.py` binds `127.0.0.1:8000` on the VM. That address is not reachable from this Mac, and a chat completion is not the contest score. The score is the `RESOLUTION a/b` line in the progress file after `swegemma` fail-to-pass. Do not point a local client at port 8000 to watch the run.
