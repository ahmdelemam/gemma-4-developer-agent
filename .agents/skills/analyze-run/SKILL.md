---
name: analyze-run
description: Analyze a Gemma SWE-agent eval run (experiments/runs/<run_id>/ with manifest.json and tasks/*.json bundles) to find why tasks failed, what the agent does wrong, whether the local eval itself is broken, and which config/prompt/skill/training changes to make next; writes an evidence-backed markdown report with ranked actions. Use this whenever the user mentions a run id (v1_dev30, dev20, ...), a Colab eval that just finished, trajectories, traces, task JSONs, failure analysis, error taxonomy, "why did X fail", "what should we change next", resolve rate dropped/improved, or comparing two runs — even if they don't say "analyze".
---

# Analyze an eval run

The goal is a decision, not a description: after reading the report the team should know which
change to make next, why, how many tasks it should flip, and how to check it worked. Every claim
about a failure must point to evidence (task id + call number, or a count from the digest).

The local eval is also under test. A task that failed because the sandbox is missing a test
dependency tells you nothing about the agent, and optimizing against a broken measurement wastes
the one-submission-per-day budget. Always separate *agent* failures from *measurement* failures.

## Inputs you need

- Run dir: `experiments/runs/<run_id>/` (or `G:/My Drive/gemma/runs/<run_id>/`). If the user gives no id,
  take the newest `manifest.json` by `created_at`. Other runs in the same folder are useful for comparison.
- `scripts/digest.py` (this skill) turns 50-600 KB bundles into short digests. Do not load raw task
  JSON into context; it is mostly repeated prompt history. Use the digest, `task --full`, or `grep`.
- `scripts/compare_runs.py` (this skill) answers the A/B question: buckets side by side across runs, and
  with `--flips` the exact tasks whose verdict changed between the last two (`--all` covers every run
  that has a summary). Use it instead of re-ranking runs by hand.
- Context docs (read the relevant parts, not all): `references/levers.md` (harness facts, known Gemma 4
  issues, what each config knob does — condensed from the two research reports), the run's own config
  snapshot, current `agent/`, `docs/gemma4-swe-agent-research-report.md`, `docs/swe-agent-design-research-report.md`.

## Scope to the question

A full analysis ("analyze the run", "give me a report") runs every step below and ends in a report file.
A narrow question ("why did fastapi fail?", "did the prompt change help?", "why did task X fail?") runs the
same steps restricted to the relevant tasks (use the "By repo" table and per-task digests), answers the
question in the first sentence, and ends in a short answer — write a report only if asked. Either way,
step 2 is never skipped: a narrow question is often answered by a measurement problem.

## Workflow

### 1. Digest the run

```bash
python .claude/skills/analyze-run/scripts/digest.py summary <run_id>
```

This prints `summary.md` and writes, under `<run_dir>/analysis/`: `summary.md` (funnel, labels, a
per-repo table, a "Mechanics" block with malformed-call rates/shapes/recovery, loops, env errors seen by
the agent, and hidden tests that fail regardless of the patch), `summary.json` (`{run_id, manifest,
tasks:[per-task metrics]}` — handy for your own counts), `tasks/<id>.md` (one digest per task: labels,
budget use, localization vs. gold files, hidden-test failures, patches, step-by-step timeline with
repeated identical steps collapsed) and `config/` (the agent config exactly as it ran). Other subcommands:

- `task <run> <id> [--full]` — one digest; `--full` shows long thoughts, args and summaries.
- `grep <run> <regex> [--field action|result|thought]` — find a behavior across all tasks
  (e.g. `"pip install"`, `"No module named"`, `"old_string not found"`, `"\[VERIFY\]"`).
- `compare <run_a> <run_b>` — per-task flips plus the config diff.

The digest reads `llm_calls` (raw model I/O), not `trace.entries`, because tool calls that fail
ADK argument validation never reach the trace. If the two disagree, trust `llm_calls`.

### 2. Check the measurement before judging the agent

Look at these before reading any trajectory, because they change how every later number is read:

- **Eval-env failures** (`eval-env-broken` labels, `⚠ eval-environment errors` in digests): hidden tests
  could not run (missing module, wrong library version). For each, compare the agent patch with the gold
  patch by reading both and say whether it would likely pass (check the test's exact expectations in
  `test_patch`, e.g. `match=` strings). Report the score two ways: raw, and on the subset of tasks whose
  tests could give a verdict. The fix belongs in `scripts/run_eval.py` (sandbox setup), not in the agent.
- **Tests that fail regardless of the patch** (`suspect-preexisting-test-failure`, and the list at the end
  of "Mechanics"): a non-target test failing with an empty patch, or across unrelated tasks, is usually a
  library-version artifact. Treat those tasks like env failures and judge the patch by reading it.
  The definitive check is grading the *gold* patches in the same sandbox (`src/eval/oracle_pytest.py`
  or a gold mode in `run_eval.py`); recommend it whenever you have to estimate.
- **Env errors inside the trajectory** (`agent-hit-env-error`): the agent's own repro/tests crashed on the
  sandbox, so it debugged the environment instead of the issue. These trajectories say little about the
  agent's normal behavior; say so rather than blaming the prompt.
- **Infra**: crashes, vLLM errors (`llm_error`), missing bundles, `status` not `done`.
- **Fidelity to Kaggle**: budget in the manifest vs `agent/eval_config.yaml`; GPU and `max_model_len`;
  sandbox type. Kaggle runs 4×L4 (slower tokens/s than an A100) so wall-time margins shrink there.
- **Sample size**: one task is `100/n` points. With n≈30 and temperature > 0, a ±1–2 task change
  between runs is noise unless the same tasks flip for a clear, shared reason.

If a new sandbox error signature shows up, add it to `ENV_SIGNATURES` in `digest.py` so future runs label it
(if you were told not to modify the repo, list the signature in the report instead).

### 3. Explain every failure

Read the digest of every failed task (with more than ~25 failures: every task in the small labels, and
at least 4 per large label, chosen to cover different repos). For each one, find the **first decisive
mistake** — the earliest call after which the task could no longer succeed — and check the rule-based
label against the evidence. Labels are a first guess; override them freely. Useful questions, in order:

1. **Mechanics** — did tool calls arrive intact? (`malformed-args` and its shape, whether it `recovered
   afterwards`, `adk-error`, identical-call streaks and 2-3 action cycles, no-tool turns, length stops).
   A task that never got a valid edit through is not a reasoning failure — but check what the model
   *intended* (the raw args): if the intended edit matches gold, it is a near miss.
2. **Budget** — which limit ended it (tool calls, turns, 6 min)? Where did the budget go (command mix,
   repeated reads, slow tests, compactions)? `tools cnt/emit` differ because malformed calls consume
   turns but not tool-call budget.
3. **Localization** — did it reach the gold file (`seen/read/edited` call numbers), and how late?
4. **Diagnosis** — does the model's stated hypothesis match what the gold patch changes?
5. **Fix quality** — right file: compare the agent patch with gold. Missed a case? Wrong API/name?
   Over-edited? Broke an existing test (`regression`)? Did it miss files the gold patch touches?
6. **Verification & stopping** — did it run the relevant tests after its last edit? Did it submit a
   patch it had evidence was wrong, or stop without submitting?
7. **Context** — after a compaction, did the summary drop facts (file, line, plan) that it then re-derived
   or lost? The summary text is shown inline in the timeline.

Record one row per failed task: id · confirmed category (see `references/taxonomy.md`) · first decisive
mistake with call number · the lever that would most likely have prevented it · confidence (high/med/low).
Also note **near misses** (right file, small semantic gap to gold) — they are the cheapest points.

Resolved tasks matter too: skim 1–2 to see what a good trajectory looks like in this setup (calls to
first edit, how it verified) — that is the behavior to reinforce, and good RFT/SFT data.

### 4. Find the patterns and size them

Group failures by root cause, not by symptom. For each group: task ids, count, and **recoverable
tasks** = tasks that would plausibly flip if only this cause were fixed (be conservative; a task with
two independent blockers does not flip from fixing one). Quantify with the digest numbers (e.g. "284 of
343 edit_file calls were malformed; 9 tasks never landed an edit"). Check whether a pattern is
repo-specific (fastapi only?) — the hidden test set is ~120 tasks from *unseen private repos*, so a fix
that only helps one public repo is overfitting.

### 5. Map causes to levers

Read `references/levers.md`, then the run's `analysis/config/` and the current `agent/` files (note any
drift between what ran and what is in the repo now; on Windows use `diff -r --strip-trailing-cr` so
line endings don't show as changes). Also note config that exists but is not wired in (files under
`agent/` that `agent.yaml` never references are not packed). For the top causes, open the research reports at
the relevant section (grep for the symptom: "malformed", "compaction", "thinking_budget", "loop",
"localization") and cite what they say, including where the evidence is weak or conflicting.

The "Measured on our runs" notes in `levers.md` are priors from earlier analyses: re-derive the numbers
from this run and say where they no longer hold. When a run settles or overturns one, update that section
(keep it short) so the next analysis starts from better priors.

Lever order, cheapest and most certain first: **eval fix** (measurement) → **INF** (sampling / budgets in
`configs/sampling.yaml`, `eval_config.yaml`) → **PROMPT** (`prompts/system.md`) → **SCAF** (in-sandbox
Python skills, tool set, sub-agents in `agent.yaml`) → **FT** (LoRA SFT/RFT). The model is fixed and the
harness is fixed; only the submission tree and our local eval can change.

### 6. Propose actions

Each action needs: the exact change (file + a small diff or the new text), the failure group and task
ids it targets, expected tasks recovered (range), confidence, cost, what might regress, and how to
validate (which task ids to rerun, which digest metric should move — e.g. `malformed_calls` → 0,
`first_edit_call` earlier). Prefer one-variable-at-a-time experiments so the next run can attribute
the change. Include at least one experiment that tests an open question when the evidence is ambiguous
rather than guessing. Say which failures you expect nothing to fix without fine-tuning.

### 7. Write the report

Write `experiments/analysis/<run_id>.md` (or where the user asks; if you cannot write files, return the
full report as text) following `references/report_template.md`. Keep it scannable:
tables for task-level facts, prose for reasoning. Quote at most a few lines of any gold patch or test
(competition data must not be committed in bulk); refer to them by file and function instead. Then reply
in chat with the headline score (raw and measurement-corrected), the 3–5 findings that matter most,
the top 3 actions, and the report path.

## Pitfalls

- Don't trust labels blindly: e.g. `regression` can be a wrong fix whose target test is parametrized,
  and `wrong-file` can be an equivalent fix in a different module. Read the patch.
- Don't count raw `edit_file` errors as "the model can't edit" before checking whether the args were
  mangled in transport (`raw args` lines) versus a wrong `old_string`.
- Don't recommend raising budgets without showing where the budget went; more turns for a looping
  agent just buys more loop.
- Don't propose prompt rules that restate an existing rule the model already ignored; say why the
  existing rule failed and change the mechanism (tool, skill, sampling) instead.
- Before trusting any local number, prove the two trees match: every packer and launcher now ships the
  same set from `src/eval/agent_tree.py` (`!include`, `config_path` and `skills:`), and all of them print
  the same tree digest — compare it with the run's `agent.sha256` (Kaggle) or `launch.json['tree_sha256']`
  (Colab). A red pack (static gates in `src/eval/validate_bundle.py`, run by `pack`) also means the tree
  under analysis is not the tree that could be submitted — report that before ranking agent failures.
- Score-relevant env artifacts are usually a *version* mismatch, not a missing package: compare what the
  snapshot's own pins claim with what the sandbox actually imported. Verifiable in this repo:
  `src/eval/oracle_pytest.py` installs `pygments==2.20.0` into the sandbox, and rich's
  `test_markdown_render`/`test_inline_code` fail on it (see `experiments/analysis/v2_rich11_eval_*.md`).
- Windows console: the script forces UTF-8; if you write your own one-off Python, set
  `PYTHONIOENCODING=utf-8` and put it in the scratchpad, not the repo.
