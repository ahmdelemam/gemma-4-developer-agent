# Failure taxonomy

Use these categories in the per-task table. The digest's rule-based `primary` label maps onto them; confirm or
override from the evidence. Pick the category of the **first decisive mistake**, then list secondary factors.

| Category | Definition | How to confirm in a digest | Typical lever |
|---|---|---|---|
| `MEASUREMENT` | Verdict does not reflect the patch: hidden tests could not run (missing module, library version), harness crash, patch-apply failure caused by the harness | `⚠ eval-environment errors`, `ModuleNotFoundError` for a test-only dependency, collection errors unrelated to the diff, `infra-crash` | fix `scripts/run_eval.py` sandbox; re-score |
| `TOOL_FORMAT` | Model's intended call never executed correctly: mangled args, missing params, unattached tool | `malformed-args` flags, `raw args` lines, ADK "mandatory input parameters" errors | edit mechanism (skill / run_command script), prompt, FT |
| `LOOP` | Same failing action repeated without change | `identical-call streak ≥3`, `repeat#N` | anti-repeat rule + alternative mechanism, penalties |
| `BUDGET_EXPLORE` | Ran out of calls/turns/time before editing (no loop) | `budget-exhausted-before-edit`, high search/read counts, late `first seen` | localization skills, checkpoints, tighter exploration budget |
| `BUDGET_SLOW` | Wall time burned by slow commands or slow generation | high `tool_s` (tests, timeouts) or `llm_s` | targeted tests with `timeout`, shorter outputs |
| `LOCALIZATION` | Edited the wrong place, or never found the gold file | `wrong-file`, `gold-file-never-opened` | ranked search, outline, candidate list |
| `DIAGNOSIS` | Right file, wrong understanding of the bug (hypothesis ≠ gold's change) | thoughts vs gold diff | repro-first, read tests, reviewer |
| `FIX_INCOMPLETE` | Right idea, missed a case / call site / file | gold touches more files/branches than agent | "find all call sites", checklist from issue |
| `FIX_WRONG_API` | Behavior right in spirit but names/messages/signatures differ from what tests expect | AssertionError on exact strings, TypeError on signature | "use exact names from the issue", mirror existing code |
| `REGRESSION` | Fix breaks existing behavior | only non-target tests fail | run existing tests for the module after the last edit |
| `NO_VERIFY_SUBMIT` | Submitted without running any relevant test, and a quick test would have shown the failure | `no-tests-after-last-edit` + failure visible in hidden tests | verify gate, focused test runner |
| `GAVE_UP` | Stopped/submitted empty without hitting a budget | `no-patch` with `submitted`, few calls | stopping rule, "submit best attempt" |
| `CONTEXT_LOSS` | After compaction the agent forgot the plan/file and restarted or drifted | `compacted` then repeated early actions, summary missing key facts | smaller observations, fewer steps |
| `HYGIENE` | Patch contains scratch/test/config changes that break grading | `scratch-in-patch`, `patch-touches-config` | cleanup skill |
| `CAPABILITY` | Mechanics fine, localized fine, reasoning simply insufficient for the change | long careful trajectory, still wrong | FT, sub-agent review, more budget on hard tasks |

Notes
- A resolved task can still carry warning tags (e.g. malformed calls it recovered from). Count those too: they are
  latent risk on harder hidden tasks.
- `MEASUREMENT` tasks should be excluded from the agent-attributable denominator, and their patches judged by reading
  them against gold ("likely pass / likely fail / unclear").
