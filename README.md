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

The 31B model stays on the Colab VM. This Mac only downloads `/content/results/progress.json`. The ~900MB task slice is uploaded once; `python scripts/colab_start_full.py` rsyncs later agent changes only.

```bash
python scripts/colab_ui.py
```

Open `http://127.0.0.1:8765` for the live line, the task table, and past runs under `experiments/scores/`. The same line in a terminal:

```bash
python scripts/colab_follow.py
```

`colab --auth=adc status -s gemma-eval` shows whether the session is IDLE or BUSY. `colab --auth=adc log -s gemma-eval -n 30` shows recent kernel events when the progress file is missing. vLLM port 8000 is inside the VM and is not how you watch the run. Details: [docs/colab_inference.md](docs/colab_inference.md).
