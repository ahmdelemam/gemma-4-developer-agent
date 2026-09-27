# Agent improvement plan (from the v1_dev30 and v2_dev30 analyses)

Sources: `experiments/analysis/v1_dev30.md` (4/30 raw) and `experiments/analysis/v2_dev30.md` (13/30 raw,
15/30 gold-adjusted). Every step is measured on the **same 30 tasks** (`experiments/dev30.txt`). Each change is
its own commit, and becomes a PR only after its experiment has run. Issue numbers (#1–#11) match the v1 write-up.

Order of work: eval + prompt/config fixes (done) → **measurement fix → include_thoughts (now)** → better
testing → better search (RAG) → sub-agents → fine-tuning (SFT, then GRPO) for whatever is left.

## Phase 1: eval environment + prompt/config fixes — done

### Eval environment (not the agent)

* [x] **#1 Sandbox saw the VM's starlette 1.7 and new Pygments.** Each task venv now installs the snapshot's
  declared deps, pinned by its `poetry.lock`/`uv.lock` when present, else as of the task's `created_at`
  (`uv --exclude-newer`). fastapi venvs also hide brotli/zstd, which Kaggle doesn't have.
  *Why: 14/15 fastapi snapshots require starlette < 1 (13 of them < 0.51), and old rich tests need Pygments ≤ 2.15.*
  Commit `fix(eval): give each colab sandbox the task's own dependency versions`.
  - Checked locally: rich_3064's tests pass with Pygments 2.15.1 (fail with ≥ 2.18); the gold patches of
    fastapi_14458 (12/12) and fastapi_14430 pass with starlette 0.50.0.
* [x] **#2 Missing test modules `inline_snapshot`, `dirty_equals`** (fastapi_11355, 14430, 14360, 14356).
  Checked on 2026-09-27: neither is in `data/wheels/` (124 wheels) or in the Kaggle dataset
  `metric/gemma-4-developer-agent-wheelhouse` (41 wheels, which is the host/scorer wheelhouse: vllm, swegemma, adk…).
  They are now installed into fastapi task venvs from PyPI (Colab has internet). Tasks are kept, not excluded.
* [x] **#3 Tests that fail regardless of the patch.** Added `colab.py launch --gold`: it grades the reference
  patches with no model. `digest.py compare A B --gold <gold_run>` adds an adjusted score (failures that also
  fail with gold don't count).
  *Why: requests' `test_redirecting_to_bad_url[http://localhost:-1]` fails on Python ≥ 3.12 itself (the stdlib
  rejects port -1), not because of urllib3. No package version fixes it.*
  Commit `feat(eval): add --gold mode that grades the reference patches without the model`.

### Agent (prompt / config)

* [x] **#4 Broken `edit_file` calls (85% broken, 0/8 recovered).** Edits now go through one `run_command`:
  OLD/NEW heredocs plus a Python replace that asserts OLD matches exactly once. `edit_file` stays attached but
  is dropped from the prompt.
  *Why: `run_command` had 0/425 broken calls.*
  Commit `feat(prompt): edit files with a run_command heredoc instead of edit_file`.
  - Note: the prompt is an ADK template, so it must not contain `{name}` (only `{problem_description}`).
* [x] **#6 Hanging repro (fastapi_14258).** REPRO/VERIFY run `timeout 20 python /tmp/repro.py`, and a
  timeout means "read the code".
  *Why: two untimed repro runs burned 2 × 120 s.*
  Commit `feat(prompt): run repro scripts under timeout 20`.
  - `timeout_seconds` **stays 120** (not 60/45): swegemma uses the same value for the hidden-test run, and a
    requests test file already takes ~40 s on the Colab A100. Kaggle's 2-vCPU sandbox is slower.
  - `max_time_minutes` stays 6: Kaggle generates more slowly (4×L4) than our A100.
* [x] **#9 Hidden tests expect exact messages the issue doesn't give** (fastapi_14479, 15588). Nothing to do; noise.

### Experiment (run by Moaz)

* [x] Gold mode on dev30 → **`gold_dev30c`: 28/30**. It fails only requests_6589 and 6629, on the Python ≥ 3.12
  port -1 test (unfixable; the adjusted score handles it). Earlier attempts: `gold_dev30` 26/30 (rich_3130 needed
  `poetry.lock` pins; fastapi_14356 needed brotli/zstd hidden). `gold_dev30b` 0/30 was a stub bug (the
  `pytest_httpbin` plugin imports brotlicffi), fixed. Ignore both. Kept locally in `experiments/runs/local_runs/`
  (not in the repo or the dashboard).
* [x] **`v2_dev30`: 13/30 raw, 15/30 gold-adjusted** (v1: 4 / 6). 9 tasks flipped to pass, none regressed.
* [x] Compare: `python .claude/skills/analyze-run/scripts/digest.py compare v1_dev30 v2_dev30 --gold experiments/runs/local_runs/gold_dev30c`
  - All four success criteria held: malformed calls 328 → 2 real; turn-limit endings 7 → 0; rich_3454 and
    rich_3006 resolve; fastapi_14258 lands an edit at 34 s (it still fails: the hidden test wants a message the
    issue doesn't give). `edit_file` had 0 calls; all 25 tasks that tried an edit landed one.
* [x] `analyze-run` on `v2_dev30`: `experiments/analysis/v2_dev30.md` (local).
* [x] PR: all Phase 1 commits went into one PR (#5) instead of one PR per commit.

### What v2_dev30 showed

* **Loops moved, not fixed (#5).** Back-to-back identical calls 335 → 148, but tasks with a streak 12 → 13.
  105 of the 148 rewrite and rerun the same `/tmp/repro.py`. The model never breaks a streak itself: 13 of 18
  streaks of 3+ ended only at a compaction or the harness warning at call 30 ("Only 10 tool call(s) remaining").
  9 tasks made their first edit at call 30 or later; 4 of them still passed, so those passes are fragile.
* **Compaction keeps nothing.** 0 of 31 summary requests contained a tool call or result, only the task prompt
  (13 summaries say no work was done yet). The agent then re-reads the same files. Inferred: ADK's summarizer
  keeps only text parts, and our model turns are pure function calls. The compaction settings are the scorer's.
* **Budget is not the main limit.** 18/30 tasks got the call-30 warning and 13 ended at 35–39 calls, but only
  fastapi_13207 plausibly flips with more calls. The 6-min cap stopped only fastapi_9753 (~260 s with no model
  call logged; inferred infra stall).
* **Never edited (5):** fastapi_11355 (same failing grep 34×), fastapi_13207 (edited at call 35, reverted at
  the cap), fastapi_14430 (repro "passed" on the wrong file, submitted empty), rich_3067 (wrong file),
  rich_3105 (issue is only "Fix #3104").

## Phase 1.5: measurement (before the next Colab run)

* [ ] `digest.py`: count heredoc edits (`OLD_EOF`, `write_text(`, `sed -i`), `edits_ok`, `tests_after_last_edit`;
  drop the `run_command` malformed false positives (10 in rich_3130).
  *Why: today it shows no edits for every v2 task, so Phase 2 can't be compared.*
* [ ] `digest.py`: first edit ≥ call 30, streak end cause (compaction / warning / submit), summary requests with
  history, stall gap (task end − last model call > 60 s).
  - Check: the v2 digest shows 25 tasks with an edit, 148 back-to-back repeats, 9 first edits at call ≥ 30.
* [ ] Deferred: `run_eval.py` logs the in-flight model request on timeout (fastapi_9753). Only one task, and
  testing it needs a Colab run.

## Phase 2: loops + context (two single-variable arms on dev30)

* [ ] **2a** `include_thoughts: true` (`agent/configs/sampling.yaml`), everything else as v2.
  - Must move: back-to-back repeats 148 → < 60; tasks with a streak 13 → ≤ 6; first edit at call ≥ 30: 9 → ≤ 4;
    summary requests with non-task text 0/31 → > 50%.
  - Guards: model seconds per task ≤ 150 (v2: 98.5); 6-min endings ≤ 1; malformed calls < 20; the 7 clean passes
    stay resolved (requests_7433, rich_3905, 3518, 3454, 3006, fastapi_9555, 14360).
  - Falsified if streaks don't drop, loops come back as repeated thoughts, or model seconds per task more
    than double (Kaggle's 4×L4 is slower than our A100).
* [ ] **2b** temperature 1.0 / top_k 64, thoughts off. Must move: back-to-back repeats < 50 with ≥ 70% of heredoc
  edits still applying (v2: 77%).
* [ ] Combine the winners (thoughts × temperature) in one run; rerun the winner once for noise
  (1 task = 3.3 pts; ±2–3 tasks between reruns is plausible).
* [ ] Decide `max_output_tokens` with thoughts on (runaway-generation cap).

## Phase 3: better testing before submit

* [ ] **#7** After the last edit, import the edited module and run the related test file before `submit_patch`
  (fastapi_14605: NameError that `py_compile` can't catch). 6 of the 9 wrong/incomplete fixes never tested after
  their last edit.
* [ ] Never submit an empty patch with ≥ 5 calls left (fastapi_11355, 14430, rich_3067, rich_3105 did).

## Phase 4: better search (RAG)

* [ ] **#8 Wrong file** (rich_3067, fastapi_13920, rich_3935, fastapi_14430): ranked file search (embeddings are
  already in `data/embeddings/`; the graph tools had 0 calls in v1 and v2). Check: tasks that open the gold file
  23 → ≥ 26.

## Phase 5: agent design (sub-agents / skills)

* [ ] **#11** `agent/skills/*` and `agent/sub_agents/code_analyzer.yaml` are not referenced by `agent.yaml`,
  so they are never packed: wire them in or delete them.
* [ ] Try a sub-agent only for an issue that is still open after Phases 1–4 (e.g. a localization or
  review sub-agent).
* [ ] Decide whether `edit_file` and the 3 graph tools can be detached (does calling an unattached tool lose
  the turn or the patch? test with a 1-task config).

## Budget (decide after Phase 2 and a Kaggle timing measurement)

* [ ] Keep 40 calls / 6 min / 120 s. Mean wall is 133.6 s per task on the A100 (74% model time); at 2× slower on
  Kaggle that is ~7.7 h for 120 tasks, and a 60-call cap would push it to ~11–12 h.

## Accepted as noise

* Hidden tests pin text the issue doesn't give: fastapi_14258, 15588, 14479, 14583.
* rich_3105: the issue has no content.

## Future: fine-tuning (last; fixes whatever is left)

* [ ] **#5 Loops / repeated actions**: SFT on short, non-repeating trajectories.
* [ ] **#7 Reasoning quality**: fastapi_14986, rich_3064, 13207 (diagnosis); fastapi_14605 (7-file change). SFT,
  then GRPO with the 1/0 resolve reward.
* [ ] **#10 Planning**, if thinking-on doesn't fix it.
* SFT seeds: the 7 clean v2 passes (requests_7433, rich_3905, 3518, 3454, 3006, fastapi_9555, 14360).
* Risk: LoRA × W4A16 instability (G§3 #14).

## Open questions

* [ ] Does ADK's summarizer keep thought text? It drops function calls and results today (0/31). Measure in 2a;
  if thoughts are dropped too, the only lever is fewer tokens per observation.
* [ ] Kaggle's public-task Docker sandbox injects the highest wheel, starlette 1.6.0, so the old fastapi public
  tasks likely break there too. It only matters if hidden tasks are similar. Check with LB feedback.
* [ ] 12 h cap: measure the real per-task time on Kaggle before any budget increase.
