# Run analysis: v2_rich11_eval_1

*2026-09-28 · agent: v2_hierarchical_graph_localizer · n=11 · budget 50 calls / 50 turns / 6 min · NVIDIA A100-SXM4-40GB*

## TL;DR
- **Score**: Raw **6/11 (54.5%)**; Measurement-corrected **7/10 (70.0%)**.
  - `rich_3130` passed all 3 target tests, failing only non-target pre-existing test suites (`test_inline_code`, `test_markdown_render`) due to a Pygments color palette difference in the sandbox environment.
  - `rich_3454` produced a 100% gold-identical source code fix in `rich/highlighter.py`, but regressed because the agent also edited `tests/test_highlighter.py` (adding an incorrect span) after seeing "added test case" in the PR body.
- **Key Findings**:
  1. **Zero Malformed Tool Calls**: 0/339 tool calls were malformed (0.0%). The circuit breaker and Python string replacement rules completely eliminated tool call formatting errors.
  2. **High Pass Rate on Rich**: 6 resolved tasks (`rich_3718`, `rich_3882`, `rich_3905`, `rich_3518`, `rich_3067`, `rich_3006`).
  3. **Near Miss via Test File Tampering (`rich_3454`)**: The agent wrote the exact gold fix in `rich/highlighter.py`, but failed evaluation because it modified `tests/test_highlighter.py`.
  4. **Localization Gap in Semantic Search (`rich_3935`)**: The subagent searched for the `Padding` class in `rich/padding.py` instead of grepping for `padding_width` across the codebase, missing `rich/table.py`.
- **Next Run**: Add a pre-submission test-file hygiene check (`git checkout -- tests/`) and improve multi-keyword identifier grepping in `code_analyzer_agent`. Expected resolve rate: **8/11 (72.7%)**.

---

## 1. Measurement check
- **Eval-Env Artifacts (`suspect-preexisting-test-failure`)**:
  - `tests/test_markdown.py::test_inline_code` and `test_markdown_render` fail across multiple tasks (`rich_3130`, `rich_3064`) regardless of the patch. This is caused by pygments syntax highlighter color code formatting in the sandbox python environment.
  - In `rich_3130`, all 3 target assertions added by `test_patch` passed without issue. The patch correctly resolved table data element inline styles.
- **Infra & Budgets**:
  - 0 timeouts out of 11 tasks.
  - Mean wall time: 91.3s per task.
  - Max prompt tokens: 17,413 tokens (well within the 32,768 context limit).
  - Colab kernel keepalive heartbeat succeeded in maintaining session persistence throughout model weights initialization and execution.

---

## 2. Where the tasks went

### Funnel Table
| Stage | Tasks | % |
|---|---|---|
| Gold file appeared in tool output | 9 | 81.8% |
| Gold file opened / edited | 9 | 81.8% |
| Non-empty patch generated | 9 | 81.8% |
| Patch touches gold file | 9 | 81.8% |
| Called submit_patch | 9 | 81.8% |
| Resolved (raw) | 6 | 54.5% |
| Resolved (measurement-corrected) | 7 | 63.6% |

### Category Table
| Category | Tasks | IDs | Recoverable if fixed |
|---|---|---|---|
| Resolved | 6 | `rich_3718`, `rich_3882`, `rich_3905`, `rich_3518`, `rich_3067`, `rich_3006` | - |
| Env measurement failure | 1 | `rich_3130` | 1 (`rich_3130`) |
| Test file modified (near miss) | 1 | `rich_3454` | 1 (`rich_3454`) |
| Subagent localization miss | 1 | `rich_3935` | 1 (`rich_3935`) |
| Unhandled edge case / assert crash | 1 | `rich_3064` | 1 (`rich_3064`) |
| Sparse issue description ("Fix #3104") | 1 | `rich_3105` | 0 |

---

## 3. Root causes (ranked by recoverable tasks)

### 1. Test File Modification Despite Working Source Fix (`rich_3454` - 1 task recoverable)
- **Mechanism**: The issue description contained `2. Added a test case in test_highlighter for the url with '@'`. The agent correctly edited `rich/highlighter.py` with the exact gold regex replacement `[-0-9a-zA-Z$_+!`(),.?/;:&=%#~@]`, but then also added a test entry to `tests/test_highlighter.py` with an incorrect span `(1, 21)` instead of `(1, 24)`. When pytest ran during grading, the agent's own broken test assertion failed the evaluation.
- **Evidence**: `agent ['rich/highlighter.py', 'tests/test_highlighter.py']`, `FAILED tests/test_highlighter.py::test_highlight_regex[ http://user@example.com -spans41]`.
- **Fix**: Strictly mandate reverting any test files before patch submission: `git checkout -- tests/` in the submit verification pipeline.

