# fastapi_9753 — FAILED · budget-exhausted-before-edit (time-limit)

- repo `fastapi/fastapi` · end `time-limit` · error: Agent exceeded session timeout (6 min)
- labels: budget-exhausted-before-edit (time-limit), compacted x1, undeclared-tool-call
- budget: tool calls counted 5 / emitted 5 (malformed 0) · LLM calls 6 · wall 363.8s (LLM 37.8s, tools 2.5s)
- context: max prompt 14780 tok · max completion 593 · compactions 1 · nudges 0 · no-tool turns 0 · length stops 0
- work: first edit at call None · edits 0/0 ok · tests run 0 (0 after last edit) · max identical streak 1
- near-duplicate consecutive calls 1 · scratch scripts written before the first edit 2
- compaction summaries built from agent history: 0/1
- ⚠ stall: 322.3s of wall time after the last trace event (beyond grading): hung or runaway model call
- visible reasoning in 0/5 responses · agent tool results with env errors: 0
- command mix: read_file=2, write-scratch=2, run_skill_script=1
- files: gold ['fastapi/dependencies/models.py'] (+5/-2) · agent [] (+0/-0)
  - `fastapi/dependencies/models.py`: first seen call 2, read 2, edited None, in patch False
- hidden tests: no summary · target tests (added by test_patch): 1 · failed target 0 · failed other 0

## Issue
```text
✨ Allow using dependables with `functools.partial()`

Discussion: https://github.com/tiangolo/fastapi/discussions/9744

Using `functools.partial()` with dependables feels like a very obvious idiom. `partial()` already works for dependables that are plain function, but it doesn't work consistently, partial of async and callable classes didn't work consistently.

This PR makes partial() work consistently in all combinations.

test_dependency_class.py have been renamed to test_dependency_types.py to reflect its bigger scope now.

There's quite a bit of repetition in the tests, part of me wants to just refactor those; but another part of me also wants to keep the tests simple.
```
## Gold patch
```diff
--- a/fastapi/dependencies/models.py
+++ b/fastapi/dependencies/models.py
@@ -1,7 +1,7 @@
 import inspect
 import sys
 from dataclasses import dataclass, field
-from functools import cached_property
+from functools import cached_property, partial
 from typing import Any, Callable, List, Optional, Sequence, Union
 
 from fastapi._compat import ModelField
@@ -79,7 +79,10 @@ def _uses_scopes(self) -> bool:
     def _unwrapped_call(self) -> Any:
         if self.call is None:
             return self.call  # pragma: no cover
-        return inspect.unwrap(self.call)
+        unwrapped = inspect.unwrap(self.call)
+        if isinstance(unwrapped, partial):
+            unwrapped = unwrapped.func
+        return unwrapped
 
     @cached_property
     def is_gen_callable(self) -> bool:
```
## Hidden-test expectations (added test_patch lines that pin exact behavior)
```text
assert response.status_code == 200, response.text
assert response.json() == value
```
## Agent patch
```diff
(empty)
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [3.917/0.6] 6330tok {undeclared-tool}
  - run_skill_script({"args": ["functools.partial", "dependables", "dependency"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': 'find_code: 54 source files, 429 test files (paths relative to the repo root); terms: dependables, dependency, functools, partial\nSource files (best first):\n1. .adk_exec_8581775e.py (score 11.3)\n L8 def _ …[+1850 chars]
- **1** t+4.5 [1.211/0.0] 7198tok
  - read fastapi/dependencies/utils.py L231-
  - → ok: 150 lines TRUNCATED
- **2** t+5.8 [1.489/0.0] 8835tok
  - read fastapi/dependencies/models.py
  - → ok: 113 lines
- **3** t+7.3 [14.282/1.3] 10196tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from functools import partial from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() def dep_func(q: str = "default"): return q async def async_dep_func(q: str = "default"): return q class DepClass: def __call__(self, q: str = "default"): return q class AsyncDepClass: …[+1504 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_63cbc2c3-038_nn7adrx0/workspace/fastapi/encoders.py", line 337, in jsonable_encoder data = dict(obj) TypeError: 'coroutine' object is not iterable During handling of the above exception, another exception occurred: Traceback (most recent call last): File "/tmp/swegemma_sandbox_63cbc2c3-038_nn7adrx0/workspace/fastapi/encoders.py", line 342, in jsonable_encoder data = vars(obj) TypeError: vars() argume …[+29 chars]
- **4** t+22.8 [16.881/0.6] 14780tok {repeat#2}
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from functools import partial from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() def dep_func(q: str = "default"): return q async def async_dep_func(q: str = "default"): return q class DepClass: def __call__(self, q: str = "default"): return q class AsyncDepClass: …[+1504 chars]
  - → no-result: (no tool result recorded: budget/time ended the task)
