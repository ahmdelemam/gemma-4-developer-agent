# Run digest: v8c2_fail21

- description: phase 2b: find_code v2 (installs /tmp/find_code.py for later run_command searches, state header with git diff + earlier searches, skips .adk_exec); read top 2-3; temp 0.5, max_output 4096; scorer adk-submission 0.2.12 · status done · created 2026-10-01T09:36:00+00:00
- budget: {'timeout_seconds': 120, 'max_tool_calls': 40, 'max_time_minutes': 6, 'max_turns': 60} · compaction: {'interval': 5, 'overlap': 2, 'token_threshold': 14336, 'retention': 5}
- env: GPU 0: NVIDIA A100-SXM4-40GB (UUID: GPU- · max_model_len 32768 · versions {'vllm': '0.19.1', 'swegemma': '0.2.7', 'adk_submission': '0.2.12', 'google.adk': '1.36.1', 'litellm': '?', 'torch': '2.10.0+cu128'}
- **resolved 4/21 (19%)** · 1 task = 4.8 pts on this set

## Funnel
| stage | tasks | % |
|---|---|---|
| gold file appeared in any tool output | 18 | 86% |
| gold file opened/edited | 15 | 71% |
| non-empty patch | 17 | 81% |
| patch touches a gold file | 12 | 57% |
| called submit_patch | 21 | 100% |
| resolved | 4 | 19% |

## Primary failure labels (rule-based — confirm by reading digests)
| label | tasks | ids |
|---|---|---|
| wrong-file | 5 | fastapi_13920, fastapi_14430, rich_3935, fastapi_14605, fastapi_14583 |
| resolved | 4 | fastapi_15588, fastapi_14458, fastapi_13207, rich_3067 |
| wrong-fix (target tests fail) | 4 | fastapi_14986, fastapi_14258, fastapi_9753, rich_3718 |
| no-patch (never edited) | 2 | fastapi_11355, rich_3064 |
| malformed-tool-call-loop | 2 | fastapi_9555, rich_3105 |
| suspect-preexisting-test-failure (verify with gold patch) | 2 | requests_6629, requests_6589 |
| regression (only non-target tests fail) | 1 | fastapi_14479 |
| wrong-fix + regression | 1 | fastapi_14356 |

## Secondary tags
undeclared-tool-call: 19, compacted: 16, identical-call-streak: 8, late-first-edit: 8, gold-file-never-opened: 6, no-tests-after-last-edit: 5, malformed-calls: 3, was: regression (only non-target tests fail): 2

## By repo
| repo | tasks | resolved | primary labels |
|---|---|---|---|
| Textualize/rich | 5 | 1 | wrong-fix 1, wrong-file 1, malformed-tool-call-loop 1, resolved 1, no-patch 1 |
| fastapi/fastapi | 14 | 3 | wrong-file 4, resolved 3, wrong-fix 3, regression 1, no-patch 1, malformed-tool-call-loop 1, wrong-fix + regression 1 |
| psf/requests | 2 | 0 | suspect-preexisting-test-failure 2 |

## Mechanics
- malformed tool calls: 33/622 emitted (5%) in 5 tasks; recovered afterwards in 4/5
- malformed rate by tool: run_skill_script 0/23, read_file 32/160, run_command 1/411, get_status 0/7, submit_patch 0/21
- malformation shapes: value-split-into-bogus-keys 32, next-arg-glued-into-filepath 1
- responses with visible reasoning/text: 17/643
- tasks with identical-call streak ≥3: 8 · with a 2-3 action cycle ≥3 reps: 0
- edits: 17/21 tasks tried an edit, 17 landed one; 24/26 edit calls applied; first edit at call ≥ 30 in 8 tasks
- back-to-back identical calls: 109 · streaks of 3+: 11 in 8 tasks · ended by compaction 5, submit 3, budget warning 2, self 1
- near-duplicate consecutive calls (same tool, ≥ 80% similar): 110 · scratch scripts written before the first edit: 140
- model time after submit_patch: 96.6s over 22 calls; over 30 s: none
- compaction summaries built from agent history: 0/28 (the rest saw only the task prompt or a previous summary)
- agent tool results containing a known sandbox env error: 0 in 0 tasks ()
- hidden tests that likely fail regardless of the patch (fail with an empty patch, or in 2+ tasks):
  - `tests/test_requests.py::TestPreparingURLs::test_redirecting_to_bad_url[http://localhost:-1-InvalidURL]` in requests_6629, requests_6589

## End reasons
submitted: 21

## Per task
| task | res | primary | end | tools cnt/emit/bad | llm | wall s | 1st edit | edits ok | tests (after edit) | max ptok | comp | gold→agent files |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fastapi_13207 | ✅ | resolved | submitted | 38/39/0 | 43 | 164.4 | 30 | 1/3 | 1 (1) | 15866 | 3 | v2.py → v2.py |
| fastapi_14458 | ✅ | resolved | submitted | 17/18/0 | 20 | 102.3 | 5 | 3/3 | 2 (2) | 14640 | 1 | models.py → models.py |
| fastapi_15588 | ✅ | resolved | submitted | 14/16/1 | 18 | 96.4 | 7 | 2/2 | 4 (1) | 14827 | 1 | sse.py → sse.py |
| rich_3067 | ✅ | resolved | submitted | 17/18/0 | 19 | 85.9 | 11 | 1/1 | 1 (1) | 12915 | 0 | highlighter.py → highlighter.py |
| fastapi_9555 | ❌ | malformed-tool-call-loop | submitted | 40/43/23 | 50 | 179.3 | None | 0/0 | 0 (0) | 18065 | 6 | models.py → ∅ |
| rich_3105 | ❌ | malformed-tool-call-loop | submitted | 33/34/4 | 36 | 82.7 | None | 0/0 | 1 (0) | 15399 | 1 | _export_format.py → ∅ |
| fastapi_11355 | ❌ | no-patch (never edited) | submitted | 39/40/0 | 42 | 86.9 | None | 0/0 | 0 (0) | 14344 | 1 | utils.py → ∅ |
| rich_3064 | ❌ | no-patch (never edited) | submitted | 34/35/0 | 37 | 124.1 | None | 0/0 | 4 (0) | 14397 | 1 | markdown.py → ∅ |
| fastapi_14479 | ❌ | regression (only non-target tests fail) | submitted | 11/13/1 | 14 | 53.7 | 3 | 1/1 | 3 (3) | 12590 | 0 | utils.py → utils.py |
| requests_6589 | ❌ | suspect-preexisting-test-failure (verify with gold patch) | submitted | 19/20/0 | 21 | 85.2 | 14 | 1/1 | 1 (1) | 9042 | 0 | utils.py → utils.py |
| requests_6629 | ❌ | suspect-preexisting-test-failure (verify with gold patch) | submitted | 10/12/0 | 13 | 104.4 | 5 | 1/1 | 1 (1) | 10495 | 0 | exceptions.py → exceptions.py |
| fastapi_13920 | ❌ | wrong-file | submitted | 30/32/0 | 34 | 129.6 | 18 | 2/2 | 0 (0) | 14605 | 1 | utils.py → shared.py |
| fastapi_14430 | ❌ | wrong-file | submitted | 35/36/0 | 38 | 207.4 | 31 | 2/2 | 0 (0) | 14935 | 1 | v2.py → shared.py |
| fastapi_14583 | ❌ | wrong-file | submitted | 33/34/0 | 37 | 96.9 | 31 | 1/1 | 1 (1) | 14498 | 2 | utils.py,routing.py → v1.py |
| fastapi_14605 | ❌ | wrong-file | submitted | 39/40/0 | 42 | 70.8 | 39 | 1/1 | 0 (0) | 14619 | 1 | utils.py,exceptions.py,utils.py,params.py,routing.py,temp_pydantic_v1_params.py,utils.py → fastapi_deprecation.py |
| rich_3935 | ❌ | wrong-file | submitted | 39/40/0 | 42 | 172.5 | 35 | 1/1 | 1 (1) | 14744 | 1 | table.py → padding.py |
| fastapi_14258 | ❌ | wrong-fix (target tests fail) | submitted | 17/19/0 | 20 | 60.9 | 12 | 1/1 | 2 (1) | 12292 | 0 | routing.py → routing.py |
| fastapi_14986 | ❌ | wrong-fix (target tests fail) | submitted | 16/18/0 | 20 | 67.7 | 9 | 2/2 | 1 (1) | 14374 | 1 | applications.py,docs.py → applications.py,docs.py |
| fastapi_9753 | ❌ | wrong-fix (target tests fail) | submitted | 38/39/0 | 44 | 177.6 | 35 | 2/2 | 1 (0) | 14501 | 4 | models.py → models.py |
| rich_3718 | ❌ | wrong-fix (target tests fail) | submitted | 36/38/0 | 40 | 109.4 | 33 | 1/1 | 1 (1) | 14540 | 1 | panel.py → panel.py |
| fastapi_14356 | ❌ | wrong-fix + regression | submitted | 37/38/4 | 41 | 130.7 | 37 | 1/1 | 0 (0) | 15337 | 2 | utils.py → utils.py |

## Aggregates
- mean tool_calls_emitted: 29.6
- mean malformed_calls: 1.6
- mean llm_calls: 32.0
- mean wall_s: 113.8
- mean llm_s: 85.6
- mean tool_s: 7.6
- mean first_edit_call: 20.9
- mean edits: 1.2
- mean edit_errors: 1.2
- mean tests_run: 1.2
- mean max_prompt_tokens: 14144.0
- mean compactions: 1.3
- mean no_tool_turns: 1.0
- action mix (all tasks): read_file=160, write-scratch=148, search=133, run-script=52, test=25, edit=25, run_skill_script=23, submit_patch=21, compile=15, get_status=7, git-log=7, git-status=2, view=2, other=1, write-source=1

## Most common tool errors
- 35× run_command: CommandError: [exit=1]
- 9× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+439 chars]
- 3× run_command: CommandError: File "<string>", line 1 from fastapi.testclient import T …[+438 chars]
- 2× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+437 chars]
- 2× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+438 chars]
- 2× run_command: CommandError: Traceback (most recent call last): File "<string>", line …[+326 chars]
- 1× run_command: CommandError: Failed to raise error when including router into itself  …[+64 chars]
- 1× read_file: FileReadError: Source path /workspace/fastapi/dependencies/utils.py`,s …[+60 chars]
- 1× run_command: CommandError: ERROR: file or directory not found: tests/test_dependenc …[+181 chars]
- 1× run_command: CommandError: File "<string>", line 1 from functools import partial; i …[+437 chars]
- 1× run_skill_script: Argument 'skill_name' is required.
- 1× run_command: Invoking `run_command()` failed as the following mandatory input param …[+134 chars]

## Time: sum wall 2389s for 21 tasks · cap 360s/task · tasks using >80% of cap: 0

Per-task digests: `analysis/tasks/<instance_id>.md` (timeline, patches, failing tests).
