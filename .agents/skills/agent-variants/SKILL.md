---
name: agent-variants
description: >-
  Manages agent variant configurations for the Gemma 4 competition. Use this
  skill when the user asks to create, compare, switch, or list agent variants,
  or when discussing different prompt/config strategies.
---

# Agent Variants

Manage different configurations (prompt, sampling, eval settings) for the SWE agent.

## Variant Directory Structure

Each variant lives under `agent/variants/<name>/` with these files:

```
agent/variants/<name>/
├── agent.yaml            # Model, tools, description, agent_tool references
├── eval_config.yaml      # Timeouts, tool call limits, turn limits
├── configs/
│   └── sampling.yaml     # Temperature, thinking_budget, etc.
├── prompts/
│   ├── system.md         # Root system prompt / workflow instructions
│   └── analyzer.md       # (Optional) Sub-agent prompt
└── sub_agents/           # (Optional) Sub-agent configurations
    └── code_analyzer.yaml
```

## Current Variants

### v2_hierarchical_graph_localizer

- **Description**: Hierarchical agent with read-only `code_analyzer` sub-agent (`skip_summarization: true`). Solves localization via AST embeddings (`search_similar_code`) and code graphs (`get_code_neighbors`, `get_code_subgraph`).
- **Tools**: 8 on root + 1 `agent_tool` (`code_analyzer.yaml`), 5 on sub-agent. `write_file` omitted.
- **Thinking**: budget=2048, include_thoughts=false
- **Eval**: timeout=300s, 40 tool calls, 6 min, 45 turns
- **Prompt**: Multi-step localization protocol (Issue Analysis → Semantic Search → Graph Neighborhood → Targeted Slices) + robust verbatim `edit_file` & post-edit verification (`py_compile` + targeted pytest).

### Root (v1) — Current Production

- **Description**: Single-loop SWE agent (v1). Grep-first, small edits, verify, submit.
- **Tools**: 8 (write_file omitted to avoid patch pollution)
- **Thinking**: No explicit budget
- **Eval**: timeout=120s, 40 tool calls, 6 min, 60 turns
- **Prompt**: 53 lines — compact, phase-tagged workflow (LOCATE → REPRO → FIX → VERIFY → SUBMIT)

### v0_baseline

- **Description**: Minimal grep-then-edit agent. No LoRA, no sub-agents, no skills.
- **Tools**: 9 (includes write_file and all graph tools)
- **Thinking**: budget=2048
- **Eval**: timeout=300s, 40 tool calls, 5 min, 45 turns
- **Prompt**: 61 lines — detailed workflow with explicit rules sections

### garlic

- **Description**: Garlic-strict grep-then-edit
- **Tools**: 5 (no graph tools, no write_file)
- **Thinking**: budget=4096
- **Eval**: timeout=300s, 32 tool calls, 5 min, 40 turns
- **Prompt**: 20 lines — ultra-minimal

## Creating a New Variant

1. Copy an existing variant as a starting point:

   ```bash
   cp -r agent/variants/v0_baseline agent/variants/<new_name>
   ```

2. Edit the 4 files to adjust your strategy:
   - `agent.yaml` — change tool set, description
   - `configs/sampling.yaml` — tune temperature, thinking_budget
   - `eval_config.yaml` — adjust time/tool limits
   - `prompts/system.md` — write new system prompt

3. To evaluate the variant, copy its files to the agent root (see the `kaggle-submission` skill)

## Comparing Variants

Key differences to experiment with:

| Dimension         | Trade-off                                         |
| ----------------- | ------------------------------------------------- |
| `thinking_budget` | Higher = better reasoning, but slower per turn    |
| Tool count        | Fewer tools = more focused, but less capable      |
| `timeout_seconds` | Higher = more time per task, fewer tasks in 12h   |
| `max_turns`       | Higher = more attempts, but risks loops           |
| Prompt length     | Shorter = faster per turn, longer = more guidance |

## Submission History

| Date       | Variant     | Score   | Notes                           |
| ---------- | ----------- | ------- | ------------------------------- |
| 2026-09-27 | v0_baseline | Pending | thinking_budget=2048, 5 min     |
| 2026-09-26 | v1 (root)   | 0.06    | Declarative prompt, 4096 tokens |
| 2026-09-25 | garlic      | 0.00    | Graph-first, thoughts off       |
