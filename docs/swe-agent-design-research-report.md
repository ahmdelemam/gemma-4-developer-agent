# SWE Agent Design Research Report
### Simple-but-strong SWE agent for `gemma-4-31b-it-qat-w4a16-ct` (32K ctx) in declarative Google ADK — Kaggle `gemma-4-developer-agent`

*Prepared 26 Sep 2026. Evidence tags: **S** = Strong (ablation/benchmark), **M** = Moderate (several independent reports), **A** = Anecdotal. Scope tags: **F** = frontier models, **O** = open 7–70B, **G** = Gemma specifically. "Inference" marks conclusions I derived from the harness spec but did not test — verify locally before relying on them.*

---

## 1. Executive summary

### Ten findings that matter most

1. **Simple single-loop scaffolds are the strongest baseline.** mini-SWE-agent (bash only, linear history, no tool-calling API) is used as the official "LM-only" baseline on SWE-bench Verified and scores >74% with frontier models. Anthropic's 49% Claude 3.5 Sonnet agent was just a short prompt + bash + str_replace editor. There is no evidence that deep agent hierarchies help a 31B model; a large controlled study found tool-heavy tasks incur multi-agent overhead and sequential tasks can lose up to 70% vs. a single agent. **(S, F/O)**
2. **The interface still matters for weaker models.** SWE-agent's ACI ablations (GPT-4-Turbo, Lite): shell-only 11.0% → full ACI 18.0%; removing the editor 10.3%; editor without lint 15.0%; 100-line viewer 18.0% vs 30-line 14.3% vs full file 12.7%; summarized search 18.0% vs iterative 12.0%; last-5-observations history 18.0% vs full history 15.0%. These gains were measured on a model roughly at our capability tier, so they transfer better than frontier-only findings. **(S, F-2024 ≈ today's 30B)**
3. **Localization is the dominant failure, and file-level errors are the costliest.** In an Agentless counterfactual, wrong file/element/line explained 13%/53%/84% of failures, and fixing the file had the largest per-case impact. BM25 over the issue text alone gets ~44% top-1 / ~60% top-4 / ~88% top-30 file recall — good as a candidate generator, not as a final answer. **(S, O/F)**
4. **Context management: simple observation masking ≈ LLM summarization at half the cost.** Keep the last few raw observations, elide older ones. ADK's built-in compaction is an LLM summarizer run by the same 31B model — so design so that nothing critical lives *only* in old tool outputs. Put the issue text in the (never-compacted) system instruction via `{problem_description}`. **(S, F/O)**
5. **Overthinking hurts agents.** Across 4,018 SWE-bench trajectories, more internal reasoning relative to environment interaction correlated with lower resolve rates; picking the lower-overthinking run gained ~30% relative while cutting cost 43%. With 32K total context, cap thinking (≈1–2K tokens/turn) and prompt "decide, then act". **(S, F/O)**
6. **Verification by existing tests + reproduction is the best cheap signal.** In Agentless, majority voting alone 77 fixes → +regression tests 81 → +generated reproduction tests 96 (Lite). Lint-on-edit added +3 pts in SWE-agent. A deterministic "patch checker" skill is the cheapest, safest win for us. **(S, F)**
7. **Test-time compute helps a lot but plateaus and needs isolated workspaces.** 32B agents gain ~+12–17 pts from best-of-16/26 with verifiers (R2E-Gym 34.4→51.0%; DeepSWE 42.2→59%); execution-only or verifier-only selection saturates ~42–43%. **Our harness gives one shared `/workspace` per task and `edit_file` cannot touch `/tmp`, so parallel candidate patches are not natively feasible** — treat best-of-N as a v3 experiment at most. **(S, O)**
8. **Edit format: search/replace with small unique anchors.** String-replace was the most reliable edit mode for Anthropic; diff formats fail more to apply on weaker models; whole-file is stable but blows the output budget. Our fixed `edit_file` (3-tier fuzzy matching) is the right primitive — enforce small `old_string`s (3–15 lines) and ≤40 changed lines per call to avoid mid-tool-call truncation. **(M, F/O)**
9. **Several harness details silently destroy scores** (from the organizers' harness spec): `write_file`/`read_file` strip leading `/` and resolve under `/workspace`, so `write_file("/tmp/repro.py")` creates `/workspace/tmp/repro.py` and pollutes the patch; `git commit` would empty `git diff HEAD`; skill scripts may only be `.py` (no `.sh`); `skip_summarization: true` on an AgentTool can end the parent's turn (ADK issue #3881). **(Harness spec, G)**
10. **Big variance, so iterate with seeds.** 32B agents show Pass@1 34–42% vs Pass@16–26 of 64–71%. A 50-task dev subset with ≥3 seeds and paired comparison is the minimum to detect a +3–5 pt change. Gemma 4 31B reportedly scores 52.0% on SWE-bench Verified in its best published setup — likely with more context than our 32K 4-bit setting, so treat that as a ceiling, not an expectation. **(S, O/G)**

### Recommended architecture (one paragraph)

Build **v1 as a single `LlmAgent` root** running the native ADK tool loop (ReAct), with **5 built-in tools** (`run_command`, `read_file`, `edit_file`, `get_status`, `submit_patch` — *not* `write_file`, not the graph tools initially) and **one in-sandbox skill package ("swe-kit")** of small Python scripts: `find_code` (BM25+identifier ranking), `outline`/`show` (AST skeleton and symbol view), `find_tests`, `run_tests` (concise pytest summary with baseline comparison), and `check_patch` (diff sanity + `py_compile` + forbidden-file/scratch detection). A **short, strict system prompt** (~900 tokens) embeds `{problem_description}`, a 5-phase checklist (LOCATE → REPRO → FIX → VERIFY → SUBMIT), hard rules, and budget discipline using `get_status`. Sampling: `thinking_budget ≈ 2048`, `max_output_tokens ≈ 8192`, moderate temperature. **v2** keeps the same root but adds **one read-only `localizer` AgentTool** (context isolation for exploration) and optionally a **`reviewer` AgentTool** (centralized verification), each returning ≤15-line reports; both are adopted only if they win an ablation. Avoid `SequentialAgent`/`LoopAgent` at the root until you have verified how the harness's "continue" nudges and `submit_patch` termination interact with workflow agents (Section 5).

---

## 2. Evidence tables

### 2.1 Architecture

| Practice | What it is | Measured effect | Scope | Evidence | Fit for us | Sources |
|---|---|---|---|---|---|---|
| Minimal single-loop ReAct (mini-SWE-agent) | One LLM, bash only, linear history, independent subprocess per action | >74% SWE-bench Verified with frontier LMs; used as official LM-comparison baseline | F | S | **High** — maps 1:1 to one `LlmAgent`; linear history = clean SFT data | [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent), [swebench.com/verified](https://www.swebench.com/verified.html) |
| Minimal prompt + 2 general tools (Anthropic) | Short suggested-steps prompt, bash + str_replace editor | 49% Verified (Claude 3.5 Sonnet, Jan 2025) | F | S | **High** — our fixed tools are nearly identical | [Anthropic SWE-bench post](https://www.anthropic.com/engineering/swe-bench-sonnet) |
| Custom ACI (SWE-agent) | Summarized search, 100-line windowed viewer, lint-guarded editor, history collapse | Lite 11.0% (shell) → 18.0% (ACI), +64% relative | F (2024-era) | S | **High** — we reproduce via skills + prompt | [SWE-agent paper](https://arxiv.org/abs/2405.15793), [ablation digest](https://github.com/jjakimoto/research-issues/issues/1593) |
| Fixed pipeline (Agentless) | Hierarchical localize → sample patches → regression + repro test selection | 32.0% Lite at $0.70/issue; 4 location samples vs 1: 80→96 fixes | F | S | **Med** — phases are useful as *prompt checklist*; full sampling pipeline needs isolated workspaces | [Agentless](https://arxiv.org/abs/2407.01489), [ACM version](https://dl.acm.org/doi/full/10.1145/3715754) |
| Trained 32B agents in simple scaffolds | SWE-agent / OpenHands / R2E scaffolds + SFT/RL | SWE-agent-LM-32B 40.2%; OpenHands-LM 37.2%; R2E-Gym 34.4%; OpenSWE-32B 62.4% Verified | O | S | **High (future)** — shows 32B + simple scaffold + fine-tuning is the winning recipe | [daVinci-Env/OpenSWE table](https://arxiv.org/pdf/2603.13023), [OpenSWE](https://huggingface.co/datasets/GAIR/OpenSWE) |
| Multi-agent vs single agent | Controlled 260-config study, 5 architectures | −70% (sequential planning) to +80.8% (decomposable tasks); tool-heavy tasks incur overhead; centralized verification limits error propagation | F | S | **Low for deep hierarchies; Med for one isolated sub-call + central verifier** | [Towards a Science of Scaling Agent Systems](https://arxiv.org/abs/2512.08296) |
| "Single agent + isolated sub-calls" | One long-lived context; delegate bounded sub-tasks | Practitioner consensus (Cognition "Don't build multi-agents" vs Anthropic multi-agent research at 10–15× tokens) | F | A/M | **Med** — our v2 localizer AgentTool | [Toolhalla summary](https://toolhalla.ai/blog/single-agent-vs-multi-agent-2026) |
| Gemma 4 31B baseline capability | Best published agentic score | 52.0% Verified, 35.7% Pro, 42.9% Terminal-Bench 2.0 (as reported by Qwen team) | G | M | Sets a realistic ceiling; our 32K/4-bit setup will be lower | [Laguna XS.2 card](https://huggingface.co/poolside/Laguna-XS.2), [Ornith-1](https://github.com/ornith-ai/Ornith-1) |

### 2.2 Workflow steps

| Practice | What it is | Measured effect | Scope | Evidence | Fit | Sources |
|---|---|---|---|---|---|---|
| Hierarchical localization (file → element → line) | Narrow in stages using skeletons | Failure attribution: wrong file 13%, element 53%, line 84%; fixing file has largest per-case impact; function-level oracle best but task dependent | F/O | S | **High** — `find_code` → `outline` → `show` | [RGFL](https://arxiv.org/html/2601.18044), [placebo study refs](https://arxiv.org/html/2609.00854v1) |
| BM25 file retrieval | Issue text as query over files | Recall@1 43.6%, @4 59.7%, @30 87.7% (precision 3.4% at 30) | O | S | **High as candidate generator**; must be followed by model judgement | [SWE-Tester table](https://arxiv.org/pdf/2601.13713), [SWE-Fixer](https://arxiv.org/html/2501.05040v2) |
| Better file localizer → end-to-end gain | Swap Agentless file localizer | Lite 27.6→34.0% (majority vote), 32.0→38.3% (full); empty patches 38→14 with GPT-OSS-120B | O | S | **High** — invest in `find_code` quality | [BLAgent](https://arxiv.org/pdf/2605.17965) |
| Summarized search vs iterative | One call returns ranked summary vs paging results | 18.0% vs 12.0% (iterative worse than no search at 15.7%) | F | S | **High** — skills must return ranked, capped summaries | [SWE-agent](https://www.researchgate.net/publication/380907343_SWE-agent_Agent-Computer_Interfaces_Enable_Automated_Software_Engineering) |
| Reproduction script before fixing | Write & run repro, rerun after fix | Standard step in Anthropic, mini-SWE-agent, OpenHands prompts; in Agentless generated repro tests gave the largest selection gain (81→96) | F | S (selection) / M (single-run) | **Med–High** — only when issue has code/traceback; cap cost | [Anthropic](https://www.anthropic.com/engineering/swe-bench-sonnet), [mini-swe-agent config](https://raw.githubusercontent.com/SWE-agent/mini-swe-agent/main/src/minisweagent/config/benchmarks/swebench.yaml), [Agentless](https://ar5iv.labs.arxiv.org/html/2407.01489) |
| Regression tests | Run existing relevant tests, prefer fewer failures | 77→81 fixes in Agentless; TestPrune minimized suites resolve extra instances for SWE-agent/Trae | F | S | **High** — `find_tests` + `run_tests --baseline` | [Agentless](https://ar5iv.labs.arxiv.org/html/2407.01489), [TestPrune](https://arxiv.org/html/2510.18270v2) |
| Search/replace edits with unique anchors | old_str must match once; clear error otherwise | Highest reliability among Anthropic's tested edit strategies; diff formats apply-fail more on weaker models | F/O | M | **High** — fixed `edit_file` already does this; constrain sizes | [Anthropic](https://www.anthropic.com/engineering/swe-bench-sonnet), [Flutter diff study](https://arxiv.org/pdf/2609.05779), [Diff-XYZ](https://arxiv.org/pdf/2510.12487) |
| Lint/compile guard on edit | Reject edits that add syntax errors | Editor w/o lint 15.0% vs with 18.0%; ≥1 failed edit in 51.7% of trajectories | F | S | **High** — we can't hook the editor, so `check_patch` + "py_compile after edit" rule | [ablation digest](https://github.com/jjakimoto/research-issues/issues/1740) |
| Always submit | Harness auto-extracts diff anyway | Harness falls back to `git diff HEAD` even without submit | G | Spec | **High** — but explicit submit ends the loop early and saves budget | [Harness spec](https://raw.githubusercontent.com/happyc0der/gemma-swe-agent/main/docs/HARNESS_README.md) |

### 2.3 Prompting

| Practice | What it is | Measured effect | Scope | Evidence | Fit | Sources |
|---|---|---|---|---|---|---|
| Short prompt with suggested steps | 5-step checklist, not a rigid FSM | Anthropic's 49% agent; mini-SWE-agent's 5-step workflow is the same shape | F | M | **High** | [Anthropic](https://www.anthropic.com/engineering/swe-bench-sonnet), [mini config](https://raw.githubusercontent.com/SWE-agent/mini-swe-agent/main/src/minisweagent/config/benchmarks/swebench.yaml) |
| "Think long" encouragement | Anthropic told Claude long thinking is fine | Helped a 200K-context frontier model | F only | A | **Low** — contradicted for us by context and overthinking evidence | [Anthropic](https://www.anthropic.com/engineering/swe-bench-sonnet), [Overthinking](https://arxiv.org/abs/2502.08235v1) |
| Limit reasoning vs. action | Prefer acting and observing | Higher overthinking ↔ lower resolve; selecting low-overthinking run +~30% rel., −43% cost | F/O | S | **High** | [Overthinking paper](https://www.researchgate.net/publication/388954911_The_Danger_of_Overthinking_Examining_the_Reasoning-Action_Dilemma_in_Agentic_Tasks) |
| Explicit boundaries | "Don't modify tests/config", "make minimal changes to non-test files" | Present in every top prompt; harness discards test changes anyway | F | M | **High** | [mini config](https://raw.githubusercontent.com/SWE-agent/mini-swe-agent/main/src/minisweagent/config/benchmarks/swebench.yaml), [Anthropic](https://www.anthropic.com/engineering/swe-bench-sonnet) |
| Recovery messages for truncation | Tell model it was cut off; answer concisely with one tool call | mini-SWE-agent ships this as its format-error template; our harness has an equivalent nudge | F/O | M | **High** — mirror the wording in system prompt so the model knows the rule in advance | [mini config](https://raw.githubusercontent.com/SWE-agent/mini-swe-agent/main/src/minisweagent/config/benchmarks/swebench.yaml), [Harness spec](https://raw.githubusercontent.com/happyc0der/gemma-swe-agent/main/docs/HARNESS_README.md) |
| Error-proofing via instructions | e.g., absolute paths; tool descriptions carry the weight | Anthropic reports tool-description tuning as a main lever | F | M | **High** — our tool docs are fixed, so the system prompt must carry the "gotchas" | [Anthropic](https://www.anthropic.com/engineering/swe-bench-sonnet) |
| Few-shot trajectory examples | Include an example run | No SWE-specific ablation found; R2E-Gym found an in-context example helped test-writing formatting on ~2% of problems | O | A | **Low** — costs 2–4K tokens of 32K; prefer a 3-line format example | [R2E-Gym](https://arxiv.org/pdf/2504.07164) |
| Budget awareness | Show remaining calls/time | Harness auto-appends warnings at ≤10 calls left; no ablation found on proactive checks | G | Spec / no evidence | **Med** — `get_status` is free; use at fixed checkpoints | [Harness spec](https://raw.githubusercontent.com/happyc0der/gemma-swe-agent/main/docs/HARNESS_README.md) |

### 2.4 Tools and skills (ACI)

| Practice | What it is | Measured effect | Scope | Evidence | Fit | Sources |
|---|---|---|---|---|---|---|
| Bounded file viewing | ~100 lines, with line numbers and totals | 100 lines 18.0% vs 30 lines 14.3% vs full file 12.7% | F | S | **High** — `read_file` (150 lines) + `show` skill; forbid `cat` of big files | [ablation digest](https://github.com/jjakimoto/research-issues/issues/1593) |
| Output truncation with guidance | Head+tail with "use a narrower command" warning | mini-SWE-agent default; our harness truncates to 5,000 chars without guidance | F/O | M | **High** — skills must self-truncate with an explicit "truncated, narrow your query" line | [mini config](https://raw.githubusercontent.com/SWE-agent/mini-swe-agent/main/src/minisweagent/config/benchmarks/swebench.yaml) |
| Fewer, general tools | bash + editor | mini-SWE-agent/Anthropic results; multi-agent overhead grows with tool count | F | M | **High** — expose 5 tools + 1 skill package | [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent), [Scaling Agent Systems](https://arxiv.org/abs/2512.08296) |
| Code-graph / embedding tools | Call graph; symbol-name embedding similarity | No ablation for this harness; `search_similar_code` needs an existing symbol name, not NL | G | No evidence | **Low→Med** — start excluded; ablate `get_code_neighbors` (callers of the buggy function) | [Harness spec](https://raw.githubusercontent.com/happyc0der/gemma-swe-agent/main/docs/HARNESS_README.md) |
| Skeleton/outline representation | Signatures + docstrings only | Used by Agentless and SWE-Fixer for element-level localization under tight context | F/O | M | **High** — `outline.py` | [SWE-Fixer summary](https://medium.com/@techsachin/swe-fixer-open-source-llms-for-github-issues-resolution-068a0bb6de85), [Agentless](https://arxiv.org/abs/2407.01489) |

### 2.5 Context management

| Practice | What it is | Measured effect | Scope | Evidence | Fit | Sources |
|---|---|---|---|---|---|---|
| Observation masking | Keep last N observations raw, elide older | Matches or slightly beats LLM summarization at ~half the cost; any strategy beats none | F/O | S | **Med** — can't implement directly; ADK compaction is the summarizer variant. Emulate by keeping observations small | [Complexity Trap](https://arxiv.org/abs/2508.21433), [repo](https://github.com/JetBrains-Research/the-complexity-trap) |
| Last-5 observations (SWE-agent) | Collapse older observations to one line | 18.0% vs 15.0% with full history | F | S | Same as above | [ablation digest](https://github.com/jjakimoto/research-issues/issues/1593) |
| ADK event compaction | LLM summary of older events once token/turn thresholds hit; keeps N recent raw events | Mechanism only; no SWE ablation | G | Spec | **Given** — don't fight it; make the instruction self-sufficient | [ADK compaction docs](https://adk.dev/context/compaction/) |
| Sub-agent context isolation | Exploration inside AgentTool; parent sees only report | Recommended by harness authors; general multi-agent evidence mixed | G/F | A | **Med** — v2 experiment | [Harness spec](https://raw.githubusercontent.com/happyc0der/gemma-swe-agent/main/docs/HARNESS_README.md) |

### 2.6 Test-time compute

| Practice | What it is | Measured effect | Scope | Evidence | Fit | Sources |
|---|---|---|---|---|---|---|
| Best-of-N + learned verifier | Sample N trajectories, rank | SWE-Gym 32B: up to 32.0% at k=16 | O | S | **Low** — shared workspace, no verifier model beyond the same Gemma | [SWE-Gym](https://github.com/SWE-Gym/SWE-Gym) |
| Hybrid verifier (tests + LLM judge) | Combine execution-based and execution-free | R2E-Gym 34.4→51.0% (Best@26); each alone plateaus ~42.8–43.7% | O | S | **Low** now | [R2E-Gym](https://arxiv.org/pdf/2504.07164) |
| RL-trained agent + TTS | GRPO on R2E-Gym + hybrid TTS | DeepSWE 42.2% Pass@1, 71.0% Pass@16, 59% with TTS | O | S | Shows the headroom fine-tuning + selection can unlock | [DeepSWE](https://www.together.ai/blog/deepswe), [HF card](https://huggingface.co/agentica-org/DeepSWE-Preview) |
| Multiple edit locations | Sample several localizations | 80→96 fixes in Agentless | F | S | **Med** — prompt: "list top-3 candidate locations before editing" | [Agentless summary](https://www.alphaxiv.org/abs/2407.01489) |
| Sequential retry | After failed verification, revert and try next hypothesis | No clean ablation found | — | No evidence | **Med** — cheap, fits one workspace (`git diff > /tmp/p1.patch; git checkout -- <file>`) | — |

---

## 3. Recommended agent design

### 3.0 Harness facts that shape the design (from the organizers' spec)

- Root agent receives an initial user message containing the issue, budgets, env rules, optional "Code Intelligence Tools" section, and the first 150 entries of `find . -maxdepth 3`. Session state has `problem_description` (and `hints` if present).
- The harness loops `run_async` on the root; if a turn ends without `submit_patch` it sends a nudge ("Please continue…", or a truncation-specific message); >3 consecutive tool-less turns ends the task. A turn that ends with `patch_submitted == True` ends the task.
- Tools resolve paths under `/workspace` and strip a leading `/`. `run_command` output capped at 5,000 chars; `read_file` 150 lines / 10,000 chars.
- Allowed submission file types: `.yaml/.yml/.md/.txt/.py/.json/.safetensors` → **skill scripts must be Python**.
- Generation config accepts `temperature, top_p, top_k, max_output_tokens (≤32768, default 16384), penalties, stop_sequences, seed, thinking_config (budget default 4096, level, include_thoughts)`. `include_thoughts: false` **disables** thinking in this harness.
- Compaction: the published spec lists `compaction_interval=15, overlap_size=2, token_threshold=32768, event_retention_size=5`; the brief states interval 5 / ~14K threshold / keep 5. **Confirm on your local harness version** — the design below assumes the tighter setting.

### 3.1 v1 — simple baseline

```mermaid
flowchart TD
    H[Harness: issue + budget + layout] --> R[swe_agent LlmAgent<br/>ReAct tool loop]
    R -->|run_command| S[(Sandbox /workspace)]
    R -->|read_file / edit_file| S
    R -->|run_skill_script: swe-kit/*.py| S
    R -->|get_status| B[Budget]
    R -->|submit_patch| END[Patch → verification]
```

### 3.2 v2 — stronger (adopt pieces only if they win ablations)

```mermaid
flowchart TD
    H[Harness] --> R[swe_agent LlmAgent<br/>owns edits + submit]
    R -->|AgentTool| L[localizer LlmAgent<br/>read-only, own context<br/>returns ≤15-line report]
    R -->|AgentTool| V[reviewer LlmAgent<br/>runs check_patch + tests<br/>returns PASS/FAIL + reasons]
    L --> S[(Sandbox)]
    V --> S
    R --> S
    R -->|submit_patch| END[Patch]
```

Why this shape: it is the "centralized coordinator + isolated sub-calls" pattern, the only multi-agent pattern with support under tool-heavy conditions (centralized verification limits error propagation), while keeping one agent responsible for all writes and the submission. `SequentialAgent`/`LoopAgent` roots are deferred because of the nudge/termination risks in Section 5.

### 3.3 Draft YAML

Layout:

```text
submission/
├── agent.yaml
├── configs/
│   ├── sampling.yaml
│   └── sampling_explore.yaml
├── prompts/
│   ├── system.md
│   ├── localizer.md
│   └── reviewer.md
├── sub_agents/
│   ├── localizer.yaml        # v2
│   └── reviewer.yaml         # v2
└── skills/
    └── swe-kit/
        ├── SKILL.md
        └── scripts/
            ├── repo_overview.py
            ├── find_code.py
            ├── outline.py
            ├── show.py
            ├── find_tests.py
            ├── run_tests.py
            └── check_patch.py
eval_config.yaml              # local only, not submitted
```

**`agent.yaml` (v1)**

```yaml
# Root agent. Single LlmAgent = native ADK tool loop (ReAct).
name: swe_agent
model: gemma-4-31b-it-qat-w4a16-ct
description: Fixes one Python repository issue and submits a patch.
instruction: !include prompts/system.md
tools:
  - run_command
  - read_file
  - edit_file
  - get_status
  - submit_patch
  # write_file deliberately omitted: "/tmp/x" resolves to /workspace/tmp/x and pollutes the patch.
  # Graph tools omitted in v1; ablate get_code_neighbors later.
skills:
  - skills/swe-kit
generate_content_config: !include configs/sampling.yaml
output_key: final_summary
```

**`agent.yaml` (v2 additions)**

```yaml
tools:
  - run_command
  - read_file
  - edit_file
  - get_status
  - submit_patch
  - agent_tool:
      config_path: sub_agents/localizer.yaml
      skip_summarization: false   # true can end the parent's turn (ADK issue #3881); test both
  - agent_tool:
      config_path: sub_agents/reviewer.yaml
      skip_summarization: false
```

**`sub_agents/localizer.yaml` (v2)**

```yaml
name: localizer
model: gemma-4-31b-it-qat-w4a16-ct
description: >
  Read-only code explorer. Give it a precise question (e.g. "Where is X computed and
  which function produces error Y?"). Returns a short report with file:line locations.
instruction: !include prompts/localizer.md
tools:
  - run_command
  - read_file
skills:
  - skills/swe-kit
generate_content_config: !include configs/sampling_explore.yaml
disallow_transfer_to_parent: true
disallow_transfer_to_peers: true
```

**`sub_agents/reviewer.yaml` (v2)**

```yaml
name: reviewer
model: gemma-4-31b-it-qat-w4a16-ct
description: >
  Reviews the current uncommitted change against the issue. Runs check_patch and
  targeted tests. Returns PASS or FAIL with at most 8 lines of reasons.
instruction: !include prompts/reviewer.md
tools:
  - run_command
  - read_file
skills:
  - skills/swe-kit
generate_content_config: !include configs/sampling_explore.yaml
disallow_transfer_to_parent: true
disallow_transfer_to_peers: true
```

**`configs/sampling.yaml`**

```yaml
# Starting point; sweep in ablations A2.
temperature: 0.7          # A2 compares with Gemma-family default 1.0 (check model card)
top_p: 0.95
top_k: 64
max_output_tokens: 8192   # thinking + tool call; keeps prompt headroom (see 3.6)
seed: 1234                # fix for dev reproducibility; remove or vary per seed run
thinking_config:
  thinking_budget: 2048
  include_thoughts: true  # false DISABLES thinking in this harness
```

**`configs/sampling_explore.yaml`**

```yaml
temperature: 0.6
top_p: 0.95
top_k: 64
max_output_tokens: 4096
thinking_config:
  thinking_budget: 1024
  include_thoughts: true
```

**`eval_config.yaml` (local convention — maps to `swegemma eval` flags / env vars)**

```yaml
dev_subset: data/dev50.txt        # 50 fixed task ids, stratified by repo
smoke_subset: data/smoke10.txt    # 10 tasks for quick sanity
seeds: [1234, 2345, 3456]
sandbox: docker
concurrency: 2                    # match what 4xL4 + 2 CPU containers sustain
budget:
  max_time_minutes: 30            # set to the competition's value once known
  max_tool_calls: 50
metrics:
  - resolved_rate
  - submitted_rate
  - empty_patch_rate
  - patch_apply_rate
  - file_localization_hit        # changed files ∩ gold patch files
  - forbidden_file_touch_rate    # tests/conftest/pytest.ini/pyproject
  - scratch_pollution_rate       # untracked files in patch
  - truncation_nudges_per_task
  - tool_calls_mean
  - wall_time_mean
```

### 3.4 Draft system prompts

**`prompts/system.md` (root, v1; ~900 tokens)**

```text
You are a senior Python engineer. Fix the issue below in the repository at /workspace.
Work alone: nobody will answer questions. Use tools until the fix is verified, then submit.

<issue>
{problem_description}
</issue>

TOOLS YOU HAVE: run_command, read_file, edit_file, get_status, submit_patch, and the
"swe-kit" skill scripts (run them with run_skill_script). Ignore any other tool names.

swe-kit scripts:
- repo_overview.py                  packages, test layout, how to run tests
- find_code.py <term> [<term>...]   ranked files and symbols for identifiers/error text
- outline.py <file>                 classes/functions with line numbers
- show.py <file> <name|Class.method> source of one symbol with line numbers
- find_tests.py <file|symbol>       test files and test names that exercise it
- run_tests.py <pytest targets>     short pass/fail summary (add --baseline first time)
- check_patch.py                    checks the diff before submit

WORKFLOW. Start each thought with the phase tag.
1 [LOCATE] Pick 2-5 identifiers from the issue (names, error text, traceback frames).
  Run find_code.py, then outline.py/show.py on the best candidates. Write down the
  top 3 candidate locations. Aim to know the exact file and function within 8 tool calls.
2 [REPRO] If the issue has example code or a traceback, save it to /tmp/repro.py with
  run_command (cat > /tmp/repro.py <<'EOF' ... EOF) and run it. If it cannot be
  reproduced in 3 calls, skip this step.
3 [FIX] Make the smallest source change that fixes the root cause. Use the exact names,
  arguments and messages the issue asks for. Follow the style of nearby code.
4 [VERIFY] Rerun /tmp/repro.py. Run find_tests.py on the changed file, then run_tests.py
  on those tests. If a test that passed before now fails, fix it.
5 [SUBMIT] Run check_patch.py and fix anything it reports. Then call submit_patch.
  After submit_patch, reply with 3 lines: root cause, files changed, tests run.

RULES
- One tool call per response until submit_patch. Think briefly, then act.
- Never edit tests, conftest.py, pytest.ini, pyproject.toml, setup.cfg or setup.py.
- Never run git commit, git stash, git reset or git checkout.
- Scratch files go in /tmp only, created with run_command. read_file and edit_file only
  work inside /workspace.
- No pip install. The environment is offline and dependencies are installed.
- edit_file: old_string = 3-15 lines copied exactly from the file and unique in it.
  Change at most 40 lines per call; split bigger changes. After each edit run
  `python -m py_compile <file>`. If an edit fails twice, re-read those lines and use a
  smaller old_string.
- Search with grep -rn or find_code.py. View code with show.py or read_file with a line
  range. Never cat whole large files or print whole test suites.
- Use only file paths that appeared in tool output.
- Tests: target specific files, e.g. `timeout 300 python -m pytest path/test_x.py -x -q`.
- Do not repeat a command that already returned the same output. If an approach fails
  twice, switch to your next candidate location or hypothesis.
- If your output was cut off, do not repeat your reasoning: emit a smaller tool call.
- Budget: call get_status at the start, after the fix, and when unsure. If under 25% of
  tool calls or time remain, go straight to VERIFY and SUBMIT. Always submit: a
  reasonable fix beats no patch.
```

**`prompts/localizer.md` (v2)**

```text
You are a read-only code explorer for /workspace. Answer the question you are given.
Do NOT modify any file. Use run_command (grep, find, sed -n, python -c), read_file and
the swe-kit scripts (find_code.py, outline.py, show.py, find_tests.py).
Stop after at most 10 tool calls.

Reply in this exact format, at most 15 lines:
LOCATIONS: <file>:<start>-<end> <symbol> — <why>   (1-3 lines, best first)
ROOT CAUSE: <one sentence, or "unknown">
TESTS: <test files/names that cover this code>
NOTES: <anything the fixer must know: related callers, similar code to mirror>
```

**`prompts/reviewer.md` (v2)**

```text
You review an uncommitted change in /workspace against this issue:
<issue>
{problem_description}
</issue>
Do NOT modify files. Steps: run check_patch.py; run find_tests.py on each changed file
and run_tests.py on those tests; rerun /tmp/repro.py if it exists. At most 6 tool calls.

Reply in at most 8 lines:
VERDICT: PASS or FAIL
REASONS: <failing tests, broken behavior, forbidden files, or issue requirements not met>
FIX HINT: <one concrete suggestion, or "none">
```

### 3.5 In-sandbox skills ("swe-kit")

One skill directory, Python scripts only, stdlib only (offline; `rank_bm25` may not be installed — implement BM25 in ~40 lines). Every script prints ≤ the cap below and ends with `[truncated: N more — narrow your query]` when it cuts output. All scripts exit 0 on "no results" (the tool reports non-zero exits as errors, which small models over-react to).

| Script | Inputs | Output format | Cap | Why (evidence) |
|---|---|---|---|---|
| `repo_overview.py` | none | Top-level packages (with `__init__.py`), src layout, test dirs, test framework (pytest/unittest markers, `pytest.ini`/`tox.ini`/`setup.cfg`), a recommended test command, count of .py files | 2,000 chars | Generalization to unseen repos; replaces blind `ls` chains that SWE-agent found inefficient |
| `find_code.py` | 1–8 terms (identifiers, error strings, dotted paths) | Top 10 files: `score path` + up to 3 matching `line: def/class name` per file; separately, exact-string hits for quoted error text | 3,000 chars | Summarized search 18.0% vs iterative 12.0%; BM25 top-4 recall ~60% |
| `outline.py` | file path | `L<start>-<end> class X(Base)` / `  L.. def m(self, a, b=1)` with first docstring line | 4,000 chars | Skeleton representation (Agentless/SWE-Fixer) |
| `show.py` | file, symbol (`func`, `Class`, `Class.method`) | Numbered source of that symbol (AST line range); if >150 lines, first 150 + hint | 150 lines | 100-line windowed viewing beat full file (18.0 vs 12.7) |
| `find_tests.py` | file path or symbol | Test files importing the module or mentioning the symbol; up to 10 `path::TestClass::test_name` ids | 1,500 chars | Regression tests 77→81 in Agentless; TestPrune |
| `run_tests.py` | pytest targets, `--baseline` flag | Runs `python -m pytest -x -q -p no:cacheprovider --tb=short` under a timeout; prints `passed/failed/errors`, first failure trimmed to 1,500 chars; with `--baseline` stores results in `/tmp/swekit_baseline.json` and later reports **newly failing** tests | 2,500 chars | Concise feedback; regression detection |
| `check_patch.py` | none | `git status --porcelain` + `git diff --stat`; flags: test files, `conftest.py`, `pytest.ini`, `pyproject.toml`/`setup.*` touched; untracked files in `/workspace`; `py_compile` of every changed `.py`; `git diff` truncated; final line `OK` or `PROBLEMS: ...` | 3,500 chars | Lint guard +3 pts; harness gotchas (scratch files, config files) |

Notes:
- **Test with the harness how `run_skill_script` is called and whether it counts toward the tool-call budget.** If scripts are also visible on the sandbox filesystem, calling them via `run_command python /path/script.py` avoids the `load_skill` step; otherwise put exact call examples in the system prompt so the model never needs `load_skill`.
- Keep `SKILL.md` short (it is loaded into context when the model calls `load_skill`); the system prompt already documents usage.
- Do not auto-extract identifiers inside `find_code.py` from the full issue — scripts cannot read session state. The model passes terms; that step also creates a visible, trainable "extract identifiers" action.

### 3.6 Token budget (32,768 total per request)

vLLM rejects or truncates requests where prompt + `max_output_tokens` exceeds `max_model_len` in many versions — **verify the behaviour of the harness's vLLM**. The plan keeps a safe margin.

| Component | Tokens | Notes |
|---|---|---|
| System instruction incl. `{problem_description}` | 1,000 + issue (≤2,500) | Never compacted — the issue survives compaction here |
| Harness initial user message (issue again, budgets, rules, layout) | 2,500–4,500 | Fixed by harness; duplication of the issue is the price of robustness |
| Skill toolset default instruction + tool schemas | ~1,000–1,500 | Measure from traces |
| Working history (compacted summary + last ~5 raw events) | ≤14,000 | Compaction threshold; each `run_command` ≤ ~1,300 tokens, each `read_file` ≤ ~2,700 |
| Output per turn (`max_output_tokens`) | 8,192 | thinking ≤2,048 + tool call; edits ≤40 lines ≈ ≤800 tokens |
| **Worst case total** | ≈ 29,000–31,700 | Under 32,768, but only ~1K spare at the extremes — trim the issue or lower `max_output_tokens` if traces approach it |

Per-task plan (example for 50 tool calls / 30 min; rescale to the real budget):

| Phase | Tool calls | Time |
|---|---|---|
| LOCATE (overview, find_code, outline/show, 1–2 reads) | ≤ 12 | ≤ 6 min |
| REPRO | ≤ 4 | ≤ 3 min |
| FIX (edit + py_compile) | ≤ 8 | ≤ 5 min |
| VERIFY (repro, find_tests, run_tests ×2) | ≤ 10 | ≤ 10 min |
| SUBMIT (check_patch, cleanup, submit — submit is free) | ≤ 3 | ≤ 2 min |
| Reserve | ≥ 13 | ≥ 4 min |

Artificial Analysis measures Gemma 4 31B (reasoning) at ~35 output tokens/s on hosted APIs; the 4-bit model on 4× L4 shared across concurrent tasks may be similar or slower. At that rate 2,048 thinking tokens cost ~1 minute per turn — thinking budget, not tool time, is likely the binding time constraint. Measure real tokens/s and tokens/turn on the first local run.

---

## 4. Ablation plan (ordered; each step changes one thing)

Run on a fixed 50-task dev set (stratified by repo, drawn from the published `tasks.jsonl`), 3 seeds, paired comparison per task. Promote a change only if mean resolve rate improves and no guard metric regresses.

| # | Change | Expected effect | Watch |
|---|---|---|---|
| A0 | Organizers' sample submission as-is | Reference | resolved, submitted, empty-patch |
| A1 | v1 root, minimal prompt (issue + 5 steps + rules), 5 tools, no skills | Clean baseline | truncation nudges, forbidden-file touches |
| A2 | Sampling/thinking sweep: thinking_budget {1024, 2048, 4096}; temperature {0.7, 1.0}; max_output {6K, 8K, 12K} | Lower thinking likely ≥ equal resolve with fewer truncations | resolve, tokens/turn, nudges, wall time |
| A3 | `{problem_description}` in instruction (vs only in user message) | Fewer "lost the task" failures after compaction | late-trajectory drift, resolve on long tasks |
| A4 | + `check_patch.py` | Fewer broken/polluted patches | scratch/forbidden rates, syntax errors |
| A5 | + `run_tests.py` / `find_tests.py` | +regression safety | tests-run rate, pass-to-pass breaks |
| A6 | + `find_code.py` | Better localization | file-localization hit rate, calls-to-first-edit |
| A7 | + `outline.py` / `show.py` | Fewer paged reads, less context | tokens in history, read_file count |
| A8 | REPRO step: mandatory vs conditional vs removed | Conditional likely best on vague issues | resolve split by "issue has code" |
| A9 | + `get_code_neighbors` (then `search_similar_code`) | Small or negative | tool-error rate, resolve |
| A10 | v2: + localizer AgentTool | Less context pressure; risk of handoff loss | root context size, localization hit |
| A11 | v2: + reviewer AgentTool before submit | Catch regressions; risk of over-editing | resolve, false-FAIL rate |
| A12 | Sequential retry rule ("if VERIFY fails twice, save diff to /tmp, revert that file, try candidate #2") | Recovers wrong-location attempts | resolve on initially-failed tasks |
| A13 | Experimental: SequentialAgent root (localize → fix loop) — only after the nudge test in §5 | Possibly better for weakest cases; high risk | restart behaviour, duplicate work |

Failure taxonomy to tag per failed trajectory (manual review of ~20 per iteration): wrong file · right file wrong function · right place wrong fix · fix correct but broke other tests · no submission/empty patch · edit-apply loop · truncated tool call · context loss after compaction · test/config file touched · scratch pollution · environment misuse (pip, network, long test runs).

---

## 5. Pitfalls and anti-patterns

**Small-model behaviours**
- *Analysis paralysis / long thinking* → cap `thinking_budget`, "one tool call per response", "think briefly, then act".
- *Repeat loops* (same grep, same failing edit) → explicit "don't repeat; switch hypothesis after 2 failures" rule; `edit_file` retries with smaller anchors.
- *Hallucinated paths/APIs* → "use only paths seen in tool output"; `show.py` gives exact source.
- *Premature submission / giving up* → VERIFY gate plus `check_patch.py` `OK` requirement; "always submit" only after a verify attempt or when budget is low.
- *Over-exploration* → 8-call localization target, `get_status` checkpoints.
- *Large edits* → ≤40 lines per `edit_file`; large edits are how tool calls get truncated at `max_output_tokens`.
- *Solving at the wrong abstraction / not matching hidden tests* → "use the exact names, arguments and messages the issue asks for; mirror similar code" (Anthropic noted hidden-test mismatch as a major failure class).

**Harness-specific gotchas (from the spec)**
- `write_file("/tmp/x")` and `read_file("/tmp/x")` resolve to `/workspace/tmp/x` → pollution. Omit `write_file`; do scratch via `run_command`.
- `git commit` makes `git diff HEAD` empty → lost patch. Also forbid `stash/reset/checkout`.
- `/workspace/pytest.ini` and `conftest.py` are harness-generated and committed in the baseline; edits appear in your diff.
- Skill scripts must be `.py`.
- `include_thoughts: false` turns thinking off entirely.
- The harness appends a "Code Intelligence Tools" section when graph data exists, even if those tools are not attached → the model may call non-existent tools. Say "ignore any other tool names" or attach them.
- Output capped at 5,000 chars without a "narrow your query" hint → skills must self-truncate with guidance.
- Budget warnings only appear at ≤10 remaining calls; use `get_status` (free) earlier.
- Single command timeout 300 s, 2 CPU / 4 GB RAM → never run full test suites; `timeout` + targeted files.

**ADK gotchas**
- **LoopAgent termination:** loops only stop at `max_iterations` or on `escalate`, which requires the `exit_loop` tool. Standard ADK Agent Config supports `exit_loop`, but the competition's closed tool registry lists 9 tools — likely no `exit_loop`. A LoopAgent that has already submitted keeps iterating (burning budget) until the harness regains control. *(Inference — test.)*
- **Nudges with workflow roots:** the harness re-invokes the *root* after a tool-less turn. With a `SequentialAgent` root, a nudge may restart the pipeline from phase 1. *(Inference — test with a 2-phase toy config before adopting A13.)*
- **`skip_summarization: true` on AgentTool** marks the tool result as a final response and ends the parent's flow (ADK issue #3881; a text-output fix landed in adk-python v2.4.0). The harness spec recommends `true` for context isolation — measure both; `false` keeps the parent working in the same turn.
- **`include_contents: none`** drops history entirely; only safe for one-shot agents whose instruction templates in all needed state (e.g., a reviewer given `{problem_description}`). Do not use on the root.
- **`output_key`** writes only the agent's *final text*; tool outputs are not captured. Use it for summaries/verdicts, not for passing code.
- **ParallelAgent candidates share one `/workspace`** → concurrent edits clobber each other. Only read-only branches are safe in parallel.
- **Compaction summaries are produced by the same 4-bit model** and can drop file paths/line numbers; keep critical facts in the instruction or re-derivable via cheap skills.
- **Agent Config is marked experimental** in ADK docs; the competition uses its own sandboxed compiler (`adk-submission`) — trust its schema over upstream docs where they differ.

---

## 6. Trajectory-quality notes (for later SFT/RFT)

- **Linear, single-agent histories are the easiest training data** — mini-SWE-agent's authors highlight that trajectory = messages. v1's single root gives exactly that; v2 sub-agent traces must be stored and trained as separate conversations.
- **Consistent phase tags** (`[LOCATE] … [SUBMIT]`) at the start of each thought make trajectories segmentable (per-phase loss weighting, per-phase adapters later — the harness allows up to 8 LoRAs).
- **Short thinking** in the data teaches short thinking; filter successful runs by tokens/turn and prefer the lowest-overthinking success per task (the overthinking paper's selection rule).
- **One tool call per turn** and a fixed final 3-line summary give a uniform action format.
- **Record ground truth for filtering:** resolved flag, localization hit, whether tests were run, whether `check_patch` was OK, forbidden-file touches. Keep only resolved runs with clean patches for SFT; use failed runs with correct localization for RFT/negative examples.
- **Train under the same compaction conditions** you will serve with: traces written in `results/traces/*.json` include the compacted views; SFT on uncompacted full histories would teach the model to rely on context it will not have.
- **Diversity over repetition:** SWE-Gym gained +13.6 pts on Verified from just 491 successful trajectories; later work (OpenSWE, R2E-Gym, Skywork) shows log-linear gains with more environments and no saturation — prioritize many distinct repos/tasks over many runs of the same task.

---

## 7. Source list

**Papers**
- SWE-agent (ACI): https://arxiv.org/abs/2405.15793 · ablation digests: https://github.com/jjakimoto/research-issues/issues/1593 , https://github.com/jjakimoto/research-issues/issues/1740
- Agentless: https://arxiv.org/abs/2407.01489 · https://ar5iv.labs.arxiv.org/html/2407.01489 · https://dl.acm.org/doi/full/10.1145/3715754
- SWE-Gym: https://github.com/SWE-Gym/SWE-Gym · https://nlp.cs.berkeley.edu/pubs/Pan-Wang-Neubig-Jaitly-Ji-Suhr-Zhang_2025_SWEGym_paper.pdf
- R2E-Gym: https://arxiv.org/abs/2504.07164 · https://arxiv.org/pdf/2504.07164
- DeepSWE: https://www.together.ai/blog/deepswe · https://huggingface.co/agentica-org/DeepSWE-Preview
- daVinci-Env / OpenSWE: https://arxiv.org/pdf/2603.13023 · https://huggingface.co/datasets/GAIR/OpenSWE
- Skywork-SWE: https://huggingface.co/Skywork/Skywork-SWE-32B
- OpenHands LM: https://huggingface.co/all-hands/openhands-lm-32b-v0.1
- SWE-Fixer: https://arxiv.org/html/2501.05040v2 · https://github.com/internlm/swe-fixer
- SWE-Tester (BM25 recall table): https://arxiv.org/pdf/2601.13713
- RGFL (localization error attribution): https://arxiv.org/html/2601.18044
- BLAgent: https://arxiv.org/pdf/2605.17965
- TestPrune: https://arxiv.org/html/2510.18270v2
- The Complexity Trap (observation masking): https://arxiv.org/abs/2508.21433 · https://github.com/JetBrains-Research/the-complexity-trap
- The Danger of Overthinking: https://arxiv.org/abs/2502.08235v1
- Towards a Science of Scaling Agent Systems: https://arxiv.org/abs/2512.08296
- Diff-XYZ: https://arxiv.org/pdf/2510.12487 · Diffs vs whole files: https://arxiv.org/pdf/2609.05779
- Fault localization placebo study: https://arxiv.org/html/2609.00854v1

**Code and prompts**
- mini-SWE-agent: https://github.com/SWE-agent/mini-swe-agent · SWE-bench config: https://raw.githubusercontent.com/SWE-agent/mini-swe-agent/main/src/minisweagent/config/benchmarks/swebench.yaml
- SWE-bench experiments repo: https://github.com/swe-bench/experiments/
- Aider edit formats: https://aider.chat/docs/more/edit-formats.html
- Competition starter repos: https://github.com/ennydev-2026/gemma-4-developer-agent · https://github.com/happyc0der/gemma-swe-agent · harness spec copy: https://raw.githubusercontent.com/happyc0der/gemma-swe-agent/main/docs/HARNESS_README.md

**Google ADK docs and issues**
- Agent Config: https://adk.dev/agents/config/ · reference: https://google.github.io/adk-docs/api-reference/agentconfig
- Loop agents: https://adk.dev/agents/workflow-agents/loop-agents/
- Context compaction: https://adk.dev/context/compaction/
- Skills: https://adk.dev/skills/
- AgentTool `skip_summarization` issue: https://github.com/google/adk-python/issues/3881 · v2.4.0 release notes: https://github.com/google/adk-python/releases/tag/v2.4.0

**Blogs, leaderboards, forums**
- Anthropic, SWE-bench with Claude 3.5 Sonnet: https://www.anthropic.com/engineering/swe-bench-sonnet
- SWE-bench Verified leaderboard notes: https://www.swebench.com/verified.html
- Gemma 4 31B agentic scores: https://huggingface.co/poolside/Laguna-XS.2 · https://github.com/ornith-ai/Ornith-1 · speed: https://artificialanalysis.ai/models/gemma-4-31b
- Single vs multi-agent practitioner summary: https://toolhalla.ai/blog/single-agent-vs-multi-agent-2026
- Kaggle competition: https://www.kaggle.com/competitions/gemma-4-developer-agent

**No evidence found** for: few-shot trajectory examples improving SWE agents on 30B models; proactive budget-check prompting; `search_similar_code`/call-graph tool value in this harness; Kaggle forum/notebook results (not reachable in this pass — check the competition Discussion tab directly).
