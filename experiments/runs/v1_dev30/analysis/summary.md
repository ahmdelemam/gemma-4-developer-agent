# Run digest: v1_dev30

- description: updated agent, 30-task dev set · status done · created 2026-09-27T10:48:22+00:00
- budget: {'timeout_seconds': 120, 'max_tool_calls': 40, 'max_time_minutes': 6, 'max_turns': 60} · compaction: {'interval': 5, 'overlap': 2, 'token_threshold': 14336, 'retention': 5}
- env: GPU 0: NVIDIA A100-SXM4-40GB (UUID: GPU- · max_model_len 32768 · versions {'vllm': '0.19.1', 'swegemma': '0.2.7', 'adk_submission': '0.2.11', 'google.adk': '1.36.1', 'litellm': '?', 'torch': '2.10.0+cu128'}
- **resolved 4/30 (13%)** · 1 task = 3.3 pts on this set

## Funnel
| stage | tasks | % |
|---|---|---|
| gold file appeared in any tool output | 27 | 90% |
| gold file opened/edited | 25 | 83% |
| non-empty patch | 18 | 60% |
| patch touches a gold file | 16 | 53% |
| called submit_patch | 20 | 67% |
| resolved | 4 | 13% |

## Primary failure labels (rule-based — confirm by reading digests)
| label | tasks | ids |
|---|---|---|
| malformed-tool-call-loop | 9 | fastapi_9753, fastapi_9555, fastapi_13207, rich_3718, fastapi_14605, fastapi_14583, rich_3454, rich_3067, rich_3006 |
| resolved | 4 | requests_7433, rich_3882, rich_3905, rich_3518 |
| wrong-fix (target tests fail) | 3 | fastapi_15588, fastapi_14986, requests_7427 |
| eval-env-broken (missing test dependency) | 3 | fastapi_11355, fastapi_14430, fastapi_14360 |
| suspect-preexisting-test-failure (verify with gold patch) | 3 | requests_6629, requests_6589, rich_3130 |
| eval-env-broken (starlette>=1 in sandbox (fastapi tests need <1)) | 2 | fastapi_14479, fastapi_14458 |
| no-patch (never edited) | 2 | rich_3105, rich_3064 |
| budget-exhausted-before-edit (time-limit) | 1 | fastapi_14258 |
| budget-exhausted-before-edit (tool-limit) | 1 | fastapi_13920 |
| eval-env-broken (missing test dependency; starlette>=1 in sandbox (fastapi tests need <1)) | 1 | fastapi_14356 |
| wrong-file | 1 | rich_3935 |

## Secondary tags
compacted: 17, identical-call-streak: 12, edit-failures: 11, agent-hit-env-error: 11, late-first-edit: 7, no-tests-after-last-edit: 5, gold-file-never-opened: 5, was: regression (only non-target tests fail): 3, malformed-calls: 2, action-cycle period 2: 1, command-timeout: 1, action-cycle period 3: 1, nudged: 1, eval-env-errors-in-hidden-tests: 1

## By repo
| repo | tasks | resolved | primary labels |
|---|---|---|---|
| Textualize/rich | 11 | 3 | malformed-tool-call-loop 4, resolved 3, no-patch 2, wrong-file 1, suspect-preexisting-test-failure 1 |
| fastapi/fastapi | 15 | 0 | eval-env-broken 6, malformed-tool-call-loop 5, wrong-fix 2, budget-exhausted-before-edit 2 |
| psf/requests | 4 | 1 | suspect-preexisting-test-failure 2, resolved 1, wrong-fix 1 |

## Mechanics
- malformed tool calls: 328/978 emitted (34%) in 11 tasks; recovered afterwards in 2/11
- malformed rate by tool: run_command 0/425, read_file 36/177, edit_file 292/343, submit_patch 0/20, get_status 0/13
- malformation shapes: backtick-then-next-key-inline 224, value-split-into-bogus-keys 54, next-arg-glued-into-filepath 36, quote-then-next-key-inline 14
- responses with visible reasoning/text: 22/1000
- tasks with identical-call streak ≥3: 12 · with a 2-3 action cycle ≥3 reps: 2
- agent tool results containing a known sandbox env error: 29 in 11 tasks (fastapi_13920, fastapi_14479, fastapi_11355, fastapi_14458, fastapi_9753, fastapi_14430, fastapi_9555, fastapi_13207, fastapi_14360, fastapi_14356, fastapi_14583)
- hidden tests that likely fail regardless of the patch (fail with an empty patch, or in 2+ tasks):
  - `tests/test_markdown.py::test_inline_code` in rich_3130, rich_3064
  - `tests/test_markdown.py::test_markdown_render` in rich_3130, rich_3064
  - `tests/test_requests.py::TestPreparingURLs::test_redirecting_to_bad_url[http://localhost:-1-InvalidURL]` in requests_6629, requests_6589

## End reasons
submitted: 20, turn-limit: 7, time-limit: 2, tool-limit: 1

## Per task
| task | res | primary | end | tools cnt/emit/bad | llm | wall s | 1st edit | edits ok | tests (after edit) | max ptok | comp | gold→agent files |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| requests_7433 | ✅ | resolved | submitted | 8/10/0 | 11 | 110.7 | 3 | 1/1 | 1 (1) | 8491 | 0 | models.py → models.py |
| rich_3518 | ✅ | resolved | submitted | 11/13/0 | 14 | 35.3 | 7 | 1/1 | 1 (1) | 13170 | 0 | table.py → table.py |
| rich_3882 | ✅ | resolved | submitted | 14/16/0 | 17 | 42.8 | 4 | 1/3 | 1 (1) | 7164 | 0 | prompt.py → prompt.py |
| rich_3905 | ✅ | resolved | submitted | 14/15/0 | 16 | 40.6 | 3 | 1/3 | 1 (1) | 8644 | 0 | progress.py → progress.py |
| fastapi_14258 | ❌ | budget-exhausted-before-edit (time-limit) | time-limit | 5/5/0 | 5 | 363.6 | None | 0/0 | 0 (0) | 7574 | 0 | routing.py → ∅ |
| fastapi_13920 | ❌ | budget-exhausted-before-edit (tool-limit) | tool-limit | 40/42/0 | 45 | 67.8 | None | 0/0 | 0 (0) | 14459 | 1 | utils.py → ∅ |
| fastapi_11355 | ❌ | eval-env-broken (missing test dependency) | submitted | 36/37/0 | 39 | 148.1 | 33 | 1/1 | 0 (0) | 14671 | 1 | utils.py → utils.py |
| fastapi_14360 | ❌ | eval-env-broken (missing test dependency) | submitted | 13/15/0 | 16 | 63.3 | 8 | 1/1 | 2 (1) | 10961 | 0 | utils.py → utils.py |
| fastapi_14430 | ❌ | eval-env-broken (missing test dependency) | submitted | 17/19/0 | 20 | 58.8 | 11 | 1/1 | 2 (2) | 11614 | 0 | v2.py → v2.py |
| fastapi_14356 | ❌ | eval-env-broken (missing test dependency; starlette>=1 in sandbox (fastapi tests need <1)) | submitted | 35/36/4 | 38 | 98.4 | 34 | 1/1 | 2 (0) | 14931 | 1 | utils.py → utils.py |
| fastapi_14458 | ❌ | eval-env-broken (starlette>=1 in sandbox (fastapi tests need <1)) | submitted | 15/17/0 | 18 | 79.6 | 5 | 3/3 | 1 (1) | 11331 | 0 | models.py → models.py |
| fastapi_14479 | ❌ | eval-env-broken (starlette>=1 in sandbox (fastapi tests need <1)) | submitted | 12/14/0 | 15 | 48.5 | 3 | 1/1 | 1 (1) | 12281 | 0 | utils.py → utils.py |
| fastapi_13207 | ❌ | malformed-tool-call-loop | turn-limit | 32/60/28 | 63 | 251.9 | 25 | 0/28 | 0 (0) | 15939 | 3 | v2.py → ∅ |
| fastapi_14583 | ❌ | malformed-tool-call-loop | turn-limit | 29/60/31 | 63 | 137.2 | 26 | 1/33 | 0 (0) | 15595 | 3 | utils.py,routing.py → shared.py |
| fastapi_14605 | ❌ | malformed-tool-call-loop | turn-limit | 16/60/44 | 61 | 176.1 | 14 | 0/44 | 0 (0) | 14500 | 1 | utils.py,exceptions.py,utils.py,params.py,routing.py,temp_pydantic_v1_params.py,utils.py → ∅ |
| fastapi_9555 | ❌ | malformed-tool-call-loop | time-limit | 15/40/25 | 42 | 363.7 | 14 | 0/25 | 0 (0) | 14711 | 2 | models.py → ∅ |
| fastapi_9753 | ❌ | malformed-tool-call-loop | turn-limit | 31/60/29 | 62 | 242.2 | 32 | 0/29 | 1 (0) | 14567 | 2 | models.py → ∅ |
| rich_3006 | ❌ | malformed-tool-call-loop | turn-limit | 30/60/30 | 61 | 175.7 | 30 | 0/30 | 0 (0) | 14442 | 1 | repr.py → ∅ |
| rich_3067 | ❌ | malformed-tool-call-loop | submitted | 39/40/29 | 42 | 59.6 | None | 0/0 | 0 (0) | 15187 | 1 | highlighter.py → ∅ |
| rich_3454 | ❌ | malformed-tool-call-loop | turn-limit | 6/60/54 | 61 | 174.6 | 4 | 0/54 | 0 (0) | 14371 | 1 | highlighter.py → ∅ |
| rich_3718 | ❌ | malformed-tool-call-loop | turn-limit | 9/60/51 | 61 | 141.9 | 9 | 0/51 | 0 (0) | 14450 | 1 | panel.py → ∅ |
| rich_3064 | ❌ | no-patch (never edited) | submitted | 36/37/0 | 39 | 122.7 | None | 0/0 | 0 (0) | 14631 | 1 | markdown.py → ∅ |
| rich_3105 | ❌ | no-patch (never edited) | submitted | 35/36/0 | 39 | 73.5 | None | 0/0 | 0 (0) | 14708 | 2 | _export_format.py → ∅ |
| requests_6589 | ❌ | suspect-preexisting-test-failure (verify with gold patch) | submitted | 9/11/0 | 12 | 61.0 | 5 | 1/1 | 1 (1) | 6278 | 0 | utils.py → utils.py |
| requests_6629 | ❌ | suspect-preexisting-test-failure (verify with gold patch) | submitted | 11/13/0 | 14 | 86.8 | 2 | 1/5 | 0 (0) | 8897 | 0 | exceptions.py → exceptions.py |
| rich_3130 | ❌ | suspect-preexisting-test-failure (verify with gold patch) | submitted | 37/39/0 | 42 | 108.1 | 8 | 1/5 | 3 (3) | 16891 | 2 | markdown.py → markdown.py |
| rich_3935 | ❌ | wrong-file | submitted | 36/37/3 | 39 | 137.1 | 33 | 1/1 | 1 (1) | 14449 | 1 | table.py → padding.py |
| fastapi_14986 | ❌ | wrong-fix (target tests fail) | submitted | 19/21/0 | 22 | 47.5 | 5 | 4/5 | 1 (1) | 13182 | 0 | applications.py,docs.py → applications.py,docs.py |
| fastapi_15588 | ❌ | wrong-fix (target tests fail) | submitted | 32/33/0 | 35 | 144.0 | 8 | 2/14 | 2 (0) | 14655 | 1 | sse.py → sse.py |
| requests_7427 | ❌ | wrong-fix (target tests fail) | submitted | 10/12/0 | 13 | 49.2 | 4 | 2/2 | 1 (1) | 7976 | 0 | utils.py → utils.py |

## Aggregates
- mean tool_calls_emitted: 32.6
- mean malformed_calls: 10.9
- mean llm_calls: 34.2
- mean wall_s: 123.7
- mean llm_s: 92.2
- mean tool_s: 12.3
- mean first_edit_call: 13.2
- mean edits: 11.4
- mean edit_errors: 10.6
- mean tests_run: 0.7
- mean max_prompt_tokens: 12690.7
- mean compactions: 0.8
- mean no_tool_turns: 0.7
- action mix (all tasks): edit_file=343, search=238, read_file=177, write-scratch=127, test=22, submit_patch=20, compile=20, get_status=13, run-script=10, view=5, other=2, git-status=1

## Most common tool errors
- 284× edit_file: Invoking `edit_file()` failed as the following mandatory input paramet …[+135 chars]
- 35× run_command: CommandError: [exit=1]
- 27× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+438 chars]
- 27× read_file: FileReadError: Source path /workspace/rich/markup.py\", start_line:151 …[+48 chars]
- 26× edit_file: FileEditError: Failed to replace: old_string not found. Ensure you're  …[+80 chars]
- 3× read_file: FileReadError: Source path /workspace/fastapi/dependencies/utils.py`,s …[+47 chars]
- 2× run_command: TimeoutExceeded: Command timed out after 120 seconds
- 2× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+437 chars]
- 2× read_file: FileReadError: Source path /workspace/rich/markup.py\", start_line:151 …[+34 chars]
- 1× run_command: CommandError: File "fastapi/openapi/docs.py", line 153 const ui = Swag …[+164 chars]
- 1× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+439 chars]
- 1× run_command: CommandError: File "src/requests/utils.py", line 854 if host == hostna …[+438 chars]

## Time: sum wall 3710s for 30 tasks · cap 360s/task · tasks using >80% of cap: 2

Per-task digests: `analysis/tasks/<instance_id>.md` (timeline, patches, failing tests).
