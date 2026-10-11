# Rules for coding agents in this repo

## Scripts: Python only, one script per job

- **Write every script in Python. Do not add `.sh`, `.bash`, `.zsh` or other shell script files.**
  Shell commands inside Python (`subprocess.run([...])`) are fine.
- **Reuse and extend the existing scripts; do not create new ones for a one-off need.**
  Add a subcommand or a function to the script that already owns that job.
- A throwaway helper you need mid-task goes in a temp directory outside the repo and is deleted
  when you are done. It is never committed.
- Adding a new file under `scripts/` needs a clear, lasting job that none of the files below cover.
  Update this table and the README "Scripts" table in the same change.

| Script | Job |
|---|---|
| `scripts/colab.py` | Colab eval CLI: `launch`, `follow`, `pull`, `auth` |
| `scripts/run_eval.py` | Runs on the Colab VM: setup (task data + pinned wheels), then the eval |
| `scripts/ui/server.py` (+ `dashboard.html`) | Local eval dashboard: live Colab status, scores and run debugging |
| `scripts/submission.py` | `pack` and `submit` the agent |
| `scripts/modal.py` | Modal SWE-Gym self-distillation CLI: `setup`, `launch`, `status`, `follow`, `logs`, `stop`, `pull`, `tasks`, `unify`, `export` (code in `src/distill/`) |
| `scripts/train.py` | Modal RFT LoRA training CLI: `setup`, `launch`, `logs`, `stop`, `pull` (code in `src/train/`) |

Library code shared by these scripts lives in `src/` (for example `src/eval/`, `src/distill/`, `src/train/`), not in `scripts/`.

Claude Code skills keep their own Python helpers in `.claude/skills/<skill>/scripts/`
(`analyze-run/scripts/digest.py`: eval-run digests for failure analysis).

## Other rules

- `agent/` is the exact submission tree; only files that `agent/agent.yaml` references are packed.
- Never commit competition data (`data/`), `.env`, or credentials.
- Eval runs (`experiments/runs/`) and score snapshots (`experiments/scores/`) are committed so both
  of us can compare runs; local analysis reports (`experiments/analysis/`) are not.
