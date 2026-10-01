# Run digest: v4a_fail21

- description: phase 3a: temperature 0.5, top_k 40, thoughts off, rest as v2 · status done · created 2026-09-28T12:23:05+00:00
- budget: {'timeout_seconds': 120, 'max_tool_calls': 40, 'max_time_minutes': 6, 'max_turns': 60} · compaction: {'interval': 5, 'overlap': 2, 'token_threshold': 14336, 'retention': 5}
- env: GPU 0: NVIDIA A100-SXM4-40GB (UUID: GPU- · max_model_len 32768 · versions {'vllm': '0.19.1', 'swegemma': '0.2.7', 'adk_submission': '0.2.11', 'google.adk': '1.36.1', 'litellm': '?', 'torch': '2.10.0+cu128'}
- **resolved 5/21 (24%)** · 1 task = 4.8 pts on this set

## Funnel
| stage | tasks | % |
|---|---|---|
| gold file appeared in any tool output | 19 | 90% |
| gold file opened/edited | 16 | 76% |
| non-empty patch | 18 | 86% |
| patch touches a gold file | 15 | 71% |
| called submit_patch | 20 | 95% |
| resolved | 5 | 24% |

## Primary failure labels (rule-based — confirm by reading digests)
| label | tasks | ids |
|---|---|---|
| resolved | 5 | fastapi_14458, fastapi_9555, fastapi_13207, rich_3718, rich_3067 |
| wrong-fix (target tests fail) | 4 | fastapi_15588, fastapi_14986, fastapi_14258, rich_3064 |
| wrong-file | 3 | fastapi_13920, rich_3935, fastapi_14583 |
| no-patch (never edited) | 2 | fastapi_11355, rich_3105 |
| suspect-preexisting-test-failure (verify with gold patch) | 2 | requests_6629, requests_6589 |
| regression (only non-target tests fail) | 1 | fastapi_14479 |
| broken-code (syntax/import/collection error) | 1 | fastapi_9753 |
| budget-exhausted-before-edit (time-limit) | 1 | fastapi_14430 |
| wrong-fix + regression | 1 | fastapi_14356 |
| incomplete-fix (missed gold files) | 1 | fastapi_14605 |

## Secondary tags
compacted: 16, late-first-edit: 10, no-tests-after-last-edit: 10, identical-call-streak: 5, gold-file-never-opened: 5, edit-failures: 3, malformed-calls: 3, was: regression (only non-target tests fail): 2

## By repo
| repo | tasks | resolved | primary labels |
|---|---|---|---|
| Textualize/rich | 5 | 2 | resolved 2, wrong-file 1, no-patch 1, wrong-fix 1 |
| fastapi/fastapi | 14 | 3 | wrong-fix 3, resolved 3, wrong-file 2, regression 1, no-patch 1, broken-code 1, budget-exhausted-before-edit 1, wrong-fix + regression 1, incomplete-fix 1 |
| psf/requests | 2 | 0 | suspect-preexisting-test-failure 2 |

## Mechanics
- malformed tool calls: 7/643 emitted (1%) in 3 tasks; recovered afterwards in 2/3
- malformed rate by tool: run_command 0/452, read_file 4/157, get_status 0/11, submit_patch 0/20, edit_file 3/3
- malformation shapes: next-arg-glued-into-filepath 4, backtick-then-next-key-inline 3
- responses with visible reasoning/text: 17/663
- tasks with identical-call streak ≥3: 5 · with a 2-3 action cycle ≥3 reps: 0
- edits: 18/21 tasks tried an edit, 17 landed one; 28/41 edit calls applied; first edit at call ≥ 30 in 8 tasks
- back-to-back identical calls: 66 · streaks of 3+: 5 in 5 tasks · ended by budget warning 2, compaction 2, self 1
- near-duplicate consecutive calls (same tool, ≥ 80% similar): 124 · scratch scripts written before the first edit: 155
- model time after submit_patch: 71.7s over 21 calls; over 30 s: none
- compaction summaries built from agent history: 0/26 (the rest saw only the task prompt or a previous summary)
- agent tool results containing a known sandbox env error: 0 in 0 tasks ()
- hidden tests that likely fail regardless of the patch (fail with an empty patch, or in 2+ tasks):
  - `tests/test_requests.py::TestPreparingURLs::test_redirecting_to_bad_url[http://localhost:-1-InvalidURL]` in requests_6629, requests_6589

## End reasons
submitted: 20, time-limit: 1

## Per task
| task | res | primary | end | tools cnt/emit/bad | llm | wall s | 1st edit | edits ok | tests (after edit) | max ptok | comp | gold→agent files |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fastapi_13207 | ✅ | resolved | submitted | 39/40/0 | 43 | 170.3 | 24 | 0/3 | 1 (0) | 14722 | 2 | v2.py → v2.py |
| fastapi_14458 | ✅ | resolved | submitted | 14/16/0 | 17 | 85.2 | 6 | 3/3 | 0 (0) | 12596 | 0 | models.py → models.py |
| fastapi_9555 | ✅ | resolved | submitted | 21/26/3 | 29 | 169.6 | 14 | 1/4 | 3 (3) | 16729 | 2 | models.py → models.py |
| rich_3067 | ✅ | resolved | submitted | 38/39/0 | 41 | 132.2 | 34 | 1/1 | 1 (1) | 14447 | 1 | highlighter.py → highlighter.py |
| rich_3718 | ✅ | resolved | submitted | 36/37/0 | 41 | 119.4 | 36 | 2/2 | 0 (0) | 15848 | 3 | panel.py → panel.py |
| fastapi_9753 | ❌ | broken-code (syntax/import/collection error) | submitted | 32/33/0 | 37 | 178.5 | 27 | 2/3 | 0 (0) | 14604 | 3 | models.py → models.py |
| fastapi_14430 | ❌ | budget-exhausted-before-edit (time-limit) | time-limit | 33/34/1 | 36 | 364.4 | None | 0/0 | 0 (0) | 18626 | 2 | v2.py → ∅ |
| fastapi_14605 | ❌ | incomplete-fix (missed gold files) | submitted | 34/35/0 | 37 | 114.8 | 19 | 4/5 | 0 (0) | 14613 | 1 | utils.py,exceptions.py,utils.py,params.py,routing.py,temp_pydantic_v1_params.py,utils.py → exceptions.py,routing.py |
| fastapi_11355 | ❌ | no-patch (never edited) | submitted | 37/38/0 | 40 | 190.4 | None | 0/0 | 0 (0) | 14591 | 1 | utils.py → ∅ |
| rich_3105 | ❌ | no-patch (never edited) | submitted | 36/37/0 | 40 | 69.3 | None | 0/0 | 0 (0) | 17033 | 2 | _export_format.py → ∅ |
| fastapi_14479 | ❌ | regression (only non-target tests fail) | submitted | 5/7/0 | 8 | 39.9 | 2 | 1/1 | 0 (0) | 10882 | 0 | utils.py → utils.py |
| requests_6589 | ❌ | suspect-preexisting-test-failure (verify with gold patch) | submitted | 11/13/0 | 14 | 72.7 | 7 | 1/1 | 1 (1) | 9417 | 0 | utils.py → utils.py |
| requests_6629 | ❌ | suspect-preexisting-test-failure (verify with gold patch) | submitted | 16/18/0 | 19 | 143.0 | 8 | 1/1 | 4 (4) | 11120 | 0 | exceptions.py → exceptions.py |
| fastapi_13920 | ❌ | wrong-file | submitted | 36/37/0 | 39 | 108.5 | 34 | 1/1 | 0 (0) | 14347 | 1 | utils.py → shared.py |
| fastapi_14583 | ❌ | wrong-file | submitted | 36/38/0 | 41 | 133.5 | 33 | 2/2 | 0 (0) | 15999 | 2 | utils.py,routing.py → main.py,shared.py |
| rich_3935 | ❌ | wrong-file | submitted | 34/36/0 | 38 | 163.9 | 33 | 1/1 | 0 (0) | 14363 | 1 | table.py → padding.py |
| fastapi_14258 | ❌ | wrong-fix (target tests fail) | submitted | 20/22/0 | 23 | 76.5 | 8 | 2/4 | 2 (2) | 12479 | 0 | routing.py → routing.py |
| fastapi_14986 | ❌ | wrong-fix (target tests fail) | submitted | 36/37/0 | 39 | 86.4 | 30 | 2/5 | 0 (0) | 14564 | 1 | applications.py,docs.py → applications.py,docs.py |
| fastapi_15588 | ❌ | wrong-fix (target tests fail) | submitted | 22/24/0 | 26 | 122.3 | 17 | 2/2 | 8 (2) | 16121 | 1 | sse.py → sse.py |
| rich_3064 | ❌ | wrong-fix (target tests fail) | submitted | 37/38/3 | 41 | 133.5 | 36 | 1/1 | 0 (0) | 15280 | 2 | markdown.py → markdown.py |
| fastapi_14356 | ❌ | wrong-fix + regression | submitted | 36/38/0 | 40 | 90.2 | 32 | 1/1 | 1 (1) | 14803 | 1 | utils.py → utils.py |

## Aggregates
- mean tool_calls_emitted: 30.6
- mean malformed_calls: 0.3
- mean llm_calls: 32.8
- mean wall_s: 131.6
- mean llm_s: 104.5
- mean tool_s: 7.5
- mean first_edit_call: 22.2
- mean edits: 2.0
- mean edit_errors: 2.0
- mean tests_run: 1.0
- mean max_prompt_tokens: 14437.3
- mean compactions: 1.2
- mean no_tool_turns: 1.0
- action mix (all tasks): search=196, write-scratch=159, read_file=157, edit=38, compile=22, test=21, submit_patch=20, run-script=14, get_status=11, edit_file=3, git-status=1, other=1

## Most common tool errors
- 13× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+439 chars]
- 10× run_command: CommandError: [exit=1]
- 6× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+438 chars]
- 5× run_command: CommandError: Traceback (most recent call last): File "<stdin>", line  …[+248 chars]
- 3× edit_file: Invoking `edit_file()` failed as the following mandatory input paramet …[+135 chars]
- 3× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+437 chars]
- 2× read_file: FileReadError: Source path /workspace/rich/markdown.py\",start_line:25 …[+35 chars]
- 1× run_command: CommandError: /bin/bash: line 1: read_file: command not found [exit=12 …[+50 chars]
- 1× run_command: CommandError: File "/tmp/swegemma_sandbox_4c1d5f69-e4b_89xva4kg/tmp/re …[+392 chars]
- 1× run_command: CommandError: AsyncCallDep class is_coroutine_callable: True GenCallDe …[+370 chars]
- 1× read_file: FileReadError: Source path /workspace/fastapi/_compat/shared.py`,start …[+43 chars]
- 1× run_command: CommandError: ERROR: file or directory not found: fastapi/tests/test_d …[+116 chars]

## Time: sum wall 2764s for 21 tasks · cap 360s/task · tasks using >80% of cap: 1

Per-task digests: `analysis/tasks/<instance_id>.md` (timeline, patches, failing tests).
