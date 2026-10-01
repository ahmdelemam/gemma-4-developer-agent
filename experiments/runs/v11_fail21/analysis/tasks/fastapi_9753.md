# fastapi_9753 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `stopped-without-submit`
- labels: resolved, compacted x3, undeclared-tool-call
- budget: tool calls counted 22 / emitted 22 (malformed 0) · LLM calls 25 · wall 370.6s (LLM 285.8s, tools 5.0s)
- context: max prompt 15260 tok · max completion 1810 · compactions 3 · nudges 0 · no-tool turns 0 · length stops 0
- work: first edit at call 19 · edits 2/2 ok · tests run 2 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 1 · scratch scripts written before the first edit 5
- compaction summaries built from agent history: 3/3
- thinking: 22/25 model calls carried thoughts · 11382 completion tokens on those calls
- visible reasoning in 22/22 responses · agent tool results with env errors: 0
- command mix: write-scratch=7, read_file=6, run-script=3, test=2, edit=2, run_skill_script=1, search=1
- files: gold ['fastapi/dependencies/models.py'] (+5/-2) · agent ['fastapi/dependencies/models.py'] (+8/-2)
  - `fastapi/dependencies/models.py`: first seen call 10, read 10, edited 19, in patch True
- hidden tests: {'passed': 12} · target tests (added by test_patch): 1 · failed target 0 · failed other 0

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
diff --git a/fastapi/dependencies/models.py b/fastapi/dependencies/models.py
index 13486dd1..84e79aff 100644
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
@@ -79,7 +79,13 @@ class Dependant:
     def _unwrapped_call(self) -> Any:
         if self.call is None:
             return self.call  # pragma: no cover
-        return inspect.unwrap(self.call)
+        call = self.call
+        while hasattr(call, "__wrapped__") or isinstance(call, partial):
+            if isinstance(call, partial):
+                call = call.func
+            else:
+                call = call.__wrapped__
+        return call
 
     @cached_property
     def is_gen_callable(self) -> bool:

```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [5.764/0.7] 6417tok {undeclared-tool}
  - thought: The user wants to allow using `functools.partial()` with dependables in FastAPI. The issue states that `partial()` works for plain functions but not consistently for async functions or callable classes. I need to find where FastAPI handles dependencies and how it determines if something is a "dependable" (a valid dependency). I'll start by searching for "dependency" and "partia …[+31 chars]
  - run_skill_script({"args": ["\"dependency\"", "\"partial\""], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 53 source files, 429 test files (paths relative to the repo root); terms: dependency, partial\nSource files (best first; similar scores = equally likely, compare them):\n …[+1904 chars]
- **1** t+6.4 [2.808/0.0] 7368tok
  - thought: `fastapi/dependencies/utils.py` seems like a very strong candidate, as it contains `solve_dependencies` and `get_dependant`. The issue mentions "dependables". Let's see how they are identified. I'll examine `fastapi/dependencies/utils.py`.
  - read fastapi/dependencies/utils.py L231-300
  - → ok: 70 lines
- **2** t+9.3 [3.924/0.0] 8325tok
  - thought: The `get_dependant` function uses `get_typed_signature(call)`. If `call` is a `functools.partial`, `get_typed_signature` might be failing or not handling it correctly, especially for async functions or callable classes. Let's find where `get_typed_signature` is defined. It's probably in `fastapi/dependencies/utils.py` or imported from somewhere. I'll search for `def get_typed_s …[+45 chars]
  - $ grep -n "def get_typed_signature" fastapi/dependencies/utils.py
  - → exit=0: 193:def get_typed_signature(call: Callable[..., Any]) -> inspect.Signature:
- **3** t+13.2 [1.314/0.0] 8538tok
  - thought: Let's examine `get_typed_signature`.
  - read fastapi/dependencies/utils.py L193-220
  - → ok: 28 lines
