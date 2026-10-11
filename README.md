# Gemma 4 Developer Agent

Local workspace for [Google - The Gemma 4 Developer Agent Competition](https://www.kaggle.com/competitions/gemma-4-developer-agent).

Experiments, data, and submission sources live here. Heavy 31B training/inference runs on Google Colab (Google AI Pro) via the Colab Cursor extension or `colab` CLI.

## Why this layout

- `agent/` is the exact tree that becomes `submission.zip` (`agent.yaml` must be at the zip root).
- `data/` holds the official 22GB dump (gitignored).
- `src/` is analysis/eval/train code that is **not** uploaded as the agent.
- `notebooks/` are thin Colab entrypoints; training logic stays in `src/train/`.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install kaggle
```

Put a Kaggle API token at `.kaggle/kaggle.json` (gitignored) after accepting the competition rules, download the competition files into `data/` (`tasks.jsonl`, `snapshots/`, `graphs/`, `embeddings/`, `wheels/`), then:

```bash
python src/analysis/inventory.py
```

Pack a submission (runs the host's compile check), or pack and submit (guarded, one per UTC day):

```bash
python scripts/submission.py pack
python scripts/submission.py submit "short note"
```

## Scripts

| Script | What it does |
|---|---|
| `scripts/colab.py` | Colab eval CLI: `launch`, `follow`, `pull`, `auth` |
| `scripts/ui/` | Local eval dashboard: `server.py` serves `dashboard.html` (live Colab status, scores, run debugging) |
| `scripts/run_eval.py` | Runs on the Colab VM: setup (data + pinned wheels), then the eval; uploaded by `colab.py launch` |
| `scripts/submission.py` | Pack `agent/` into `submissions/submission.zip` and submit it |
| `scripts/modal.py` | SWE-Gym self-distillation on Modal: run the agent on SWE-Gym, save every trajectory for SFT |
| `scripts/train.py` | RFT LoRA training on Modal (the fine-tuning notebook as a job): checkpoints and loss curves on a volume, best adapter to HF |

## Watch a Colab eval

The 31B model stays on the Colab VM. Start a run (the VM downloads only the selected tasks' files from Kaggle; add `--new` to create the VM, which spends compute units):

```bash
python scripts/colab.py launch --run-id v1_dev30 --desc "v1 prompt" --agent agent --tasks experiments/dev30.txt
```

Start the local score page (it does not allocate a GPU):

```bash
python scripts/ui/server.py
```

Open http://127.0.0.1:8765. The page shows the score, a chart of past runs, the current phase, the task table, and the live log. Copies are kept in `experiments/scores/latest/progress.json` and `experiments/scores/latest/bootstrap.log`. If the Colab disk disappears, the page keeps those files instead of replacing the view with a download error.

The **Behaviour issues** tab is the fine-tuning audit view: an issue × run heatmap of model behaviours (B1, B2, ...), and for each one what happens, the fine-tuning target, curated examples and every detected occurrence, replayed call by call. The catalog is `experiments/behavior_issues.json` (add an issue or an example there; `calls` are model-call indexes as the analyze-run digest prints them); the detectors are in `src/eval/behavior.py`.

<img width="896" height="1085" alt="Screenshot 2026-09-26 at 20 38 12" src="https://github.com/user-attachments/assets/843575a0-4812-4b60-a53b-addf15050739" />

The same progress line in a terminal (it also saves `/content/results` to `experiments/runs/<run_id>/` when the run ends; `python scripts/colab.py pull` does that by hand before `colab stop`):

```bash
python scripts/colab.py follow
```

Details: [docs/colab_inference.md](docs/colab_inference.md).

## SWE-Gym self-distillation on Modal

`scripts/modal.py` runs the submission agent (the same swegemma loop, tools, nudges and budgets as Kaggle) with the base Gemma 4 31B QAT on [SWE-Gym](https://huggingface.co/datasets/SWE-Gym/SWE-Gym) (2438 tasks, 11 repos) and keeps every trajectory for SFT. One session = one GPU running vLLM plus N parallel agents; each task runs in a Modal Sandbox built from SWE-Gym's prebuilt image, and is resolved when all its FAIL_TO_PASS and PASS_TO_PASS tests pass. Code: `src/distill/`.

- **Hints:** SWE-Gym's `hints_text` is shown to the agent (swegemma adds a `## Hints:` prompt section; `--no-hints` turns it off). Each bundle keeps the exact section, and `export` deletes it from the prompts and flags conversations where the model mentions or quotes the hints.
- **Resumable:** everything lands on the `distilled-data` volume as it finishes (`/<run_id>/tasks/<id>.a<k>.json`, `results.jsonl`, `progress.json`). The session is spawned on Modal, so a laptop disconnect does not stop it; Modal retries a preempted session, and relaunching the same `--run-id` skips what is saved.
- **Gold check first:** each task's reference patch is graded once (cached in `/gold/`); tasks whose own fix fails there get no GPU time.

One account per Modal profile (`modal token set --token-id ... --token-secret ... --profile acc1`), one shard per account:

```bash
python scripts/modal.py tasks --max-files 2 --max-lines 35 --count 1500 --out experiments/swegym_1500.txt
python scripts/modal.py --profile acc1 setup
python scripts/modal.py --profile acc1 launch --run-id sg_cal --limit 20 --attempts 2 --gpu B200
python scripts/modal.py --profile acc1 launch --run-id sg_a1 --tasks experiments/swegym_1500.txt --shard 1-4/31 --attempts 3 --gpu B200 --time-minutes 12 --budget-usd 27
python scripts/modal.py --profile acc1 follow --run-id sg_a1
python scripts/modal.py --profile acc1 pull --run-id sg_a1 --gold
python scripts/modal.py unify
python scripts/modal.py export data/distilled_dataset --rft --max-per-task 3 --out data/distilled_dataset/rft.jsonl
```

Use the 20-task calibration run to read the real attempts/hour and $/attempt from `status` before spending a whole account. Accounts with different budgets take different numbers of slices (`--shard 1-4/27`, `--shard 25-27/27`); attempts run round by round, so an account that hits `--budget-usd` has given every task its first attempts, and relaunching the same command (for example when the monthly credits renew) continues from there. On 2026-10-02 calibration a B200 at 48 agents was the cheapest per attempt (~$0.04, H100 ~$0.05). `pull` saves to `data/distilled_data/<run_id>/` (gitignored); its bundles use the `experiments/runs/` format, so the dashboard and the analyze-run skill read them.

- **vLLM hangs:** vLLM 0.19.1 sometimes stops generating under this load without an error. A watchdog notices the stalled token counter, records the hang window (`vllm_hangs.jsonl`) and exits; Modal retries the session, and attempts that overlapped the hang are re-run. If hangs repeat within minutes of each restart, stop the account (`stop`, then `modal app stop gemma-distill`) rather than letting it burn its budget.

After pulling (or while `follow` runs), `python scripts/modal.py unify` cleans and merges every `sg_a<N>` run into `data/distilled_dataset/` (drops stale and duplicate attempts, attempts that ran during a vLLM hang and tasks whose reference patch fails; precomputes analysis, behaviour hits, thinking tokens and the estimated Kaggle minutes; it only reads `data/distilled_data/`). Each solved attempt gets `rft_reject` (why it is not RFT data, with `rft_evidence`: the model call and text where each reason fires), `rft_tier` (A = submitted, B = solved but cut off by our wall clock) and `rft_rank` (best first per task); `export --rft --max-per-task 3` writes the training file from that, with the hints removed and the time allowance set to 6 minutes.

The dashboard (`python scripts/ui/server.py`) reads that folder in two tabs: **Distilled data** (filters, presets, the attempts table, the audit view with the exact training conversations, and "why solved attempts are not RFT candidates": click a reason to see every attempt it rejects and where) and **Distilled behaviour** (behaviour detectors per repo, resolved vs failed lift). **Rebuild + reload** runs `unify` first.

### Get the distilled data

The first distillation (2026-10-02, 8 Modal accounts, B200, `experiments/swegym_1500.txt`, 3 attempts per task, hints shown) is attached to the [`distilled-data-2026-10-03`](https://github.com/ahmdelemam/gemma-4-developer-agent/releases/tag/distilled-data-2026-10-03) release instead of the repo (`data/` stays out of git): `data/distilled_data/` with the 8 runs (`sg_a1`..`sg_a8`: bundles, ledgers, vLLM logs) and `gold/` (the reference-patch checks `unify` needs).

```bash
gh release download distilled-data-2026-10-03 -p "distilled_data_*.tar.gz" -D data
tar -xzf data/distilled_data_2026-10-03.tar.gz -C data
python scripts/modal.py unify
```

After `unify`: 3,497 attempts on 1,407 tasks, 581 solved (337 tasks solved at least once), 341 RFT candidates on 216 tasks (148 tier A) = 889 training conversations with `export --rft --max-per-task 3`.
