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