- **4** t+14.5 [14.513/1.3] 8928tok
  - thought: `inspect.signature(call)` should handle `functools.partial` objects. However, the issue says "partial of async and callable classes didn't work consistently". Wait, if `call` is a `functools.partial`, `inspect.unwrap(call)` might not be doing what we expect. `inspect.unwrap` unwraps functions wrapped by decorators (those that use `functools.wraps`). `functools.partial` is not e …[+154 chars]
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from functools import partial from fastapi import FastAPI, Depends from fastapi.testclient import TestClient import inspect app = FastAPI() async def async_dep(a: int, b: int): return a + b # Partial of async function async_dep_partial = partial(async_dep, a=1) class CallableClass: def __call__(self, a: int, b: int): …[+1203 chars]
  - → exit=0: FAILURE: [TypeError("'coroutine' object is not iterable"), TypeError('vars() argument must have __dict__ attribute')] [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_4a650e95-ddd_d6shf1ac/workspace/fastapi/encoders.py", line 337, in jsonable_encoder data = dict(obj) TypeError: 'coroutine' object is not iterable During handling of the above exception, another exception occurred: Traceback (most recent call last): File "/tmp/swegemma_sandbox_4a650e95-ddd …[+199 chars]
- **5** t+30.3 [7.403/0.1] 11541tok {tool-error}
  - thought: The error is `TypeError: 'coroutine' object is not iterable` and `TypeError: vars() argument must have __dict__ attribute`. This is happening in `fastapi/encoders.py` in `jsonable_encoder`. This suggests that the dependency was not awaited, and the coroutine was passed to the encoder. Wait, if `async_dep_partial` is a `partial` of an `async def` function, it's still a callable  …[+271 chars]
  - $ python3 -c "import asyncio; from functools import partial; async def f(): pass; print(f'iscoroutinefunction(f): {asyncio.iscoroutinefunction(f)}'); print(f'iscoroutinefunction(partial(f)): {asyncio.iscoroutinefunction(partial(f))}')"
  - → error: CommandError: File "<string>", line 1 import asyncio; from functools import partial; async def f(): pass; print(f'iscoroutinefunction(f): {asyncio.iscoroutinefunction(f)}'); print(f'iscoroutinefunction(partial(f)): {asyncio.iscoroutinefunction(partial(f))}') ^^^^^ SyntaxError: invalid syntax [exit=1] File "<string>", line 1 import asyncio; from functools import partial; async def f(): pass; print(f'iscoroutinefunction(f): {asyncio.iscoroutinefunction(f)}'); print(f'iscoroutin …[+27 chars]
- **6** t+37.8 [3.609/0.1] 12038tok
  - thought: Ah, `async def` is not allowed in a one-liner like that in some Python versions or it just failed. Let me use a script.
  - $ cat > /tmp/check_async.py <<'EOF' import asyncio from functools import partial import inspect async def f(): pass print(f'iscoroutinefunction(f): {inspect.iscoroutinefunction(f)}') print(f'iscoroutinefunction(partial(f)): {inspect.iscoroutinefunction(partial(f))}') EOF python3 /tmp/check_async.py
  - → exit=0: iscoroutinefunction(f): True iscoroutinefunction(partial(f)): True
- **7** t+41.5 [1.337/0.0] 12241tok
  - thought: Wait, `inspect.iscoroutinefunction(partial(f))` is `True`? Let me check the Python version.
  - $ python3 --version
  - → exit=0: Python 3.13.15
- **8** t+42.9 [4.294/0.0] 12337tok
  - thought: In Python 3.13, `inspect.iscoroutinefunction` might have been updated to handle `partial`. Let me check what `inspect.iscoroutinefunction` does. Wait, the reproduction failed with `TypeError: 'coroutine' object is not iterable` in `jsonable_encoder`. This means the result of the dependency was a coroutine, and it was not awaited. Let's see where FastAPI calls the dependency. It …[+142 chars]
  - read fastapi/dependencies/utils.py L567-642
  - → ok: 76 lines
- **9** t+47.2 [2.081/0.0] 13480tok
  - thought: I need to see more of `solve_dependencies` to see how it calls the dependency.
  - read fastapi/dependencies/utils.py L643-750
  - → ok: 108 lines
- **10** t+49.3 [4.853/0.0] 14793tok
  - thought: The key part is: ```python elif use_sub_dependant.is_coroutine_callable: solved = await call(**solved_result.values) else: solved = await run_in_threadpool(call, **solved_result.values) ``` It uses `use_sub_dependant.is_coroutine_callable`. `use_sub_dependant` is a `Dependant` object. Let's see how `Dependant` is defined and how `is_coroutine_callable` is calculated. `Dependant …[+41 chars]
  - read fastapi/dependencies/models.py
  - → ok: 113 lines
  ── compaction-summary-request @call 11
     summary the model will continue from: The conversation follows an AI agent (`swe_agent`) tasked with resolving an issue in the `fastapi/fastapi` repository where `functools.partial()` does not work consistently when used as a dependency, specifically for async functions and callable classes. **Key Information and Findings:** * **The Problem:** While `functools.partial()` works for plain functions, it fails for async functions and callable classes used as dependables. This often results in the dependency not being awaited, leading to errors like `TypeError: 'coroutine' object is not iterable` when the resulting coroutine is passed to the `jsonable_encoder`. * **Technical Analysis:** The agent identified `fasta …[+811 chars]
  ── context-reset (post-compaction) @call 12
- **12** t+70.1 [19.83/0.1] 7859tok
  - thought: The `is_coroutine_callable` property: ```python @cached_property def is_coroutine_callable(self) -> bool: if inspect.isroutine(self._unwrapped_call): return iscoroutinefunction(self._unwrapped_call) if inspect.isclass(self._unwrapped_call): return False dunder_call = getattr(self._unwrapped_call, \"__call__\", None) # noqa: B004 return iscoroutinefunction(dunder_call) ``` And ` …[+979 chars]
  - $ cat > /tmp/test_partial.py <<'EOF' import functools import inspect import asyncio async def async_func(): return 1 def sync_func(): return 1 partial_async = functools.partial(async_func) partial_sync = functools.partial(sync_func) print(f"async_func: {inspect.iscoroutinefunction(async_func)}") print(f"partial_async: {inspect.iscoroutinefunction(partial_async)}") # …[+542 chars]
  - → exit=0: async_func: True partial_async: True partial_async.__call__: False is_coroutine_partial(partial_async): True is_coroutine_partial(partial_sync): False
- **13** t+90.1 [4.632/0.0] 8680tok
  - thought: Wait, `inspect.iscoroutinefunction(partial_async)` returned `True`! Wait, what? ``` partial_async: True ``` Let me re-read the output. ``` async_func: True partial_async: True partial_async.__call__: False is_coroutine_partial(partial_async): True is_coroutine_partial(partial_sync): False ``` If `inspect.iscoroutinefunction(partial_async)` is `True`, then why did the reproducti …[+193 chars]
  - $ python3 --version
  - → exit=0: Python 3.13.15
- **14** t+94.7 [33.37/1.0] 8923tok {tool-error}
  - thought: In Python 3.13, `inspect.iscoroutinefunction` might have been updated to handle `partial`. Let's check the reproduction script again. The reproduction script was: ```python import functools from fastapi import FastAPI, Depends from fastapi.testclient import TestClient import pytest async def async_dep(): return "async_dep" def sync_dep(): return "sync_dep" class CallableDep: as …[+1792 chars]
  - $ cat > /tmp/repro.py <<'EOF' import functools from fastapi import FastAPI, Depends from fastapi.testclient import TestClient import pytest async def async_dep(): return "async_dep" def sync_dep(): return "sync_dep" class CallableDep: async def __call__(self): return "callable_async_dep" def __call_sync__(self): return "callable_sync_dep" def …[+2010 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_4a650e95-ddd_d6shf1ac/workspace/fastapi/encoders.py", line 337, in jsonable_encoder data = dict(obj) TypeError: 'coroutine' object is not iterable During handling of the above exception, another exception occurred: Traceback (most recent call last): File "/tmp/swegemma_sandbox_4a650e95-ddd_d6shf1ac/workspace/fastapi/encoders.py", line 342, in jsonable_encoder data = vars(obj) TypeError: vars() argume …[+29 chars]
- **15** t+129.1 [11.957/0.1] 14275tok
  - thought: The reproduction failed as expected. `TypeError: 'coroutine' object is not iterable` in `jsonable_encoder`. This confirms that the result of the dependency was a coroutine, meaning it was not awaited. Now let's look at `is_coroutine_callable` in `fastapi/dependencies/models.py` again. ```python @cached_property def is_coroutine_callable(self) -> bool: if inspect.isroutine(self. …[+529 chars]
  - $ cat > /tmp/test_partial_routine.py <<'EOF' import functools import inspect import asyncio async def async_func(): return 1 partial_async = functools.partial(async_func) print(f"isroutine(partial_async): {inspect.isroutine(partial_async)}") EOF python3 /tmp/test_partial_routine.py
  - → exit=0: isroutine(partial_async): False
- **16** t+141.1 [43.132/0.1] 14712tok
  - thought: Aha! `inspect.isroutine(partial_async)` is `False`. So it goes to: ```python if inspect.isclass(self._unwrapped_call): return False dunder_call = getattr(self._unwrapped_call, \"__call__\", None) # noqa: B004 return iscoroutinefunction(dunder_call) ``` `partial_async` is not a class. `dunder_call` is `partial_async.__call__`. And `iscoroutinefunction(partial_async.__call__)` is …[+4815 chars]
  - $ cat > /tmp/test_partial_gen.py <<'EOF' import functools import inspect import asyncio def gen_func(): yield 1 async def async_gen_func(): yield 1 partial_gen = functools.partial(gen_func) partial_async_gen = functools.partial(async_gen_func) print(f"isgeneratorfunction(partial_gen): {inspect.isgeneratorfunction(partial_gen)}") print(f"isasyncgenfunction(partial_asyn …[+95 chars]
  - → exit=0: isgeneratorfunction(partial_gen): True isasyncgenfunction(partial_async_gen): True
  ── compaction-summary-request @call 17
     summary the model will continue from: The conversation continues with the `swe_agent` digging deeper into how FastAPI detects whether a dependency is a coroutine. **Key Information and Findings:** * **Logic Analysis:** The agent pinpointed the issue to the `is_coroutine_callable` property within the `Dependant` class in `fastapi/dependencies/models.py`. This property determines if a dependency should be awaited. * **The `unwrap` Limitation:** The agent discovered that `inspect.unwrap` (used in `_unwrapped_call`) does not unwrap `functools.partial` objects, only functions wrapped with `@functools.wraps`. * **Contradictory Evidence:** Upon running a test script, the agent found that `inspect.iscoroutinefunction …[+811 chars]
  ── context-reset (post-compaction) @call 18
- **18** t+207.0 [40.712/0.0] 11614tok
  - thought: Yes, in Python 3.13, `inspect.isgeneratorfunction` and `inspect.isasyncgenfunction` also handle `partial` objects. So the issue is specifically with `is_coroutine_callable` because it has that `if inspect.isroutine(self._unwrapped_call):` check. ```python @cached_property def is_coroutine_callable(self) -> bool: if inspect.isroutine(self._unwrapped_call): return iscoroutinefunc …[+4191 chars]
  - read fastapi/dependencies/models.py L1-100
  - → ok: 100 lines
- **19** t+247.7 [22.395/0.1] 14299tok
  - thought: Wait, `_unwrapped_call` uses `inspect.unwrap(self.call)`. ```python @cached_property def _unwrapped_call(self) -> Any: if self.call is None: return self.call # pragma: no cover return inspect.unwrap(self.call) ``` And as I found, `inspect.unwrap` does not unwrap `functools.partial`. So I should change this to also unwrap `partial` objects. Wait, I need to import `functools`. It …[+1848 chars]
  - $ cat > /tmp/old.txt <<'OLD_EOF' from functools import cached_property OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' from functools import cached_property, partial NEW_EOF python3 - <<'PY_EOF' import pathlib, py_compile; p = pathlib.Path("fastapi/dependencies/models.py"); s = p.read_text() o = open("/tmp/old.txt").read(); n = open("/tmp/new.txt").read() c = s.count(o); assert c == 1, "O …[+172 chars]
  - → exit=0: edited, compiles
- **20** t+270.2 [8.651/0.1] 15260tok
  - thought: Now update `_unwrapped_call`.
  - $ cat > /tmp/old.txt <<'OLD_EOF' @cached_property def _unwrapped_call(self) -> Any: if self.call is None: return self.call # pragma: no cover return inspect.unwrap(self.call) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' @cached_property def _unwrapped_call(self) -> Any: if self.call is None: return self.call # pragma: no …[+655 chars]
  - → exit=0: edited, compiles
  ── compaction-summary-request @call 21
     summary the model will continue from: The conversation continues as the `swe_agent` identifies the specific logic failure causing the bug. **Key Information and Findings:** * **The Root Cause:** The agent discovered that while `inspect.iscoroutinefunction()` returns `True` for `functools.partial` objects wrapping async functions (in Python 3.13), `inspect.isroutine()` returns `False` for those same objects. * **Logic Failure Path:** Because `inspect.isroutine` is `False`, the `is_coroutine_callable` logic in `fastapi/dependencies/models.py` skips the primary check and instead checks `iscoroutinefunction` on the object's `__call__` method. Since `partial.__call__` is not a coroutine function, the property retu …[+811 chars]
  ── context-reset (post-compaction) @call 22
- **22** t+304.0 [25.873/0.7] 8035tok
  - thought: Now I should verify this fix with a reproduction script. I'll create a reproduction script that uses `functools.partial` with an async function as a dependency. The issue says: "partial of async and callable classes didn't work consistently." Let's test: 1. `partial(async_func)` 2. `partial(SyncCallableWithAsyncCall)` 3. `partial(AsyncCallableWithAsyncCall)` (if that makes sens …[+1500 chars]
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from functools import partial from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() async def async_dep(): return "async_dep" class AsyncCallableDep: async def __call__(self): return "async_callable_dep" class SyncCallableDep: def __call__(self): return "sync_call …[+966 chars]
  - → exit=0: Testing /test1... Testing /test2... Testing /test3... All tests passed!
- **23** t+330.5 [20.76/0.6] 9095tok
  - thought: The repro passed! This means the fix is working. Wait, I should also check if `is_gen_callable` and `is_async_gen_callable` are also fixed by this change. ```python import asyncio from functools import partial from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() def gen_dep(): yield "gen_dep" async def async_gen_dep(): yield "async_gen_ …[+955 chars]
  - $ cat > /tmp/repro_gen.py <<'EOF' import asyncio from functools import partial from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() def gen_dep(): yield "gen_dep" async def async_gen_dep(): yield "async_gen_dep" class AsyncGenCallableDep: async def __call__(self): yield "async_gen_callable_dep" # Test 4: partial(g …[+939 chars]
  - → exit=0: Testing /test4... Testing /test5... Testing /test6... All tests passed!
- **24** t+351.9 [2.619/None] 10060tok {undeclared-tool}
  - thought: Everything seems to be working correctly. I've implemented the unwrapping of `functools.partial` in `_unwrapped_call`, which fixes the issue for coroutines, generators, and async generators, whether they are plain functions or callable classes. I'll now run verify.py.
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → no-result: (no tool result recorded: budget/time ended the task)
