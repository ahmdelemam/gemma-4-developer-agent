# Run digest: v7a_fail21

- description: revert 4a; NOTES rule (/tmp/notes.md + cat after reset); max_output_tokens 4096; 3b CHECK; temp 0.5 · status done · created 2026-09-30T19:21:54+00:00
- budget: {'timeout_seconds': 120, 'max_tool_calls': 40, 'max_time_minutes': 6, 'max_turns': 60} · compaction: {'interval': 5, 'overlap': 2, 'token_threshold': 14336, 'retention': 5}
- env: GPU 0: NVIDIA A100-SXM4-40GB (UUID: GPU- · max_model_len 32768 · versions {'vllm': '0.19.1', 'swegemma': '0.2.7', 'adk_submission': '0.2.11', 'google.adk': '1.36.1', 'litellm': '?', 'torch': '2.10.0+cu128'}
- **resolved 5/21 (24%)** · 1 task = 4.8 pts on this set

## Funnel
| stage | tasks | % |
|---|---|---|
| gold file appeared in any tool output | 18 | 86% |
| gold file opened/edited | 15 | 71% |
| non-empty patch | 17 | 81% |
| patch touches a gold file | 14 | 67% |
| called submit_patch | 21 | 100% |
| resolved | 5 | 24% |

## Primary failure labels (rule-based — confirm by reading digests)
| label | tasks | ids |
|---|---|---|
| resolved | 5 | fastapi_14458, fastapi_9753, fastapi_9555, rich_3718, rich_3064 |
| no-patch (never edited) | 4 | fastapi_11355, fastapi_13207, rich_3105, rich_3067 |
| wrong-fix (target tests fail) | 3 | fastapi_15588, fastapi_14258, fastapi_14430 |
| wrong-file | 3 | fastapi_13920, rich_3935, fastapi_14583 |
| incomplete-fix (missed gold files) | 2 | fastapi_14986, fastapi_14605 |
| suspect-preexisting-test-failure (verify with gold patch) | 2 | requests_6629, requests_6589 |
| regression (only non-target tests fail) | 1 | fastapi_14479 |
| wrong-fix + regression | 1 | fastapi_14356 |

## Secondary tags
compacted: 16, late-first-edit: 9, no-tests-after-last-edit: 9, identical-call-streak: 6, gold-file-never-opened: 6, malformed-calls: 2, nudged: 2, was: regression (only non-target tests fail): 2, edit-failures: 1

## By repo
| repo | tasks | resolved | primary labels |
|---|---|---|---|
| Textualize/rich | 5 | 2 | resolved 2, no-patch 2, wrong-file 1 |
| fastapi/fastapi | 14 | 3 | wrong-fix 3, resolved 3, incomplete-fix 2, wrong-file 2, no-patch 2, regression 1, wrong-fix + regression 1 |
| psf/requests | 2 | 0 | suspect-preexisting-test-failure 2 |

## Mechanics
- malformed tool calls: 2/672 emitted (0%) in 2 tasks; recovered afterwards in 2/2
- malformed rate by tool: run_command 0/520, read_file 0/125, get_status 0/6, submit_patch 0/21
- malformation shapes: tool-call-as-text 2
- tool calls written as text (counted as malformed): 2 in fastapi_9753 ×1, fastapi_9555 ×1
- responses with visible reasoning/text: 22/695
- tasks with identical-call streak ≥3: 6 · with a 2-3 action cycle ≥3 reps: 0
- edits: 17/21 tasks tried an edit, 17 landed one; 27/33 edit calls applied; first edit at call ≥ 30 in 7 tasks
- back-to-back identical calls: 88 · streaks of 3+: 8 in 6 tasks · ended by compaction 4, submit 3, budget warning 1
- near-duplicate consecutive calls (same tool, ≥ 80% similar): 146 · scratch scripts written before the first edit: 161
- model time after submit_patch: 91.1s over 21 calls; over 30 s: none
- compaction summaries built from agent history: 2/25 (the rest saw only the task prompt or a previous summary)
- agent tool results containing a known sandbox env error: 0 in 0 tasks ()
- hidden tests that likely fail regardless of the patch (fail with an empty patch, or in 2+ tasks):
  - `tests/test_requests.py::TestPreparingURLs::test_redirecting_to_bad_url[http://localhost:-1-InvalidURL]` in requests_6629, requests_6589

## End reasons
submitted: 21

## Per task
| task | res | primary | end | tools cnt/emit/bad | llm | wall s | 1st edit | edits ok | tests (after edit) | max ptok | comp | gold→agent files |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fastapi_14458 | ✅ | resolved | submitted | 36/37/0 | 40 | 265.9 | 7 | 7/7 | 0 (0) | 15248 | 2 | models.py → models.py |
| fastapi_9555 | ✅ | resolved | submitted | 25/27/1 | 32 | 156.6 | 16 | 1/1 | 0 (0) | 15633 | 3 | models.py → models.py |
| fastapi_9753 | ✅ | resolved | submitted | 36/37/1 | 43 | 166.2 | 34 | 2/3 | 0 (0) | 17586 | 4 | models.py → models.py |
| rich_3064 | ✅ | resolved | submitted | 38/39/0 | 41 | 153.9 | 38 | 1/1 | 1 (0) | 14534 | 1 | markdown.py → markdown.py |
| rich_3718 | ✅ | resolved | submitted | 22/23/0 | 25 | 66.3 | 16 | 2/2 | 3 (1) | 14457 | 1 | panel.py → panel.py |
| fastapi_14605 | ❌ | incomplete-fix (missed gold files) | submitted | 38/39/0 | 41 | 86.4 | 16 | 2/2 | 0 (0) | 14352 | 1 | utils.py,exceptions.py,utils.py,params.py,routing.py,temp_pydantic_v1_params.py,utils.py → utils.py,utils.py,params.py,routing.py,temp_pydantic_v1_params.py,utils.py |
| fastapi_14986 | ❌ | incomplete-fix (missed gold files) | submitted | 37/38/0 | 40 | 84.3 | 30 | 1/4 | 0 (0) | 14420 | 1 | applications.py,docs.py → applications.py |
| fastapi_11355 | ❌ | no-patch (never edited) | submitted | 39/40/0 | 41 | 50.1 | None | 0/0 | 0 (0) | 9002 | 0 | utils.py → ∅ |
| fastapi_13207 | ❌ | no-patch (never edited) | submitted | 38/39/0 | 42 | 111.4 | None | 0/0 | 0 (0) | 16190 | 2 | v2.py → ∅ |
| rich_3067 | ❌ | no-patch (never edited) | submitted | 38/39/0 | 41 | 98.7 | None | 0/0 | 0 (0) | 14421 | 1 | highlighter.py → ∅ |
| rich_3105 | ❌ | no-patch (never edited) | submitted | 34/35/0 | 37 | 73.4 | None | 0/0 | 0 (0) | 14371 | 1 | _export_format.py → ∅ |
| fastapi_14479 | ❌ | regression (only non-target tests fail) | submitted | 7/9/0 | 10 | 47.8 | 2 | 1/1 | 1 (1) | 12589 | 0 | utils.py → utils.py |
| requests_6589 | ❌ | suspect-preexisting-test-failure (verify with gold patch) | submitted | 8/10/0 | 11 | 69.5 | 5 | 1/1 | 1 (1) | 8303 | 0 | utils.py → utils.py |
| requests_6629 | ❌ | suspect-preexisting-test-failure (verify with gold patch) | submitted | 21/22/0 | 23 | 162.0 | 9 | 1/1 | 2 (2) | 12529 | 0 | exceptions.py → exceptions.py |
| fastapi_13920 | ❌ | wrong-file | submitted | 33/35/0 | 37 | 122.7 | 27 | 2/2 | 1 (1) | 14780 | 1 | utils.py → shared.py |
| fastapi_14583 | ❌ | wrong-file | submitted | 39/40/0 | 44 | 129.1 | 40 | 1/1 | 0 (0) | 15631 | 3 | utils.py,routing.py → v1.py |
| rich_3935 | ❌ | wrong-file | submitted | 39/40/0 | 42 | 194.9 | 38 | 1/1 | 0 (0) | 14465 | 1 | table.py → padding.py |
| fastapi_14258 | ❌ | wrong-fix (target tests fail) | submitted | 18/19/0 | 20 | 64.4 | 9 | 1/3 | 1 (1) | 13199 | 0 | routing.py → routing.py |
| fastapi_14430 | ❌ | wrong-fix (target tests fail) | submitted | 35/36/0 | 38 | 228.6 | 31 | 1/1 | 1 (1) | 14539 | 1 | v2.py → v2.py |
| fastapi_15588 | ❌ | wrong-fix (target tests fail) | submitted | 28/30/0 | 32 | 125.4 | 23 | 1/1 | 5 (1) | 14489 | 1 | sse.py → sse.py |
| fastapi_14356 | ❌ | wrong-fix + regression | submitted | 36/38/0 | 40 | 114.7 | 30 | 1/1 | 0 (0) | 14613 | 1 | utils.py → utils.py |

## Aggregates
- mean tool_calls_emitted: 32.0
- mean malformed_calls: 0.1
- mean llm_calls: 34.3
- mean wall_s: 122.5
- mean llm_s: 94.8
- mean tool_s: 7.9
- mean first_edit_call: 21.8
- mean edits: 1.6
- mean edit_errors: 1.6
- mean tests_run: 0.8
- mean max_prompt_tokens: 14064.3
- mean compactions: 1.2
- mean no_tool_turns: 1.1
- action mix (all tasks): search=243, write-scratch=187, read_file=125, edit=32, submit_patch=21, run-script=18, test=16, compile=13, get_status=6, git-status=4, other=3, view=2, inplace-edit=1, git-log=1

## Most common tool errors
- 28× run_command: CommandError: [exit=1]
- 13× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+439 chars]
- 5× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+438 chars]
- 5× run_command: CommandError: Traceback (most recent call last): File "<stdin>", line  …[+248 chars]
- 2× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+437 chars]
- 2× run_command: CommandError: grep: fastapi/openapi/__pycache__/utils.cpython-313.pyc: …[+438 chars]
- 2× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+427 chars]
- 1× run_command: CommandError: grep: https://github.com/pydantic/typing-inspection/blob …[+206 chars]
- 1× run_command: CommandError: ERROR: file or directory not found: tests/test_fastapi/t …[+142 chars]
- 1× run_command: CommandError: [exit=123]
- 1× run_command: CommandError: File "<string>", line 1 import inspect; from functools i …[+402 chars]
- 1× run_command: CommandError: from functools import cache from functools import wraps  …[+439 chars]

## Time: sum wall 2572s for 21 tasks · cap 360s/task · tasks using >80% of cap: 0

Per-task digests: `analysis/tasks/<instance_id>.md` (timeline, patches, failing tests).