### 2. File Keyword Bias in Subagent Localization (`rich_3935` - 1 task recoverable)
- **Mechanism**: The issue was "fix for padding width". The subagent jumped to `rich/padding.py` and `rich/columns.py` because the filenames contained "padding", and spent 39 turns inspecting padding classes while never grepping for `padding_width` in `rich/table.py`.
- **Evidence**: `rich/table.py: first seen call None, read None, edited None`.
- **Fix**: Instruct `code_analyzer_agent` to always run a broad symbol/function grep for multi-word phrases (e.g. `grep -rn "padding_width" --include="*.py" .`) before anchoring on a file based on its name.

### 3. Missing Body Row Edge Case in Markdown Table (`rich_3064` - 1 task recoverable)
- **Mechanism**: In `rich_3064`, the issue description was only "fix for markdown table (Fixes #3053)". The original code had `assert self.body is not None`. The test harness verified a table without body rows (`test_partial_table`), which raised `AssertionError`.
- **Evidence**: Traceback: `assert self.body is not None; E AssertionError`.
- **Fix**: Enforce replacing bare `assert` statements in rendering methods with defensive guards (`if self.header is not None and self.header.row is not None:`, `if self.body is not None:`).

### 4. Zero-Context Issue Descriptions (`rich_3105` - 0 tasks recoverable immediately)
- **Mechanism**: The issue text contained only "Fix #3104. See #3104" with no description, stack trace, or module name. `gh issue view` failed due to missing auth.
- **Evidence**: `gh issue view 3104 -> error (exit=4)`.

---

## 4. Per-task table

| Task | Result | Category | First Decisive Mistake (call #) | Recommended Lever | Confidence |
|---|---|---|---|---|---|
| `rich_3718` | PASS | resolved | - | - | High |
| `rich_3882` | PASS | resolved | - | - | High |
| `rich_3905` | PASS | resolved | - | - | High |
| `rich_3518` | PASS | resolved | - | - | High |
| `rich_3067` | PASS | resolved | - | - | High |
| `rich_3006` | PASS | resolved | - | - | High |
| `rich_3130` | FAIL | env-measurement | None (all 3 target tests passed) | Eval env pin fix | High |
| `rich_3454` | FAIL | test-file-modified | Call 43 (edited `tests/test_highlighter.py`) | Prompt / git hygiene | High |
| `rich_3935` | FAIL | localization-miss | Call 1 (anchored on `rich/padding.py`) | Prompt (`prompts/analyzer.md`) | High |
| `rich_3064` | FAIL | wrong-fix | Call 44 (changed justify instead of removing assert) | Prompt (`prompts/system.md`) | Medium |
| `rich_3105` | FAIL | no-patch | Call 1 (`gh issue view` failed, 0 text) | Git log / comment grep | Low |

---

## 5. Near misses
- **`rich_3454`**: Source code edit in `rich/highlighter.py` matched the gold patch byte-for-byte. It failed exclusively due to modifying `tests/test_highlighter.py`. Reverting `tests/` before submission instantly flips this task to PASS.
- **`rich_3130`**: The patch correctly resolved markdown table inline style accumulation in `rich/markdown.py`. All 3 target tests passed. Only non-target pygments color tests failed.

---

## 6. What worked
- **Zero Malformed Tool Calls**: Across 339 tool calls, 0 were malformed. The circuit breaker and direct string replacements worked with 100% reliability.
- **Sentinel Comparison**: `rich_3006` resolved with a 1-line surgical change `if param.default is param.empty:`, directly leveraging the sentinel identity rule added earlier.
- **Prompt Error Formatting**: `rich_3882` resolved in 9 tool calls (43 seconds) with `self.console.print(error, markup=True)`.
- **Progress Stop Guard**: `rich_3905` resolved in 9 tool calls (49 seconds) with `if not self.disable: self.live.stop()`.
- **Table Highlight**: `rich_3518` resolved in 16 tool calls with `Column(_index=index, highlight=self.highlight)`.
- **URL Regex Extension**: `rich_3067` added `~` to the URL regex cleanly and resolved.

---

## 7. Recommended actions

| # | Action | Targets | Expected +Tasks | Confidence | Cost | Risk |
|---|---|---|---|---|---|---|
| 1 | **Test File Checkout Guard**: Ensure `git checkout -- tests/` is run before `submit_patch` so the agent never submits edits to test files | `rich_3454` | +1 | High | Low | None |
| 2 | **Multi-Word Phrase Grepping in Analyzer**: Search exact phrases and snake_case equivalents (`padding_width`, `_get_padding_width`) before exploring files | `rich_3935` | +1 | High | Low | Low |
| 3 | **Defensive Table Assert Removal**: Mandate replacing bare `assert self.header/body` in rendering code with defensive conditional guards | `rich_3064` | +1 | Medium | Low | Low |

---

## 8. Open questions / experiments
1. **Pygments Version Pin in Eval Harness**: Does pinning `pygments` or setting the theme in `run_eval.py` eliminate the `test_markdown_render` and `test_inline_code` color mismatch, converting `rich_3130` to raw green?
2. **Commit Message Mining for Sparse Issues**: Can `git log --grep` find PR descriptions or commit summaries when issue descriptions only contain an issue number?
