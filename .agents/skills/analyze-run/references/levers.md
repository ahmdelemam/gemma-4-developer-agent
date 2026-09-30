# Levers: what we can change, what we can't, and what the research says

Condensed from `docs/gemma4-swe-agent-research-report.md` (G§n) and `docs/swe-agent-design-research-report.md`
(D§n), the competition overview (`docs/moaz/competition/overview.md`) and observed runs. Evidence tags from the
reports: S strong, M moderate, A anecdotal, An = the report's own untested inference. Check the report section
before citing a number; update this file when a run settles an open question.

## Fixed (cannot change)

- Model: `gemma-4-31b-it-qat-w4a16-ct` for every agent. vLLM with `gemma4` tool + reasoning parsers,
  `max_model_len` 32,768. Kaggle scores on 4×L4 (slower than our A100: wall-time margins shrink).
- ~120 hidden tasks from **unseen private repos**, 12 h total, sequential ⇒ ≈6 min/task. PASS/FAIL on the task's
  validation tests after applying the submitted patch. Public 129 tasks: fastapi 67, rich 48, requests 13, httpx 1.
- Harness tool set (only these + `agent_tool` sub-agents): `run_command`, `read_file` (≤150 lines / 10 K chars),
  `edit_file(filepath, old_string, new_string, allow_multiple)`, `write_file`, `get_status`, `submit_patch`,
  `get_code_neighbors`, `search_similar_code`, `get_code_subgraph`. `run_command` output capped at 5,000 chars;
  per-command timeout = `timeout_seconds`.
- Harness loop: a turn without a tool call gets a "Please continue…" nudge; several in a row end the task. The task
  ends on budget exhaustion (tool calls, turns, minutes) — the patch in the working tree is still captured
  (`git add -N . && git diff HEAD`) even without `submit_patch`. Test-file edits are reset before grading.
- Calling a tool that is not attached, or with missing required args, fails inside ADK: it costs a **turn**
  (and wall time) but not a tool call, and never appears in `trace.entries`.
- ADK event compaction (scorer values): interval 5, overlap 2, token threshold 14,336, retention 5. The summary is
  written by the same 31B model and can be lossy or recursive ("summary of a summary"). The system instruction
  (with `{problem_description}`) is not compacted.
- `write_file("/tmp/x")` resolves to `/workspace/tmp/x` and pollutes the patch; `git commit/stash/reset/checkout`
  can empty the diff (D§5).

## Knobs (the submission tree `agent/`)

