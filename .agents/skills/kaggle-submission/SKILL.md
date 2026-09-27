---
name: kaggle-submission
description: >-
  Handles packing and submitting the SWE agent to the Gemma 4 Developer Agent
  Kaggle competition. Use this skill when the user asks to pack, submit, or
  upload the agent to Kaggle, or when they mention Kaggle submission workflow.
---

# Kaggle Submission

Pack and submit the agent to the [Gemma 4 Developer Agent](https://www.kaggle.com/competitions/gemma-4-developer-agent) competition.

## Prerequisites

- Kaggle API credentials configured in `.env` (`KAGGLE_USERNAME`, `KAGGLE_KEY` or `KAGGLE_API_TOKEN`)
- `SUBMIT_APPROVED=true` in `.env` (safety guard)
- `adk_submission` installed in `.venv` (for compile checks)
- At most 1 submission per UTC day

## What Gets Packed

Only these 4 files from `agent/` are packed into `submissions/submission.zip`:

```
agent.yaml
eval_config.yaml
configs/sampling.yaml
prompts/system.md
```

> [!IMPORTANT]
> Skills, sub_agents, and the `variants/` directory are **not** included in the submission zip.
> The `agent.yaml` uses `!include` to reference `prompts/system.md` and `configs/sampling.yaml`.

## Commands

### Pack (dry run)

```bash
python3 scripts/submission.py pack
```

This creates `submissions/submission.zip` and runs compile/validation checks.

### Submit to Kaggle

```bash
python3 scripts/submission.py submit "description of this submission"
```

This calls `pack` first, then uploads via the Kaggle API.

## Submitting a Variant

The script has no `--variant` flag. To submit a variant (e.g., `v0_baseline`):

1. **Back up** current root files:

   ```bash
   cp agent/agent.yaml agent/agent.yaml.bak
   cp agent/configs/sampling.yaml agent/configs/sampling.yaml.bak
   cp agent/prompts/system.md agent/prompts/system.md.bak
   cp agent/eval_config.yaml agent/eval_config.yaml.bak
   ```

2. **Copy variant files** over root:

   ```bash
   cp agent/variants/<variant>/agent.yaml agent/agent.yaml
   cp agent/variants/<variant>/configs/sampling.yaml agent/configs/sampling.yaml
   cp agent/variants/<variant>/prompts/system.md agent/prompts/system.md
   cp agent/variants/<variant>/eval_config.yaml agent/eval_config.yaml
   ```

3. **Pack & submit**:

   ```bash
   python3 scripts/submission.py submit "<variant>: description"
   ```

4. **Restore** original files:

   ```bash
   mv agent/agent.yaml.bak agent/agent.yaml
   mv agent/configs/sampling.yaml.bak agent/configs/sampling.yaml
   mv agent/prompts/system.md.bak agent/prompts/system.md
   mv agent/eval_config.yaml.bak agent/eval_config.yaml
   ```

5. **Save a copy** of the submitted zip:
   ```bash
   cp submissions/submission.zip submissions/<variant>.zip
   ```

## Safety Guards

- `SUBMIT_APPROVED=true` must be set in `.env`
- The script records `KAGGLE_LAST_SUBMIT_DATE` in `.env` to prevent double-submissions
- Compile check via `src/eval/compile_check.py` and `src/eval/validate_bundle.py` must pass

## Available Variants

| Variant       | Description                           | Thinking Budget | Tools                |
| ------------- | ------------------------------------- | --------------- | -------------------- |
| Root (v1)     | Single-loop SWE agent, compact prompt | None            | 8 (no write_file)    |
| `v0_baseline` | Detailed workflow prompt, all tools   | 2048            | 9 (incl. write_file) |
| `garlic`      | Minimal prompt, strict tool set       | 4096            | 5 (no graph/write)   |

## Checking Submission Status

After submitting, check results at:
https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions
