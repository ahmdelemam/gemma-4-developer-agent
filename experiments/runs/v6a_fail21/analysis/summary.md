# Run digest: v6a_fail21

- description: phase 4a: get_code_neighbors in LOCATE (caller rule, <=3 calls), no similar/subgraph; on top of 3b, temp 0.5 · status done · created 2026-09-30T17:55:11+00:00
- budget: {'timeout_seconds': 120, 'max_tool_calls': 40, 'max_time_minutes': 6, 'max_turns': 60} · compaction: {'interval': 5, 'overlap': 2, 'token_threshold': 14336, 'retention': 5}
- env: GPU 0: NVIDIA A100-SXM4-40GB (UUID: GPU- · max_model_len 32768 · versions {'vllm': '0.19.1', 'swegemma': '0.2.7', 'adk_submission': '0.2.11', 'google.adk': '1.36.1', 'litellm': '?', 'torch': '2.10.0+cu128'}
- **resolved 5/21 (24%)** · 1 task = 4.8 pts on this set

## Funnel
| stage | tasks | % |
|---|---|---|
| gold file appeared in any tool output | 19 | 90% |
| gold file opened/edited | 17 | 81% |
| non-empty patch | 18 | 86% |
| patch touches a gold file | 16 | 76% |
| called submit_patch | 19 | 90% |
| resolved | 5 | 24% |

## Primary failure labels (rule-based — confirm by reading digests)
| label | tasks | ids |
|---|---|---|
| resolved | 5 | fastapi_14458, fastapi_9753, fastapi_9555, rich_3067, rich_3064 |
| wrong-fix (target tests fail) | 4 | fastapi_15588, fastapi_14258, fastapi_13920, rich_3718 |
| incomplete-fix (missed gold files) | 2 | fastapi_14986, fastapi_14605 |
| regression (only non-target tests fail) | 2 | fastapi_14479, fastapi_13207 |
| no-patch (never edited) | 2 | fastapi_14430, rich_3105 |
| wrong-file | 2 | rich_3935, fastapi_14583 |
| suspect-preexisting-test-failure (verify with gold patch) | 2 | requests_6629, requests_6589 |
| budget-exhausted-before-edit (tool-limit) | 1 | fastapi_11355 |
| wrong-fix + regression | 1 | fastapi_14356 |

## Secondary tags
compacted: 15, late-first-edit: 10, no-tests-after-last-edit: 9, identical-call-streak: 6, gold-file-never-opened: 4, edit-failures: 2, malformed-calls: 2, was: regression (only non-target tests fail): 2, action-cycle period 2: 1, nudged: 1

## By repo
| repo | tasks | resolved | primary labels |
|---|---|---|---|
| Textualize/rich | 5 | 2 | resolved 2, wrong-fix 1, wrong-file 1, no-patch 1 |
| fastapi/fastapi | 14 | 3 | wrong-fix 3, resolved 3, incomplete-fix 2, regression 2, budget-exhausted-before-edit 1, no-patch 1, wrong-fix + regression 1, wrong-file 1 |
| psf/requests | 2 | 0 | suspect-preexisting-test-failure 2 |

## Mechanics
- malformed tool calls: 25/715 emitted (3%) in 2 tasks; recovered afterwards in 1/2
- malformed rate by tool: run_command 0/528, read_file 4/135, get_status 0/6, submit_patch 0/21, get_code_neighbors 0/4, edit_file 21/21
- malformation shapes: backtick-then-next-key-inline 21, next-arg-glued-into-filepath 4
- thinking: 1/763 model calls carried thoughts (0%) · 11 completion tokens per task on thinking calls · mean model seconds per task 116.8
- responses with visible reasoning/text: 19/736
- tasks with identical-call streak ≥3: 6 · with a 2-3 action cycle ≥3 reps: 1
- edits: 19/21 tasks tried an edit, 18 landed one; 40/75 edit calls applied; first edit at call ≥ 30 in 9 tasks
- back-to-back identical calls: 81 · streaks of 3+: 7 in 6 tasks · ended by compaction 4, submit 2, self 1
- near-duplicate consecutive calls (same tool, ≥ 80% similar): 136 · scratch scripts written before the first edit: 163
- model time after submit_patch: 264.6s over 25 calls; over 30 s: rich_3935 183.9s
- compaction summaries built from agent history: 1/27 (the rest saw only the task prompt or a previous summary)
- agent tool results containing a known sandbox env error: 0 in 0 tasks ()
- hidden tests that likely fail regardless of the patch (fail with an empty patch, or in 2+ tasks):
  - `tests/test_requests.py::TestPreparingURLs::test_redirecting_to_bad_url[http://localhost:-1-InvalidURL]` in requests_6629, requests_6589

## End reasons
submitted: 19, tool-limit: 1, stopped-without-submit: 1

## Per task
| task | res | primary | end | tools cnt/emit/bad | llm | wall s | 1st edit | edits ok | tests (after edit) | max ptok | comp | gold→agent files |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fastapi_14458 | ✅ | resolved | submitted | 30/31/0 | 34 | 184.4 | 17 | 3/4 | 5 (4) | 15549 | 2 | models.py → models.py |
| fastapi_9555 | ✅ | resolved | stopped-without-submit | 37/58/21 | 62 | 371.0 | 7 | 1/22 | 1 (1) | 18157 | 4 | models.py → models.py |
| fastapi_9753 | ✅ | resolved | submitted | 36/37/0 | 41 | 198.4 | 25 | 4/6 | 3 (1) | 16998 | 3 | models.py → models.py |
| rich_3064 | ✅ | resolved | submitted | 34/36/0 | 40 | 192.3 | 32 | 1/1 | 2 (2) | 14705 | 2 | markdown.py → markdown.py |
| rich_3067 | ✅ | resolved | submitted | 37/38/0 | 40 | 116.2 | 8 | 12/14 | 0 (0) | 14664 | 1 | highlighter.py → highlighter.py |
| fastapi_11355 | ❌ | budget-exhausted-before-edit (tool-limit) | tool-limit | 40/40/0 | 41 | 44.7 | None | 0/0 | 0 (0) | 9199 | 0 | utils.py → ∅ |
| fastapi_14605 | ❌ | incomplete-fix (missed gold files) | submitted | 31/32/0 | 34 | 90.8 | 19 | 4/6 | 0 (0) | 14656 | 1 | utils.py,exceptions.py,utils.py,params.py,routing.py,temp_pydantic_v1_params.py,utils.py → exceptions.py,temp_pydantic_v1_params.py |
| fastapi_14986 | ❌ | incomplete-fix (missed gold files) | submitted | 38/39/0 | 41 | 112.4 | 31 | 1/6 | 0 (0) | 14564 | 1 | applications.py,docs.py → applications.py |
| fastapi_14430 | ❌ | no-patch (never edited) | submitted | 40/42/0 | 44 | 223.7 | 41 | 0/1 | 0 (0) | 14460 | 1 | v2.py → ∅ |
| rich_3105 | ❌ | no-patch (never edited) | submitted | 39/40/0 | 42 | 72.8 | None | 0/0 | 0 (0) | 16770 | 1 | _export_format.py → ∅ |
| fastapi_13207 | ❌ | regression (only non-target tests fail) | submitted | 39/42/0 | 45 | 152.4 | 32 | 3/4 | 0 (0) | 14566 | 2 | v2.py → v2.py |
| fastapi_14479 | ❌ | regression (only non-target tests fail) | submitted | 9/11/0 | 12 | 50.4 | 2 | 1/1 | 1 (1) | 12132 | 0 | utils.py → utils.py |
| requests_6589 | ❌ | suspect-preexisting-test-failure (verify with gold patch) | submitted | 9/11/0 | 12 | 73.4 | 6 | 1/1 | 1 (1) | 8538 | 0 | utils.py → utils.py |
| requests_6629 | ❌ | suspect-preexisting-test-failure (verify with gold patch) | submitted | 23/24/0 | 25 | 187.9 | 16 | 1/1 | 2 (2) | 13875 | 0 | exceptions.py → exceptions.py |
| fastapi_14583 | ❌ | wrong-file | submitted | 36/37/4 | 40 | 101.6 | 34 | 1/1 | 0 (0) | 15350 | 2 | utils.py,routing.py → utils.py |
| rich_3935 | ❌ | wrong-file | submitted | 38/39/0 | 41 | 354.9 | 30 | 1/1 | 0 (0) | 14393 | 1 | table.py → padding.py |
| fastapi_13920 | ❌ | wrong-fix (target tests fail) | submitted | 38/39/0 | 40 | 86.7 | 34 | 1/1 | 0 (0) | 13531 | 0 | utils.py → utils.py |
| fastapi_14258 | ❌ | wrong-fix (target tests fail) | submitted | 15/17/0 | 18 | 53.5 | 10 | 1/1 | 1 (1) | 11112 | 0 | routing.py → routing.py |
| fastapi_15588 | ❌ | wrong-fix (target tests fail) | submitted | 23/25/0 | 27 | 125.4 | 18 | 2/2 | 7 (1) | 15186 | 1 | sse.py → sse.py |
| rich_3718 | ❌ | wrong-fix (target tests fail) | submitted | 39/40/0 | 45 | 140.9 | 40 | 1/1 | 0 (0) | 15842 | 4 | panel.py → panel.py |
| fastapi_14356 | ❌ | wrong-fix + regression | submitted | 35/37/0 | 39 | 121.5 | 31 | 1/1 | 0 (0) | 14339 | 1 | utils.py → utils.py |

## Aggregates
- mean tool_calls_emitted: 34.0
- mean malformed_calls: 1.2
- mean llm_calls: 36.3
- mean wall_s: 145.5
- mean llm_s: 116.8
- mean tool_s: 8.7
- mean first_edit_call: 22.8
- mean edits: 3.6
- mean edit_errors: 3.6
- mean tests_run: 1.1
- mean max_prompt_tokens: 14218.4
- mean compactions: 1.3
- mean no_tool_turns: 1.0
- action mix (all tasks): search=231, write-scratch=178, read_file=135, edit=41, test=23, submit_patch=21, edit_file=21, compile=18, run-script=17, edit-script=13, get_status=6, get_code_neighbors=4, git-status=3, git-log=2, git-show=1, view=1

## Most common tool errors
- 39× run_command: CommandError: [exit=1]
- 20× edit_file: Invoking `edit_file()` failed as the following mandatory input paramet …[+135 chars]
- 13× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+439 chars]
- 10× run_command: CommandError: Traceback (most recent call last): File "<stdin>", line  …[+248 chars]
- 4× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+438 chars]
- 2× run_command: CommandError: [exit=123]
- 2× run_command: CommandError: AssertionError: [exit=1] AssertionError:
- 2× read_file: FileReadError: Source path /workspace/fastapi/utils.py`,start_line:1 n …[+32 chars]
- 1× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+440 chars]
- 1× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+306 chars]
- 1× run_command: CommandError: ERROR: file or directory not found: tests/test_dependenc …[+100 chars]
- 1× run_command: CommandError: ==================================== ERRORS ============ …[+439 chars]

## Time: sum wall 3055s for 21 tasks · cap 360s/task · tasks using >80% of cap: 2

Per-task digests: `analysis/tasks/<instance_id>.md` (timeline, patches, failing tests).
