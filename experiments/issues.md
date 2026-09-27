# Agent improvement plan (from the v1_dev30 analysis)

Source: `experiments/analysis/v1_dev30.md` (4/30 raw). Every step is measured on the **same 30 tasks**
(`experiments/dev30.txt`). Each change is its own commit on `feat/v2-dev30-fixes`, and becomes its own
PR only after the experiment below has run. Issue numbers (#1–#11) match the analysis write-up.

Order of work: **eval fixes + prompt/config fixes (now)** → include_thoughts → better testing → better
search (RAG) → sub-agents → fine-tuning (SFT, then GRPO) for whatever is left.

## Phase 1: eval environment + prompt/config fixes (now)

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
  `pytest_httpbin` plugin imports brotlicffi), fixed. Ignore both.
* [ ] `v2_dev30`: agent with all Phase 1 changes on dev30.
* [ ] Compare: `python .claude/skills/analyze-run/scripts/digest.py compare v1_dev30 v2_dev30 --gold experiments/local_runs/gold_dev30c`
  - edit metrics must move: malformed calls 328 → < 20; turn-limit endings 7 → ≤ 1; rich_3454 + rich_3006 resolve.
  - fastapi_14258 makes an edit before 120 s.
* [ ] Run the `analyze-run` skill on `v2_dev30` to update this list.
* [ ] Open one PR per commit (4 PRs) with the before/after numbers.

## Phase 2: thinking in the history

* [ ] **#10 No written plan / `get_status` checkpoints never fire** and **#5 repeated identical actions**:
  run dev30 with `include_thoughts: true` (`agent/configs/sampling.yaml`), with Phase 1 unchanged.
  Watch malformed calls, identical-call streaks (12 tasks in v1), LLM seconds per task, and the 6-min cap.
* [ ] Decide the sampling config (temperature/top_k) together with thinking, not separately.

## Phase 3: better testing before submit

* [ ] **#7 Wrong or incomplete fixes** (fastapi_14986, requests_7427, fastapi_14356): after the last edit,
  re-run the repro **plus one edge case** and the related test file before `submit_patch`
  (v1: 5 tasks edited and never tested after the last edit).
* [ ] Never submit an empty patch while budget remains (rich_3064 gave up with an empty patch).

## Phase 4: better search (RAG)

* [ ] **#8 Wrong file on vague issues** (rich_3935, rich_3067, fastapi_14583): ranked file search (embeddings are
  already in `data/embeddings/`; the graph tools had 0 calls in v1).

## Phase 5: agent design (sub-agents / skills)

* [ ] **#11** `agent/skills/*` and `agent/sub_agents/code_analyzer.yaml` are not referenced by `agent.yaml`,
  so they are never packed: wire them in or delete them.
* [ ] Try a sub-agent only for an issue that is still open after Phases 1–4 (e.g. a localization or
  review sub-agent).
* [ ] Decide whether `edit_file` and the 3 graph tools can be detached (does calling an unattached tool lose
  the turn or the patch? test with a 1-task config).

## Future: fine-tuning (last; fixes whatever is left)

* [ ] **#5 Loops / repeated actions**: SFT on short, non-repeating trajectories.
* [ ] **#7 Reasoning quality** (fastapi_14605 7-file change, 13207, 11355, 14986): SFT, then GRPO with the 1/0
  resolve reward.
* [ ] **#4 fallback**: if heredoc edits still break, LoRA on the harness's tool-call format.
* [ ] **#10 Planning**, if thinking-on doesn't fix it.
* SFT seeds so far: the 4 resolved v1 trajectories (requests_7433, rich_3518, rich_3882, rich_3905), plus
  rich_3454 and rich_3006 with the edit landed.
* Risk: LoRA × W4A16 instability (G§3 #14).

## Open questions

* [ ] Model or vLLM 0.19.1 parser breaking the `edit_file` args? Replay rich_3454 call 4 against
  `/v1/completions` with `skip_special_tokens=false`.
* [ ] Kaggle's public-task Docker sandbox injects the highest wheel, starlette 1.6.0, so the old fastapi public
  tasks likely break there too. It only matters if hidden tasks are similar. Check with LB feedback.
* [ ] 12 h cap: 116 tasks × 6 min is at the limit if every task runs to its cap. Measure the real per-task time on Kaggle.
