# Gold-patch oracle: all 48 rich tasks (M2, 2026-09-30)

Method: for every rich task, `snapshot + gold patch + test patch` graded in the local Docker oracle
(`src/eval/oracle_pytest.py --docker <id>`, image `gemma-oracle:local`, Pygments 2.20.0 = the Kaggle
wheelhouse's version). A task whose **gold** patch still fails is unwinnable for any agent patch in this
sandbox (and on Kaggle, whose wheelhouse ships the same Pygments 2.20/2.21). Raw data:
`experiments/analysis/v15_oracle_rich48.jsonl` (48 records; rerun cost ~13 min on Colima).

## Unwinnable (gold patch still fails) — 5 of 48

| task | failing tests (with gold applied) |
|---|---|
| rich_3064 | tests/test_markdown.py::test_inline_code, ::test_markdown_render |
| rich_3130 | tests/test_markdown.py::test_inline_code, ::test_markdown_render |
| rich_3296 | tests/test_syntax.py::test_blank_lines, ::test_python_render_simple_indent_guides |
| rich_3469 | tests/test_markdown.py::test_inline_code |
| rich_3472 | tests/test_pretty.py::test_attrs_broken_310 |

All 43 others pass with their gold patch - including the ones the v15 census *suspected*:

- **rich_4070 passes** (124 passed): `test_input_password` + the test_syntax failures the run showed are
  the task's own fail-to-pass tests, not sandbox artifacts. The census's "Pygments blocks 4070" is wrong.
- **rich_3930 passes** (189 passed): it is agent-infeasible (gold creates `rich/_unicode_data`,
  +12,170 lines across 26 files) but not measurement-blocked - and with gold applied there is no
  missing-module flag, which is why the digest now suppresses that env flag.
- **rich_3772 / rich_4006 pass**: their v15 `test_exit_code == 124` was the grader's pytest hitting its
  own 300 s cap under the agent's run, not an unwinnable test.

## Consequences

- v15's ceiling was **43/48**; the raw 11/48 is 11 of 43 achievable.
- The digest's `measurement:pygments` label uses a wider suspect set (it cannot see the gold patch).
  The table above is the authority; keep the run-time label as a heuristic only.
- The re-run/targeted sets in the plan are unaffected: none of the five unwinnable tasks is in the
  21-task half set (guard + no-commit).
