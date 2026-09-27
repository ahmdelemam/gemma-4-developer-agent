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

Put a Kaggle API token at `.kaggle/kaggle.json` (gitignored) after accepting the competition rules, then:

```bash
bash scripts/download_kaggle_data.sh
python src/analysis/inventory.py
```

Pack a submission:

```bash
bash scripts/pack_submission.sh
```

## Watch a Colab eval

The 31B model stays on the Colab VM. This machine only mirrors `/content/results/progress.json` and `/content/results/bootstrap.log`. The task slice is uploaded once; `python scripts/colab_start_full.py` rsyncs later agent changes only.

Start the local score page (it does not allocate a GPU):

```bash
python scripts/colab_ui.py
```

Open http://127.0.0.1:8765. The page shows the score, a chart of past runs, the current phase, the task table, and the live log. Copies are kept in `experiments/scores/latest/progress.json` and `experiments/scores/latest/bootstrap.log`. If the Colab disk disappears, the page keeps those files instead of replacing the view with a download error.

<img width="896" height="1085" alt="Screenshot 2026-09-26 at 20 38 12" src="https://github.com/user-attachments/assets/843575a0-4812-4b60-a53b-addf15050739" />

The same progress line in a terminal:

```bash
python scripts/colab_follow.py
```

Details: [docs/colab_inference.md](docs/colab_inference.md).
