---
name: colab-eval
description: >-
  Manages Colab-based evaluation of the SWE agent. Use this skill when the user
  wants to launch, monitor, or pull results from a Colab evaluation run, or
  troubleshoot eval issues.
---

# Colab Evaluation

Run the SWE agent on competition tasks using Google Colab with GPU acceleration.

## Prerequisites

- Google Cloud ADC credentials configured (see `.env` `ADC_PATH`)
- Colab access with GPU quota (`COLAB_GPU=L4` in `.env`)
- Competition data downloaded to `data/`

## CLI Commands

All commands go through `scripts/colab.py`:

### Authenticate

```bash
python3 scripts/colab.py auth
```

Sets up Colab authentication via Google Cloud ADC.

### Launch an Evaluation

```bash
python3 scripts/colab.py launch --tasks httpx_3672,requests_7505 --agent agent
```

- `--tasks`: Comma-separated task IDs, or `ALL` for the full eval set
- `--agent`: Path to agent directory (default: `agent`)
- The launcher uploads agent files (excluding `variants/`) and task data to Colab

### Follow a Running Evaluation

```bash
python3 scripts/colab.py follow
```

Streams live logs from the running Colab notebook.

### Pull Results

```bash
python3 scripts/colab.py pull
```

Downloads evaluation results to `experiments/`.

## How It Works

1. `colab.py launch` uploads agent files and pinned wheels to the Colab VM
2. `run_eval.py` runs on the Colab VM: sets up task data, then runs the eval
3. Each task runs in a Docker sandbox (`swebench-sandbox:latest`)
4. Results are scored and stored in `experiments/scores/`

## Key Settings (from `.env`)

| Setting                 | Default | Description                  |
| ----------------------- | ------- | ---------------------------- |
| `COLAB_GPU`             | L4      | GPU type to request          |
| `EVAL_MAX_TIME_MINUTES` | 5       | Per-task time limit          |
| `TIMEOUT_SECONDS`       | 300     | Per-task timeout             |
| `MAX_TOOL_CALLS`        | 32      | Max tool calls per task      |
| `EVAL_TASK_IDS`         | 7 tasks | Default tasks for quick eval |

## Viewing Results

### Local Score Page

```bash
python3 scripts/ui/server.py
```

Opens a local web UI showing scores and pass/fail per task.

### Debug Mode

```bash
python3 scripts/ui/server.py --debug
```

Shows detailed run logs, tool call traces, and diffs in the browser.

## Tips

- Run a small eval (10 tasks) first to verify changes before a full run
- Compare variant results side-by-side using the score page
- Check `experiments/runs/` for raw run logs if the UI doesn't show enough detail
- Analyze run using `.agents/skills/analyze-run/SKILL.md`
