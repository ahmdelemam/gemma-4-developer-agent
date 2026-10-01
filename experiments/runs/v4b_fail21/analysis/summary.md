# Run digest: v4b_fail21

- description: phase 3a baseline: temperature 0.2, top_k 40, thoughts off, v2 config on fail21 · status done · created 2026-09-28T13:15:06+00:00
- budget: {'timeout_seconds': 120, 'max_tool_calls': 40, 'max_time_minutes': 6, 'max_turns': 60} · compaction: {'interval': 5, 'overlap': 2, 'token_threshold': 14336, 'retention': 5}
- env: GPU 0: NVIDIA A100-SXM4-40GB (UUID: GPU- · max_model_len 32768 · versions {'vllm': '0.19.1', 'swegemma': '0.2.7', 'adk_submission': '0.2.11', 'google.adk': '1.36.1', 'litellm': '?', 'torch': '2.10.0+cu128'}
- **resolved 4/21 (19%)** · 1 task = 4.8 pts on this set

## Funnel
| stage | tasks | % |
|---|---|---|
| gold file appeared in any tool output | 17 | 81% |
| gold file opened/edited | 15 | 71% |
| non-empty patch | 14 | 67% |
| patch touches a gold file | 11 | 52% |
| called submit_patch | 20 | 95% |
| resolved | 4 | 19% |

## Primary failure labels (rule-based — confirm by reading digests)
| label | tasks | ids |
|---|---|---|
| resolved | 4 | fastapi_14458, fastapi_13207, rich_3718, fastapi_14605 |
| no-patch (never edited) | 4 | fastapi_9753, rich_3935, rich_3105, rich_3064 |
| wrong-file | 3 | fastapi_13920, fastapi_9555, fastapi_14583 |
| suspect-preexisting-test-failure (verify with gold patch) | 2 | requests_6629, requests_6589 |
| wrong-fix (target tests fail) | 1 | fastapi_15588 |
| incomplete-fix (missed gold files) | 1 | fastapi_14986 |
| broken-code (syntax/import/collection error) | 1 | fastapi_14258 |
| regression (only non-target tests fail) | 1 | fastapi_14479 |
| budget-exhausted-before-edit (tool-limit) | 1 | fastapi_11355 |
| no-patch (edits reverted or never made) | 1 | fastapi_14430 |
| wrong-fix + regression | 1 | fastapi_14356 |
| malformed-tool-call-loop | 1 | rich_3067 |

## Secondary tags
compacted: 16, identical-call-streak: 11, late-first-edit: 10, no-tests-after-last-edit: 10, gold-file-never-opened: 6, edit-failures: 2, was: regression (only non-target tests fail): 2

## By repo
| repo | tasks | resolved | primary labels |
|---|---|---|---|
| Textualize/rich | 5 | 1 | no-patch 3, resolved 1, malformed-tool-call-loop 1 |
| fastapi/fastapi | 14 | 3 | wrong-file 3, resolved 3, no-patch 2, wrong-fix 1, incomplete-fix 1, broken-code 1, regression 1, budget-exhausted-before-edit 1, wrong-fix + regression 1 |
| psf/requests | 2 | 0 | suspect-preexisting-test-failure 2 |

## Mechanics
- malformed tool calls: 4/679 emitted (1%) in 1 tasks; recovered afterwards in 1/1
- malformed rate by tool: run_command 0/537, read_file 4/116, get_status 0/5, submit_patch 0/21
- malformation shapes: next-arg-glued-into-filepath 4
- responses with visible reasoning/text: 18/700
- tasks with identical-call streak ≥3: 11 · with a 2-3 action cycle ≥3 reps: 0
- edits: 16/21 tasks tried an edit, 15 landed one; 28/40 edit calls applied; first edit at call ≥ 30 in 9 tasks
- back-to-back identical calls: 207 · streaks of 3+: 15 in 11 tasks · ended by compaction 8, budget warning 4, submit 2, task end 1
- near-duplicate consecutive calls (same tool, ≥ 80% similar): 104 · scratch scripts written before the first edit: 128
- model time after submit_patch: 96.1s over 23 calls; over 30 s: none
- compaction summaries built from agent history: 0/29 (the rest saw only the task prompt or a previous summary)
- agent tool results containing a known sandbox env error: 0 in 0 tasks ()
- hidden tests that likely fail regardless of the patch (fail with an empty patch, or in 2+ tasks):
  - `tests/test_requests.py::TestPreparingURLs::test_redirecting_to_bad_url[http://localhost:-1-InvalidURL]` in requests_6629, requests_6589

## End reasons
submitted: 20, tool-limit: 1

## Per task
| task | res | primary | end | tools cnt/emit/bad | llm | wall s | 1st edit | edits ok | tests (after edit) | max ptok | comp | gold→agent files |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fastapi_13207 | ✅ | resolved | submitted | 37/38/0 | 41 | 134.1 | 22 | 2/4 | 1 (0) | 16653 | 2 | v2.py → v2.py |
| fastapi_14458 | ✅ | resolved | submitted | 21/22/0 | 26 | 151.5 | 18 | 3/3 | 0 (0) | 18527 | 3 | models.py → models.py |
| fastapi_14605 | ✅ | resolved | submitted | 38/39/0 | 41 | 108.8 | 33 | 5/5 | 0 (0) | 14459 | 1 | utils.py,exceptions.py,utils.py,params.py,routing.py,temp_pydantic_v1_params.py,utils.py → utils.py,exceptions.py,utils.py,params.py,routing.py,temp_pydantic_v1_params.py,utils.py |
| rich_3718 | ✅ | resolved | submitted | 37/38/0 | 42 | 131.6 | 34 | 2/2 | 1 (1) | 14882 | 3 | panel.py → panel.py |
| fastapi_14258 | ❌ | broken-code (syntax/import/collection error) | submitted | 38/39/0 | 40 | 97.1 | 30 | 4/6 | 0 (0) | 14238 | 0 | routing.py → routing.py |
| fastapi_11355 | ❌ | budget-exhausted-before-edit (tool-limit) | tool-limit | 40/40/0 | 41 | 43.6 | None | 0/0 | 0 (0) | 10538 | 0 | utils.py → ∅ |
| fastapi_14986 | ❌ | incomplete-fix (missed gold files) | submitted | 39/40/0 | 42 | 86.6 | 35 | 1/4 | 0 (0) | 14386 | 1 | applications.py,docs.py → applications.py |
| rich_3067 | ❌ | malformed-tool-call-loop | submitted | 39/40/4 | 44 | 117.3 | 37 | 0/4 | 0 (0) | 16184 | 3 | highlighter.py → ∅ |
| fastapi_14430 | ❌ | no-patch (edits reverted or never made) | submitted | 39/40/0 | 42 | 95.6 | 39 | 1/1 | 0 (0) | 14408 | 1 | v2.py → ∅ |
| fastapi_9753 | ❌ | no-patch (never edited) | submitted | 40/43/0 | 46 | 145.2 | None | 0/0 | 0 (0) | 14564 | 2 | models.py → ∅ |
| rich_3064 | ❌ | no-patch (never edited) | submitted | 37/38/0 | 41 | 190.2 | None | 0/0 | 0 (0) | 15560 | 2 | markdown.py → ∅ |
| rich_3105 | ❌ | no-patch (never edited) | submitted | 36/37/0 | 39 | 60.5 | None | 0/0 | 0 (0) | 15488 | 1 | _export_format.py → ∅ |
| rich_3935 | ❌ | no-patch (never edited) | submitted | 36/37/0 | 39 | 177.5 | None | 0/0 | 0 (0) | 14593 | 1 | table.py → ∅ |
| fastapi_14479 | ❌ | regression (only non-target tests fail) | submitted | 5/7/0 | 8 | 40.9 | 2 | 1/1 | 0 (0) | 10818 | 0 | utils.py → utils.py |
| requests_6589 | ❌ | suspect-preexisting-test-failure (verify with gold patch) | submitted | 9/11/0 | 12 | 65.6 | 4 | 1/1 | 1 (1) | 7459 | 0 | utils.py → utils.py |
| requests_6629 | ❌ | suspect-preexisting-test-failure (verify with gold patch) | submitted | 16/17/0 | 18 | 141.8 | 6 | 1/1 | 2 (2) | 9451 | 0 | exceptions.py → exceptions.py |
| fastapi_13920 | ❌ | wrong-file | submitted | 33/34/0 | 36 | 147.9 | 30 | 1/1 | 0 (0) | 14548 | 1 | utils.py → shared.py |
| fastapi_14583 | ❌ | wrong-file | submitted | 37/38/0 | 42 | 122.0 | 34 | 1/1 | 0 (0) | 16026 | 3 | utils.py,routing.py → v1.py |
| fastapi_9555 | ❌ | wrong-file | submitted | 20/21/0 | 25 | 140.1 | 18 | 1/1 | 0 (0) | 16183 | 3 | models.py → utils.py |
| fastapi_15588 | ❌ | wrong-fix (target tests fail) | submitted | 19/21/0 | 23 | 92.6 | 9 | 3/4 | 3 (1) | 14566 | 1 | sse.py → sse.py |
| fastapi_14356 | ❌ | wrong-fix + regression | submitted | 37/39/0 | 41 | 104.3 | 33 | 1/1 | 1 (1) | 14367 | 1 | utils.py → utils.py |

## Aggregates
- mean tool_calls_emitted: 32.3
- mean malformed_calls: 0.2
- mean llm_calls: 34.7
- mean wall_s: 114.0
- mean llm_s: 87.2
- mean tool_s: 6.5
- mean first_edit_call: 24.0
- mean edits: 1.9
- mean edit_errors: 1.9
- mean tests_run: 0.4
- mean max_prompt_tokens: 14185.6
- mean compactions: 1.4
- mean no_tool_turns: 1.0
- action mix (all tasks): search=287, write-scratch=135, read_file=116, run-script=50, edit=36, submit_patch=21, compile=14, test=9, get_status=5, inplace-edit=4, git-status=2

## Most common tool errors
- 11× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+439 chars]
- 11× run_command: CommandError: [exit=1]
- 10× run_command: CommandError: Traceback (most recent call last): File "<stdin>", line  …[+248 chars]
- 5× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+438 chars]
- 2× run_command: CommandError: File "fastapi/routing.py", line 1265 if router is self:  …[+126 chars]
- 2× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+437 chars]
- 1× run_command: CommandError: [exit=123]
- 1× run_command: CommandError: File "<string>", line 1 from functools import partial; i …[+438 chars]
- 1× run_command: CommandError: File "<string>", line 1 import asyncio; from functools i …[+438 chars]
- 1× read_file: FileReadError: Source path /workspace/"fastapi/dependencies/utils.py"  …[+33 chars]
- 1× run_command: CommandError: grep: ./fastapi/openapi/__pycache__/utils.cpython-313.py …[+437 chars]
- 1× run_command: CommandError: /bin/bash: line 22: warning: here-document at line 11 de …[+364 chars]

## Time: sum wall 2395s for 21 tasks · cap 360s/task · tasks using >80% of cap: 0

Per-task digests: `analysis/tasks/<instance_id>.md` (timeline, patches, failing tests).
