# Run digest: v8b_fail21

- description: phase 2b: swe-kit find_code.py skill (plain-words call, no pseudo-code); no-empty-patch-on-failed-repro rule; NOTES removed; temp 0.5, max_output 4096 · status done · created 2026-09-30T21:13:35+00:00
- budget: {'timeout_seconds': 120, 'max_tool_calls': 40, 'max_time_minutes': 6, 'max_turns': 60} · compaction: {'interval': 5, 'overlap': 2, 'token_threshold': 14336, 'retention': 5}
- env: GPU 0: NVIDIA A100-SXM4-40GB (UUID: GPU- · max_model_len 32768 · versions {'vllm': '0.19.1', 'swegemma': '0.2.7', 'adk_submission': '0.2.11', 'google.adk': '1.36.1', 'litellm': '?', 'torch': '2.10.0+cu128'}
- **resolved 4/21 (19%)** · 1 task = 4.8 pts on this set

## Funnel
| stage | tasks | % |
|---|---|---|
| gold file appeared in any tool output | 20 | 95% |
| gold file opened/edited | 17 | 81% |
| non-empty patch | 13 | 62% |
| patch touches a gold file | 12 | 57% |
| called submit_patch | 17 | 81% |
| resolved | 4 | 19% |

## Primary failure labels (rule-based — confirm by reading digests)
| label | tasks | ids |
|---|---|---|
| resolved | 4 | fastapi_9555, fastapi_13207, rich_3718, rich_3067 |
| no-patch (never edited) | 3 | fastapi_13920, rich_3105, rich_3064 |
| budget-exhausted-before-edit (time-limit) | 3 | fastapi_14458, fastapi_9753, fastapi_14430 |
| wrong-fix (target tests fail) | 2 | fastapi_15588, fastapi_14258 |
| incomplete-fix (missed gold files) | 2 | fastapi_14986, fastapi_14605 |
| suspect-preexisting-test-failure (verify with gold patch) | 2 | requests_6629, requests_6589 |
| regression (only non-target tests fail) | 1 | fastapi_14479 |
| budget-exhausted-before-edit (turn-limit) | 1 | fastapi_11355 |
| wrong-fix + regression | 1 | fastapi_14356 |
| no-patch (edits reverted or never made) | 1 | rich_3935 |
| wrong-file | 1 | fastapi_14583 |

## Secondary tags
undeclared-tool-call: 19, compacted: 17, late-first-edit: 8, no-tests-after-last-edit: 8, identical-call-streak: 8, gold-file-never-opened: 4, malformed-calls: 3, was: regression (only non-target tests fail): 2, forbidden-command: 1

## By repo
| repo | tasks | resolved | primary labels |
|---|---|---|---|
| Textualize/rich | 5 | 2 | no-patch 3, resolved 2 |
| fastapi/fastapi | 14 | 2 | budget-exhausted-before-edit 4, wrong-fix 2, incomplete-fix 2, resolved 2, no-patch 1, regression 1, wrong-fix + regression 1, wrong-file 1 |
| psf/requests | 2 | 0 | suspect-preexisting-test-failure 2 |

## Mechanics
- malformed tool calls: 9/656 emitted (1%) in 3 tasks; recovered afterwards in 3/3
- malformed rate by tool: run_skill_script 0/98, read_file 9/167, run_command 0/365, get_status 0/9, submit_patch 0/17
- malformation shapes: value-split-into-bogus-keys 8, next-arg-glued-into-filepath 1
- thinking: 1/701 model calls carried thoughts (0%) · 36 completion tokens per task on thinking calls · mean model seconds per task 98.3
- responses with visible reasoning/text: 18/674
- tasks with identical-call streak ≥3: 8 · with a 2-3 action cycle ≥3 reps: 0
- edits: 14/21 tasks tried an edit, 14 landed one; 29/35 edit calls applied; first edit at call ≥ 30 in 5 tasks
- back-to-back identical calls: 126 · streaks of 3+: 13 in 8 tasks · ended by self 7, compaction 4, budget warning 1, submit 1
- near-duplicate consecutive calls (same tool, ≥ 80% similar): 116 · scratch scripts written before the first edit: 126
- model time after submit_patch: 99.4s over 17 calls; over 30 s: none
- compaction summaries built from agent history: 0/27 (the rest saw only the task prompt or a previous summary)
- stalls (wall time after the last trace event, beyond grading): fastapi_14458 329.5s, fastapi_9753 322.3s
- agent tool results containing a known sandbox env error: 0 in 0 tasks ()
- hidden tests that likely fail regardless of the patch (fail with an empty patch, or in 2+ tasks):
  - `tests/test_requests.py::TestPreparingURLs::test_redirecting_to_bad_url[http://localhost:-1-InvalidURL]` in requests_6629, requests_6589

## End reasons
submitted: 17, time-limit: 3, turn-limit: 1

## Per task
| task | res | primary | end | tools cnt/emit/bad | llm | wall s | 1st edit | edits ok | tests (after edit) | max ptok | comp | gold→agent files |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fastapi_13207 | ✅ | resolved | submitted | 17/19/0 | 21 | 81.0 | 14 | 1/2 | 0 (0) | 15018 | 1 | v2.py → v2.py |
| fastapi_9555 | ✅ | resolved | submitted | 34/36/7 | 41 | 165.4 | 35 | 1/1 | 0 (0) | 15271 | 4 | models.py → models.py |
| rich_3067 | ✅ | resolved | submitted | 39/58/0 | 61 | 149.0 | 25 | 1/1 | 0 (0) | 16113 | 2 | highlighter.py → highlighter.py |
| rich_3718 | ✅ | resolved | submitted | 36/37/0 | 40 | 128.0 | 31 | 2/2 | 0 (0) | 14467 | 2 | panel.py → panel.py |
| fastapi_14430 | ❌ | budget-exhausted-before-edit (time-limit) | time-limit | 30/31/0 | 33 | 363.9 | None | 0/0 | 0 (0) | 14897 | 2 | v2.py → ∅ |
| fastapi_14458 | ❌ | budget-exhausted-before-edit (time-limit) | time-limit | 6/6/0 | 7 | 363.8 | None | 0/0 | 0 (0) | 17423 | 1 | models.py → ∅ |
| fastapi_9753 | ❌ | budget-exhausted-before-edit (time-limit) | time-limit | 5/5/0 | 6 | 363.8 | None | 0/0 | 0 (0) | 14780 | 1 | models.py → ∅ |
| fastapi_11355 | ❌ | budget-exhausted-before-edit (turn-limit) | turn-limit | 6/60/0 | 60 | 81.7 | None | 0/0 | 0 (0) | 13835 | 0 | utils.py → ∅ |
| fastapi_14605 | ❌ | incomplete-fix (missed gold files) | submitted | 37/38/0 | 40 | 88.2 | 26 | 2/3 | 0 (0) | 14607 | 1 | utils.py,exceptions.py,utils.py,params.py,routing.py,temp_pydantic_v1_params.py,utils.py → exceptions.py |
| fastapi_14986 | ❌ | incomplete-fix (missed gold files) | submitted | 37/38/0 | 40 | 88.4 | 31 | 3/4 | 0 (0) | 14356 | 1 | applications.py,docs.py → applications.py |
| rich_3935 | ❌ | no-patch (edits reverted or never made) | submitted | 37/38/0 | 40 | 224.2 | 31 | 2/3 | 1 (0) | 14567 | 1 | table.py → ∅ |
| fastapi_13920 | ❌ | no-patch (never edited) | submitted | 37/38/0 | 40 | 88.0 | None | 0/0 | 0 (0) | 15736 | 1 | utils.py → ∅ |
| rich_3064 | ❌ | no-patch (never edited) | submitted | 36/37/0 | 40 | 127.6 | None | 0/0 | 0 (0) | 14599 | 2 | markdown.py → ∅ |
| rich_3105 | ❌ | no-patch (never edited) | submitted | 35/36/0 | 39 | 71.9 | None | 0/0 | 0 (0) | 16951 | 2 | _export_format.py → ∅ |
| fastapi_14479 | ❌ | regression (only non-target tests fail) | submitted | 8/9/0 | 10 | 47.0 | 2 | 1/1 | 1 (1) | 13857 | 0 | utils.py → utils.py |
| requests_6589 | ❌ | suspect-preexisting-test-failure (verify with gold patch) | submitted | 15/17/0 | 18 | 80.8 | 10 | 1/1 | 1 (1) | 9138 | 0 | utils.py → utils.py |
| requests_6629 | ❌ | suspect-preexisting-test-failure (verify with gold patch) | submitted | 14/16/0 | 17 | 108.7 | 9 | 1/1 | 1 (1) | 11323 | 0 | exceptions.py → exceptions.py |
| fastapi_14583 | ❌ | wrong-file | submitted | 38/39/1 | 42 | 160.7 | 22 | 9/9 | 0 (0) | 14736 | 2 | utils.py,routing.py → main.py |
| fastapi_14258 | ❌ | wrong-fix (target tests fail) | submitted | 30/33/0 | 37 | 206.0 | 6 | 2/4 | 1 (1) | 17763 | 2 | routing.py → routing.py |
| fastapi_15588 | ❌ | wrong-fix (target tests fail) | submitted | 25/27/0 | 29 | 133.9 | 18 | 2/2 | 3 (1) | 14660 | 1 | sse.py → sse.py |
| fastapi_14356 | ❌ | wrong-fix + regression | submitted | 36/38/1 | 40 | 102.1 | 30 | 1/1 | 1 (1) | 14392 | 1 | utils.py → utils.py |

## Aggregates
- mean tool_calls_emitted: 31.2
- mean malformed_calls: 0.4
- mean llm_calls: 33.4
- mean wall_s: 153.5
- mean llm_s: 98.3
- mean tool_s: 6.1
- mean first_edit_call: 20.7
- mean edits: 1.7
- mean edit_errors: 1.7
- mean tests_run: 0.4
- mean max_prompt_tokens: 14690.0
- mean compactions: 1.3
- mean no_tool_turns: 0.9
- action mix (all tasks): read_file=167, write-scratch=151, search=120, run_skill_script=98, edit=34, compile=24, submit_patch=17, run-script=11, test=9, get_status=9, git-log=8, view=3, git-status=2, write-source=1, git-checkout=1, other=1

## Most common tool errors
- 70× run_skill_script: Argument 'skill_name' is required.
- 28× run_command: CommandError: [exit=1]
- 10× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+439 chars]
- 5× run_command: CommandError: Traceback (most recent call last): File "<stdin>", line  …[+248 chars]
- 4× run_command: CommandError: Traceback (most recent call last): File "/tmp/swegemma_s …[+437 chars]
- 2× run_command: CommandError: URL: http://example.com/~user, Highlighted: False Test f …[+176 chars]
- 1× read_file: FileReadError: Path traversal detected: '/tmp/swegemma_sandbox_7824aed …[+109 chars]
- 1× read_file: ValueError: start_line (820) cannot be greater than end_line (130)
- 1× run_command: CommandError: separate_input_output_schemas=True: SUCCESS separate_inp …[+154 chars]
- 1× read_file: FileReadError: Source path /workspace/fastapi/dependencies/utils.py`,s …[+47 chars]
- 1× run_command: CommandError: [2026-09-30 21:53:31,219] WARNING in core: flasgger is n …[+439 chars]
- 1× run_command: CommandError: /tmp/swegemma_sandbox_f2015f0a-924_wczodi_r/tmp/repro.py …[+438 chars]

## Time: sum wall 3224s for 21 tasks · cap 360s/task · tasks using >80% of cap: 3

Per-task digests: `analysis/tasks/<instance_id>.md` (timeline, patches, failing tests).