| File | Knob | Notes |
|---|---|---|
| `eval_config.yaml` | `timeout_seconds`, `max_tool_calls`, `max_time_minutes`, `max_turns` | Must fit ~6 min/task overall. `max_turns` counts malformed-call turns too. |
| `configs/sampling.yaml` | `temperature`, `top_p`, `top_k`, `max_output_tokens`, `presence_penalty`, `frequency_penalty`, `stop_sequences`, `seed`, `thinking_config` (`include_thoughts`, `thinking_budget`, `thinking_level`) | `include_thoughts: false` sends `enable_thinking=false` (thinking fully off). adk-submission 0.2.11 does not forward `thinking_budget`. prompt + `max_output_tokens` must fit 32,768 (G§3 #9). |
| `prompts/system.md` | workflow, rules, budget discipline | Keep < ~2 K tokens (G§3 #15, A). Rules the model already ignores need a mechanism, not more words. |
| `agent.yaml` `tools:` | attach/detach harness tools | Fewer tools = shorter schema. The harness prompt advertises graph tools; calling an unattached one errors. |
| `skills/<name>/` | in-sandbox Python scripts (`run_skill_script`, `load_skill_resource`) | Only packed if `agent.yaml` references them. Budget-debited. Good for ranked search, AST outline, patch checker, focused pytest runner (D§3.5). |
| `sub_agents/*.yaml` | `AgentTool` sub-agents (e.g. read-only localizer, reviewer) | Isolates exploration context; costs turns/time; `skip_summarization` semantics risky (D§5). |
| `adapters/` | PEFT LoRA (`.safetensors`), per-agent | Train on `gemma-4-31B-it-qat-q4_0-unquantized`; rank ≤16; determinism gate on W4A16 (G§6). |

Local eval (`scripts/run_eval.py`) is a lever too: sandbox dependencies, pinned versions, and budgets must match
Kaggle or local scores mislead.

### Measured on our runs — priors, not conclusions

These are what earlier analyses found. Use them to know where to look, then re-derive every number from
the run you are analyzing (runs change, and earlier analyses had errors that later ones corrected).

- **v1_dev30 (2026-09-27), eval sandbox.** The Colab `subprocess` sandbox sees the VM's Python.
  - `pip list` inside it shows fastapi 0.141.1, starlette 1.7.0 and prometheus-fastapi-instrumentator 8.1.0.
  - Starlette 1.x comes from our own `INSTRUMENTATOR` pin in `scripts/run_eval.py`, which was added to keep vLLM working.
  - Old fastapi snapshots pass `Router(on_startup=...)`, which starlette ≥1 rejects. This crashed 3 hidden-test runs and the agent's own repros in 11 tasks.
  - `inline_snapshot` and `dirty_equals` are missing from `data/wheels` too, so those public tasks are probably unwinnable on Kaggle as well.
  - The wheelhouse ships starlette 1.6.0, and Kaggle's `data/sandbox/setup.py` picks the highest wheel version. So Kaggle's public fastapi tasks *may* hit the same crash. Unverified.
  - Non-target tests that fail regardless of the patch:
    - requests `test_redirecting_to_bad_url[http://localhost:-1-InvalidURL]` (urllib3);
    - rich `test_markdown_render` and `test_inline_code` (Pygments colors).
- **v1_dev30, malformed tool calls.** 328/978 calls were malformed: edit_file 292/343, read_file 36/177, run_command 0/425 (including 127 heredoc writes).
  - The model always orders edit_file args `filepath, new_string, old_string`.
  - In broken calls the next key appears inline inside the previous string value, usually right after a backtick. Sometimes that backtick is real content (a regex in rich_3454), sometimes not.
  - Short args break too: read_file breaks with `", start_line:151` glued into `filepath`.
  - 0 of 8 tasks with a malformed edit_file ever landed a valid edit afterwards. The longest identical-call streak was 32.
  - Model vs parser cause is **unconfirmed**: log raw completions (`skip_special_tokens=false`) to settle it.
- **v1_dev30, loop behaviour.** Temperature 0.2 with thinking off: 22/1000 responses contained any text, and those were all final summaries.
  - The prompt's "get_status at call 10/20" checkpoints never fired in any task. get_status only ever ran just before submit.
  - Malformed calls consume turns, not tool calls, so these tasks end on `max_turns`.
- **v15 (2026-09-30), tree fb3fc7f7, 48 rich, 11/48 - decoding and edit forensics.** Priors that changed:
  - **vLLM penalties are prompt-blind.** vLLM 0.19.1's `apply_penalties`
    (`model_executor/layers/utils.py` lines 87-88) applies `presence_penalty`/`frequency_penalty` only
    to tokens of the *current* completion. A repeated call lives in the prompt, so **no penalty breaks
    cross-turn loops**; penalties only damp repetition *inside* one completion (runaways). The earlier
    "vLLM counts PROMPT tokens in the penalty" note (and the tool-suppression fear built on it) was wrong.
  - **Loops are a decoding fixed point, not a compaction artifact.** 14 of 17 streaks >=10 began before
    any compaction; temperature 0.2 with thinking off makes an uninformative (call, result) pair - an
    empty grep, a defaulted read - repeat itself (14 of 48 v15 tasks had a streak >=15).
  - **Thinking has never been measured.** `include_thoughts: false` in every run (the scorer's default
    is on); only ~129 of 2,059 v15 responses contain any text - so prompt rules that assume visible
    reasoning or a visible call count ("get_status at 10 and 20", "HARD FLOOR by call 30") can never
    fire. Put budget rules on events the model can observe (an edit landed, a repro passed).
  - **read_file's malformed shape is silent.** An integer arg after a string arg gets a stray quote in
    its key (`"start_line\"": 151`); the harness drops the unknown key and returns lines 1-150 - a
    plausible result with no error, so the same shape repeats (v15: 70/465 read_file vs 8/1413
    run_command). Prefer `nl -ba f | sed -n 'a,bp'` for ranged reads.
  - **Runaways:** 4 of 48 completions at 8,072-8,192 tokens (~160-180 s at ~48 tokens/s on the A100).
    Largest useful completion: 2,364 tokens; resolved tasks stayed <=977; `max_output_tokens` was 8,192.
  - **Every edit is a shell script** (`python3 /tmp/apply_fix.py` with the target path hardcoded in the
    script, or heredoc `cat >`). digest.py now detects these (`edit_attempts`, `first_edit_call`; issue
    #25) - before, those metrics read 0 because only `edit_file` was counted. First edit in 27/48 tasks;
    the no-commit set never attempted one.
  - **Measurement, not agent (gold-patch oracle, 2026-09-30).** Grading every rich gold patch in the
    local docker oracle (`src/eval/oracle_pytest.py --docker`, Pygments 2.20 = Kaggle's wheelhouse)
    leaves exactly 5 tasks failing anyway - the definitive unwinnable list, details in
    `experiments/analysis/v15_oracle_rich48.md`: rich_3064/3130 (test_inline_code, test_markdown_render),
    rich_3296 (test_blank_lines, test_python_render_simple_indent_guides), rich_3469 (test_inline_code),
    rich_3472 (test_pretty.py::test_attrs_broken_310). The v15 census's "Pygments blocks 4070" is WRONG -
    4070, 3930, 3772 and 4006 all pass with gold, so v15's ceiling was 43/48 (raw 11 = 11 of 43).
    The digest's `measurement:pygments` label cannot see the gold patch - treat it as a heuristic;
    this list is the authority. `test_exit_code == 124` on rich_3772/4006 is the grader's pytest
    hitting its own 300 s cap, not agent time.
- **v18 (2026-09-30), prompt v6 + cap 2048, 21-task half set (11 guard + 10 no-commit).** First run of the
  v15-fix prompt: every mechanical target moved - zero-count ranked searches 18->0, malformed 78->3,
  runaways 4->0, hung 2->0, no-commit empties 10->6 with 4 patches landed (was 0), first-edit median
  22 - but resolves did not: no-commit 0/10, guard 10/11 (rich_3777 lost to a 14-call identical
  streak), 10/21 vs 11/21 on the same tasks. The residual no-commit failures are loop-to-cap (5 tasks
  empty-submit at the 50-tool cap), first-file-only incomplete fixes (3180, 3934) and wrong fixes
  (3470; 3472 is oracle-unwinnable). So at temperature 0.2 the identical-call loop is the binding
  constraint and prompt text does not reach it - the F2 (temp 0.7/top_k 64) and F3 (thinking) arms are
  the next measured levers; when the model does edit, edits land (29 attempts, 3 malformed,
  0 edit-tool failures). Details: `experiments/analysis/v18_half21_promptv6.md`.

## Known issues → symptoms in digests → candidate fixes

| Issue | Digest symptom | Candidate fixes (lever, evidence) |
|---|---|---|
| Tool-call args mangled (model output and/or gemma4 parser — unconfirmed; strings containing `"`, `,`, `:`, backticks, regex chars get split into bogus keys, or later args get glued into `filepath`) (G§3 #4–5, S code-level on other checkpoints) | `malformed-args`, `raw args` with keys like `".?/;"`, `filepath` containing `", start_line:`; ADK error "mandatory input parameters are not present"; identical-call streaks | Detect-and-switch rule: after one failed call, edit via `run_command` with a Python script that reads the file and does `str.replace` from a heredoc (PROMPT/SCAF); an in-sandbox `apply_edit.py` skill taking a file of old/new blocks (SCAF); smaller `old_string` anchors that avoid special chars (PROMPT); LoRA on canonical tool-call format (FT). Measure: `malformed_calls` → 0. |
| Repetition / identical-call loops (G§3 #1–3, M) | `identical-call streak`, `repeat#N` flags | Rule "never resend a call that just failed; change it" + a mechanism (different tool); `presence_penalty` 0.2–0.5 (A; intra-completion only - it cannot break cross-turn loops, see the v15 note); temperature change; FT on short, non-repeating trajectories. |
| Overthinking / slow turns (D§1 #5, S) | high `llm_s`, long thoughts, length stops | Short-thought rule, lower `max_output_tokens`, thinking off/capped. With thinking off, look for the opposite: no plan, acting blindly. |
| Localization misses (D§1 #3, S: wrong file is the costliest error) | `gold-file-never-opened`, late `first seen`, `wrong-file` | Ranked search skill (BM25 + identifiers), AST outline skill, "list top-3 candidate locations" rule, localizer sub-agent (D§3.2). |
| Late first edit / budget burn on exploration | `late-first-edit`, `budget-exhausted-before-edit`, high `search`/`read_file` counts | Budget checkpoints via `get_status`, cap exploration calls, summarized search output. |
| No / wrong verification (D§1 #6, S) | `no-tests-after-last-edit`, `regression`, `wrong-fix` with tests never run | Test-finder skill + focused runner with baseline comparison; rule to run the target test module after the last edit. |
| Context loss after compaction (D§1 #4) | `compacted xN`, re-reading same files after reset, summary missing file/line | Keep observations small (head/grep), put plan in short notes the model re-states, avoid giant outputs; fewer steps. |
| Patch hygiene (D§5) | `scratch-in-patch`, `patch-touches-tests/config` | Cleanup rule/skill before submit; never `write_file` to `/tmp`. |
| Incomplete multi-file fixes | `incomplete-fix (missed gold files)` | Rule "grep for all call sites / sibling implementations of what you changed"; reviewer pass comparing diff against issue checklist. |
| Hidden-test mismatch (names, messages, API shape) (D§5) | `wrong-fix` with AssertionError on exact strings/names | "Use exact names/messages from the issue" rule; read existing tests for conventions. |

## Open questions the reports flag (design experiments around them)

- Thinking on vs off for this checkpoint on this harness (G§8 #1–2; conflicting guidance). v1 runs with it off.
- Malformed tool-call rate on the `-ct` checkpoint (G§8 #3) — digests now measure it per run (`malformed_calls`).
- Whether compaction helps or hurts at the scorer's tight thresholds.
- Graph tools: no ablation exists (D§2.4) — measure before relying on them.

## Research-backed ablation order (D§4)

Sampling/thinking sweep → issue in instruction → patch checker skill → test finder/runner skills → ranked search skill
→ outline/show skills → graph tools → localizer sub-agent → reviewer sub-agent → sequential-retry rule.
Change one thing per run; promote only if resolve rate improves and guard metrics (malformed calls, nudges, wall
time, empty patches) do not regress. Failure taxonomy for manual review: D§4 last paragraph.
