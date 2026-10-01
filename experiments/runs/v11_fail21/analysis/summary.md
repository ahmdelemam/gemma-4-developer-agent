# Run digest: v11_fail21

- description: v11: 6-min cap; verify: baseline whole files, rename filter, repro on original code, callers + nearby messages, skip sweeping co-change commits; find_code dead-end memory; repro asserts, no python -c · status done · created 2026-10-01T17:57:15+00:00
- budget: {'timeout_seconds': 120, 'max_tool_calls': 40, 'max_time_minutes': 6, 'max_turns': 60} · compaction: {'interval': 5, 'overlap': 2, 'token_threshold': 14336, 'retention': 5}
- env: GPU 0: NVIDIA A100-SXM4-40GB (UUID: GPU- · max_model_len 32768 · versions {'vllm': '0.19.1', 'swegemma': '0.2.7', 'adk_submission': '0.2.12', 'google.adk': '1.36.1', 'litellm': '?', 'torch': '2.10.0+cu128'}
- **resolved 7/21 (33%)** · 1 task = 4.8 pts on this set

## Funnel
| stage | tasks | % |
|---|---|---|
| gold file appeared in any tool output | 19 | 90% |
| gold file opened/edited | 18 | 86% |
| non-empty patch | 17 | 81% |
| patch touches a gold file | 16 | 76% |
| called submit_patch | 16 | 76% |
| resolved | 7 | 33% |

## Primary failure labels (rule-based — confirm by reading digests)
| label | tasks | ids |
|---|---|---|
| resolved | 7 | fastapi_14458, fastapi_9753, fastapi_9555, fastapi_13207, fastapi_14356, rich_3718, rich_3067 |
| wrong-fix (target tests fail) | 5 | fastapi_15588, fastapi_14986, fastapi_14258, fastapi_13920, fastapi_11355 |
| budget-exhausted-before-edit (time-limit) | 2 | fastapi_14430, rich_3935 |
| suspect-preexisting-test-failure (verify with gold patch) | 2 | requests_6629, requests_6589 |
| regression (only non-target tests fail) | 1 | fastapi_14479 |
| incomplete-fix (missed gold files) | 1 | fastapi_14605 |
| wrong-file | 1 | fastapi_14583 |
| no-patch (never edited) | 1 | rich_3105 |
| no-patch (edits reverted or never made) | 1 | rich_3064 |

## Secondary tags
undeclared-tool-call: 20, compacted: 19, late-first-edit: 6, gold-file-never-opened: 3, edit-failures: 2, no-tests-after-last-edit: 2, was: regression (only non-target tests fail): 2, identical-call-streak: 1, command-timeout: 1

## By repo
| repo | tasks | resolved | primary labels |
|---|---|---|---|
| Textualize/rich | 5 | 2 | resolved 2, no-patch 2, budget-exhausted-before-edit 1 |
| fastapi/fastapi | 14 | 5 | wrong-fix 5, resolved 5, regression 1, budget-exhausted-before-edit 1, incomplete-fix 1, wrong-file 1 |
| psf/requests | 2 | 0 | suspect-preexisting-test-failure 2 |

## Mechanics
- malformed tool calls: 0/614 emitted (0%) in 0 tasks; recovered afterwards in 0/0
- malformed rate by tool: run_skill_script 0/37, read_file 0/64, run_command 0/496, submit_patch 0/16, get_status 0/1
- malformation shapes: none
- thinking: 610/665 model calls carried thoughts (92%) · 8359 completion tokens per task on thinking calls · mean model seconds per task 208.0
- responses with visible reasoning/text: 610/630
- tasks with identical-call streak ≥3: 1 · with a 2-3 action cycle ≥3 reps: 0
- edits: 18/21 tasks tried an edit, 18 landed one; 45/62 edit calls applied; first edit at call ≥ 30 in 2 tasks
- back-to-back identical calls: 6 · streaks of 3+: 1 in 1 tasks · ended by self 1
- near-duplicate consecutive calls (same tool, ≥ 80% similar): 74 · scratch scripts written before the first edit: 72
- model time after submit_patch: 25.3s over 16 calls; over 30 s: none
- compaction summaries built from agent history: 35/35 (the rest saw only the task prompt or a previous summary)
- agent tool results containing a known sandbox env error: 0 in 0 tasks ()
- hidden tests that likely fail regardless of the patch (fail with an empty patch, or in 2+ tasks):
  - `tests/test_requests.py::TestPreparingURLs::test_redirecting_to_bad_url[http://localhost:-1-InvalidURL]` in requests_6629, requests_6589

## End reasons
submitted: 16, time-limit: 3, stopped-without-submit: 2

## Per task
| task | res | primary | end | tools cnt/emit/bad | llm | wall s | 1st edit | edits ok | tests (after edit) | max ptok | comp | gold→agent files |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fastapi_13207 | ✅ | resolved | stopped-without-submit | 38/38/0 | 40 | 370.5 | 25 | 1/2 | 2 (2) | 15296 | 2 | v2.py → v2.py |
| fastapi_14356 | ✅ | resolved | submitted | 29/30/0 | 32 | 160.6 | 27 | 1/1 | 1 (1) | 14580 | 1 | utils.py → utils.py |
| fastapi_14458 | ✅ | resolved | submitted | 18/19/0 | 21 | 261.4 | 11 | 3/4 | 1 (1) | 14589 | 1 | models.py → models.py |
| fastapi_9555 | ✅ | resolved | submitted | 18/19/0 | 22 | 211.1 | 12 | 1/1 | 1 (1) | 16205 | 2 | models.py → models.py |
| fastapi_9753 | ✅ | resolved | stopped-without-submit | 22/22/0 | 25 | 370.6 | 19 | 2/2 | 2 (1) | 15260 | 3 | models.py → models.py |
| rich_3067 | ✅ | resolved | submitted | 20/21/0 | 22 | 102.2 | 17 | 1/1 | 1 (1) | 12950 | 0 | highlighter.py → highlighter.py |
| rich_3718 | ✅ | resolved | submitted | 34/35/0 | 38 | 301.6 | 30 | 2/3 | 1 (1) | 14552 | 2 | panel.py → panel.py |
| fastapi_14430 | ❌ | budget-exhausted-before-edit (time-limit) | time-limit | 18/18/0 | 20 | 363.8 | None | 0/0 | 0 (0) | 14659 | 2 | v2.py → ∅ |
| rich_3935 | ❌ | budget-exhausted-before-edit (time-limit) | time-limit | 35/35/0 | 37 | 363.4 | None | 0/0 | 0 (0) | 15610 | 2 | table.py → ∅ |
| fastapi_14605 | ❌ | incomplete-fix (missed gold files) | submitted | 40/41/0 | 44 | 236.2 | 8 | 13/17 | 0 (0) | 15653 | 2 | utils.py,exceptions.py,utils.py,params.py,routing.py,temp_pydantic_v1_params.py,utils.py → utils.py,exceptions.py,utils.py,params.py,routing.py,utils.py |
| rich_3064 | ❌ | no-patch (edits reverted or never made) | submitted | 40/42/0 | 45 | 288.0 | 12 | 2/2 | 0 (0) | 14660 | 2 | markdown.py → ∅ |
| rich_3105 | ❌ | no-patch (never edited) | submitted | 36/38/0 | 42 | 283.6 | None | 0/0 | 0 (0) | 18056 | 3 | _export_format.py → ∅ |
| fastapi_14479 | ❌ | regression (only non-target tests fail) | submitted | 30/31/0 | 34 | 287.7 | 3 | 1/1 | 15 (15) | 15517 | 2 | utils.py → utils.py |
| requests_6589 | ❌ | suspect-preexisting-test-failure (verify with gold patch) | submitted | 20/21/0 | 22 | 209.0 | 17 | 1/1 | 1 (1) | 14342 | 0 | utils.py → utils.py |
| requests_6629 | ❌ | suspect-preexisting-test-failure (verify with gold patch) | submitted | 18/19/0 | 21 | 329.4 | 7 | 1/1 | 4 (4) | 15130 | 1 | exceptions.py → exceptions.py |
| fastapi_14583 | ❌ | wrong-file | submitted | 32/33/0 | 37 | 332.6 | 26 | 3/3 | 1 (1) | 14665 | 3 | utils.py,routing.py → shared.py |
| fastapi_11355 | ❌ | wrong-fix (target tests fail) | submitted | 40/42/0 | 45 | 348.8 | 39 | 3/3 | 1 (1) | 15860 | 2 | utils.py → utils.py |
| fastapi_13920 | ❌ | wrong-fix (target tests fail) | submitted | 33/35/0 | 37 | 207.1 | 25 | 1/1 | 1 (1) | 14619 | 1 | utils.py → utils.py |
| fastapi_14258 | ❌ | wrong-fix (target tests fail) | time-limit | 32/32/0 | 33 | 370.6 | 17 | 1/1 | 2 (1) | 14601 | 1 | routing.py → routing.py |
| fastapi_14986 | ❌ | wrong-fix (target tests fail) | submitted | 28/29/0 | 32 | 332.4 | 7 | 5/15 | 2 (1) | 15993 | 2 | applications.py,docs.py → applications.py,docs.py |
| fastapi_15588 | ❌ | wrong-fix (target tests fail) | submitted | 13/14/0 | 16 | 196.2 | 7 | 3/3 | 4 (1) | 15239 | 1 | sse.py → sse.py |

## Aggregates
- mean tool_calls_emitted: 29.2
- mean malformed_calls: 0.0
- mean llm_calls: 31.7
- mean wall_s: 282.2
- mean llm_s: 208.0
- mean tool_s: 24.1
- mean first_edit_call: 17.2
- mean edits: 3.0
- mean edit_errors: 3.0
- mean tests_run: 1.9
- mean max_prompt_tokens: 15144.6
- mean compactions: 1.7
- mean no_tool_turns: 0.8
- action mix (all tasks): search=145, view=120, write-scratch=87, read_file=64, edit=62, run-script=43, test=40, run_skill_script=19, submit_patch=16, git-log=10, other=4, git-branch=2, git-diff=1, get_status=1

## Most common tool errors
- 20× run_command: CommandError: [exit=1]
- 12× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+438 chars]
- 11× run_command: CommandError: Traceback (most recent call last): File "<stdin>", line  …[+248 chars]
- 9× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+439 chars]
- 6× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+437 chars]
- 4× run_command: CommandError: /bin/bash: line 1: read_file: command not found [exit=12 …[+50 chars]
- 2× run_command: CommandError: Traceback (most recent call last): File "<string>", line …[+438 chars]
- 2× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+436 chars]
- 1× run_command: CommandError: Failed to catch circular reference! [exit=1] Failed to c …[+24 chars]
- 1× run_command: CommandError: [exit=124]
- 1× run_command: TimeoutExceeded: Command timed out after 120 seconds
- 1× run_skill_script: Skill '`swe-kit`' not found.

## Time: sum wall 5927s for 21 tasks · cap 360s/task · tasks using >80% of cap: 10

Per-task digests: `analysis/tasks/<instance_id>.md` (timeline, patches, failing tests).
