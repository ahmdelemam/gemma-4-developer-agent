# fastapi_9753 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, malformed-calls x1, late-first-edit (call 34), no-tests-after-last-edit, compacted x4, nudged
- budget: tool calls counted 36 / emitted 37 (malformed 1) · LLM calls 43 · wall 166.2s (LLM 132.8s, tools 5.7s)
- context: max prompt 17586 tok · max completion 521 · compactions 4 · nudges 1 · no-tool turns 2 · length stops 0
- work: first edit at call 34 · edits 2/3 ok · tests run 0 (0 after last edit) · max identical streak 2
- near-duplicate consecutive calls 9 · scratch scripts written before the first edit 4
- compaction summaries built from agent history: 1/4
- malformed calls: 1 from call 5 · recovered afterwards: True (edit_file: 0 malformed, valid edit landed later: None) · shapes {'tool-call-as-text': 1}
- ⚠ tool calls written as text (lost turns): 1
- visible reasoning in 2/39 responses · agent tool results with env errors: 0
- command mix: read_file=13, search=8, run-script=6, write-scratch=4, edit=3, compile=2, submit_patch=1
- files: gold ['fastapi/dependencies/models.py'] (+5/-2) · agent ['fastapi/dependencies/models.py'] (+6/-2)
  - `fastapi/dependencies/models.py`: first seen call 14, read 14, edited 34, in patch True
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
index 13486dd1..d6c72617 100644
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
@@ -79,7 +79,11 @@ class Dependant:
     def _unwrapped_call(self) -> Any:
         if self.call is None:
             return self.call  # pragma: no cover
-        return inspect.unwrap(self.call)
+        
+        call = self.call
+        while isinstance(call, partial):
+            call = call.func
+        return inspect.unwrap(call)
 
     @cached_property
     def is_gen_callable(self) -> bool:

```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [3.043/0.0] 5555tok
  - $ grep -rn "partial" --include=*.py . | head -30
  - → exit=0: ./fastapi/routing.py:92: func if is_async_callable(func) else functools.partial(run_in_threadpool, func) # type:ignore ./tests/test_callable_endpoint.py:1:from functools import partial ./tests/test_callable_endpoint.py:12:endpoint = partial(main, "foo") ./tests/test_callable_endpoint.py:22:def test_partial(): ./scripts/translate.py:750: "UNLESS you were instructed earlier to behave different, there MUST NOT be whole sentences or partial sentences in the updated translation, w …[+191 chars]
- **1** t+3.1 [0.961/0.0] 5868tok
  - $ grep -rn "dependable" --include=*.py . | head -30
  - → exit=0: ./fastapi/param_functions.py:2226: A "dependable" callable (like a function). ./fastapi/param_functions.py:2272: It takes a single "dependable" callable (like a function). ./fastapi/param_functions.py:2306: A "dependable" callable (like a function). ./fastapi/param_functions.py:2353: It takes a single "dependable" callable (like a function).
- **2** t+4.1 [0.9/0.0] 6067tok
  - $ grep -rn "Depends" --include=*.py fastapi/ | head -30
  - → exit=0: fastapi/applications.py:33:from fastapi.params import Depends fastapi/applications.py:342: Optional[Sequence[Depends]], fastapi/applications.py:354: from fastapi import Depends, FastAPI fastapi/applications.py:358: app = FastAPI(dependencies=[Depends(func_dep_1), Depends(func_dep_2)]) fastapi/applications.py:1149: dependencies: Optional[Sequence[Depends]] = None, fastapi/applications.py:1207: dependencies: Optional[Sequence[Depends]] = None, fastapi/applications.py:1266: depe …[+142 chars]
- **3** t+5.0 [1.143/0.0] 6899tok
  - $ grep -rn "class Depends" fastapi/ | head -30
  - → exit=0: fastapi/params.py:766:class Depends:
- **4** t+6.1 [0.693/0.0] 6983tok
  - read fastapi/params.py L766-
  - → ok: 9 lines
- **5** t+6.8 [0.706/0.0] 7170tok fin=stop {no-tool-call, text-tool-call}
  - thought: <|tool_call>call:grep -rn "get_dependant" fastapi/ | head -30<|"|>}<tool_call|>
  - (no tool call)
  - → text: 
  ── nudge @call 6: Your previous response reached the token limit before the tool call finished closing (<|tool_call|> was cut off). Do NOT repeat your prior reasoning in thought—emit your next tool  …[+106 chars]
- **6** t+7.6 [0.739/0.0] 7264tok
  - $ grep -rn "get_dependant" fastapi/ | head -30
  - → exit=0: fastapi/dependencies/utils.py:131: return get_dependant( fastapi/dependencies/utils.py:231:def get_dependant( fastapi/dependencies/utils.py:283: sub_dependant = get_dependant( fastapi/dependencies/utils.py:610: use_sub_dependant = get_dependant( fastapi/routing.py:41: get_dependant, fastapi/routing.py:477: self.dependant = get_dependant( fastapi/routing.py:630: self.dependant = get_dependant(
- **7** t+8.3 [0.82/0.0] 7487tok
  - read fastapi/dependencies/utils.py L231-
  - → ok: 150 lines TRUNCATED
- **8** t+9.2 [1.71/0.0] 9124tok
  - read fastapi/dependencies/utils.py L1-100
  - → ok: 100 lines
- **9** t+10.9 [10.936/1.3] 10089tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from functools import partial from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() def get_token(token: str = "default"): return token async def get_async_token(token: str = "default"): return token class TokenCallable: def __call__(self, token: str = "default"): return …[+1167 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_d0f3c6a8-790_bmzeg89y/workspace/fastapi/encoders.py", line 337, in jsonable_encoder data = dict(obj) TypeError: 'coroutine' object is not iterable During handling of the above exception, another exception occurred: Traceback (most recent call last): File "/tmp/swegemma_sandbox_d0f3c6a8-790_bmzeg89y/workspace/fastapi/encoders.py", line 342, in jsonable_encoder data = vars(obj) TypeError: vars() argume …[+29 chars]
- **10** t+23.1 [3.376/0.0] 14614tok
  - $ grep -rn "is_async_callable" fastapi/ | head -30
  - → exit=0: fastapi/routing.py:65:from starlette._utils import is_async_callable fastapi/routing.py:92: func if is_async_callable(func) else functools.partial(run_in_threadpool, func) # type:ignore [stderr] grep: fastapi/__pycache__/routing.cpython-313.pyc: binary file matches
  ── compaction-summary-request @call 11
     summary the model will continue from: The conversation is currently at the very beginning of a software engineering task for the `fastapi/fastapi` repository. **Key Information:** - **Goal:** The objective is to ensure that `functools.partial()` works consistently when used with "dependables" (dependencies), specifically addressing inconsistencies with async functions and callable classes. - **Context:** The user provided a problem statement and repository layout, noting that `test_dependency_class.py` was renamed to `test_dependency_types.py` to cover a broader scope. - **Constraints:** The agent has a strict budget (6 minutes, 40 tool calls) and must operate within a restricted offline environment. **Progre …[+632 chars]
  ── context-reset (post-compaction) @call 12
- **12** t+33.4 [4.61/0.0] 8619tok {repeat#2}
  - $ grep -rn "get_dependant" fastapi/ | head -30
  - → exit=0: fastapi/dependencies/utils.py:131: return get_dependant( fastapi/dependencies/utils.py:231:def get_dependant( fastapi/dependencies/utils.py:283: sub_dependant = get_dependant( fastapi/dependencies/utils.py:610: use_sub_dependant = get_dependant( fastapi/routing.py:41: get_dependant, fastapi/routing.py:477: self.dependant = get_dependant( fastapi/routing.py:630: self.dependant = get_dependant( [stderr] grep: fastapi/dependencies/__pycache__/utils.cpython-313.pyc: binary file m …[+77 chars]
- **13** t+38.1 [1.019/0.0] 8896tok
  - read fastapi/dependencies/utils.py L231-350
  - → ok: 120 lines
- **14** t+39.1 [1.628/0.0] 10288tok
  - read fastapi/dependencies/models.py L1-100
  - → ok: 100 lines
- **15** t+40.7 [1.61/0.0] 11505tok
  - read fastapi/dependencies/models.py L100-113
  - → ok: 14 lines
- **16** t+42.4 [12.19/0.7] 11793tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from functools import partial from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() def get_token(token: str = "default"): return token async def get_async_token(token: str = "default"): return token class TokenCallable: def __call__(self, token: str = "default"): return …[+1339 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_d0f3c6a8-790_bmzeg89y/workspace/fastapi/encoders.py", line 337, in jsonable_encoder data = dict(obj) TypeError: 'coroutine' object is not iterable During handling of the above exception, another exception occurred: Traceback (most recent call last): File "/tmp/swegemma_sandbox_d0f3c6a8-790_bmzeg89y/workspace/fastapi/encoders.py", line 342, in jsonable_encoder data = vars(obj) TypeError: vars() argume …[+29 chars]
  - ⟳ identical call and result repeated 1 more time(s): calls 17–17
  ── compaction-summary-request @call 18
     summary the model will continue from: The conversation is in the initial stages of a software engineering task for the `fastapi/fastapi` repository. **Objective** The goal is to ensure `functools.partial()` works consistently when used as a dependency ("dependable"), specifically resolving inconsistencies occurring with async functions and callable classes. **Current Status** - **Progress:** The agent has begun the analysis phase, attempting to locate the `get_dependant` function using `grep` to understand dependency resolution logic. - **Interruption:** The process was interrupted by a token limit error during the first tool call. **Unresolved Tasks** - Identify the specific logic governing dependable resolu …[+197 chars]
  ── context-reset (post-compaction) @call 19
- **19** t+75.1 [7.07/0.0] 12358tok
  - read fastapi/dependencies/models.py L50-100
  - → ok: 51 lines
- **20** t+82.2 [12.149/0.7] 12998tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from functools import partial from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() def get_token(token: str = "default"): return token async def get_async_token(token: str = "default"): return token class TokenCallable: def __call__(self, token: str = "default"): return …[+1271 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_d0f3c6a8-790_bmzeg89y/workspace/fastapi/encoders.py", line 337, in jsonable_encoder data = dict(obj) TypeError: 'coroutine' object is not iterable During handling of the above exception, another exception occurred: Traceback (most recent call last): File "/tmp/swegemma_sandbox_d0f3c6a8-790_bmzeg89y/workspace/fastapi/encoders.py", line 342, in jsonable_encoder data = vars(obj) TypeError: vars() argume …[+29 chars]
- **21** t+95.0 [4.141/0.0] 17586tok {repeat#2}
  - read fastapi/dependencies/models.py L100-113
  - → ok: 14 lines
  ── compaction-summary-request @call 22
     summary the model will continue from: The agent is investigating an issue in the `fastapi/fastapi` repository where `functools.partial()` behaves inconsistently when used as a dependency, particularly with async functions and callable classes. **Key Progress:** * **Objective:** Ensure consistent resolution of `functools.partial()` as a "dependable." * **Current Action:** The agent started the analysis phase by searching for the `get_dependant` function to understand the dependency resolution logic. **Unresolved Tasks:** * Analyze the logic governing dependable resolution to identify the root cause of the inconsistency. * Implement a fix to handle `functools.partial()` across async and callable types. * Verify …[+78 chars]
  ── context-reset (post-compaction) @call 23
- **23** t+102.4 [4.582/0.0] 8365tok
  - $ grep -rn "iscoroutinefunction" fastapi/dependencies/models.py
  - → exit=0: 13: from inspect import iscoroutinefunction 15: from asyncio import iscoroutinefunction 101: return iscoroutinefunction(self._unwrapped_call) 105: return iscoroutinefunction(dunder_call)
- **24** t+107.0 [1.009/0.0] 8498tok
  - read fastapi/dependencies/models.py L40-60
  - → ok: 21 lines
- **25** t+108.0 [1.149/0.0] 8869tok
  - read fastapi/dependencies/models.py L60-80
  - → ok: 21 lines
- **26** t+109.2 [1.0/0.0] 9141tok
  - read fastapi/dependencies/models.py L80-90
  - → ok: 11 lines
- **27** t+110.2 [1.754/0.1] 9380tok {tool-error}
  - $ python3 -c "import inspect; from functools import partial; async def f(): pass; p = partial(f); print(f'isroutine: {inspect.isroutine(p)}'); print(f'unwrap: {inspect.unwrap(p)}')"
  - → error: CommandError: File "<string>", line 1 import inspect; from functools import partial; async def f(): pass; p = partial(f); print(f'isroutine: {inspect.isroutine(p)}'); print(f'unwrap: {inspect.unwrap(p)}') ^^^^^ SyntaxError: invalid syntax [exit=1] File "<string>", line 1 import inspect; from functools import partial; async def f(): pass; p = partial(f); print(f'isroutine: {inspect.isroutine(p)}'); print(f'unwrap: {inspect.unwrap(p)}') ^^^^^ SyntaxError: invalid syntax
- **28** t+112.0 [1.822/0.1] 9671tok
  - $ python3 -c "import inspect; from functools import partial; async def f(): pass p = partial(f) print(f'isroutine: {inspect.isroutine(p)}') print(f'unwrap: {inspect.unwrap(p)}')"
  - → exit=0: isroutine: False unwrap: functools.partial(<function f at 0x7aa16962afc0>)
- **29** t+113.9 [2.892/0.1] 9817tok
  - $ python3 -c "import inspect; from functools import partial; async def f(): pass p = partial(f) print(f'isroutine: {inspect.isroutine(p)}') print(f'unwrap: {inspect.unwrap(p)}') print(f'iscoroutinefunction: {inspect.iscoroutinefunction(p)}') print(f'iscoroutinefunction(p.func): {inspect.iscoroutinefunction(p.func)}')"
  - → exit=0: isroutine: False unwrap: functools.partial(<function f at 0x7a22144befc0>) iscoroutinefunction: True iscoroutinefunction(p.func): True
- **30** t+116.9 [2.626/0.1] 10027tok
  - $ python3 -c "import inspect; from functools import partial; class C: def __call__(self): pass c = C() p = partial(c) print(f'isroutine: {inspect.isroutine(p)}') print(f'unwrap: {inspect.unwrap(p)}') print(f'iscoroutinefunction: {inspect.iscoroutinefunction(p)}')"
  - → exit=0: isroutine: False unwrap: functools.partial(<__main__.C object at 0x7f5a18681400>) iscoroutinefunction: False
- **31** t+119.6 [2.586/0.1] 10217tok
  - $ python3 -c "import inspect; from functools import partial; class C: async def __call__(self): pass c = C() p = partial(c) print(f'isroutine: {inspect.isroutine(p)}') print(f'unwrap: {inspect.unwrap(p)}') print(f'iscoroutinefunction: {inspect.iscoroutinefunction(p)}')"
  - → exit=0: isroutine: False unwrap: functools.partial(<__main__.C object at 0x7f97f58cd400>) iscoroutinefunction: False
- **32** t+122.2 [2.117/0.1] 10407tok
  - $ python3 -c "import inspect; from functools import partial; class C: async def __call__(self): pass c = C() p = partial(c) print(f'iscoroutinefunction(p.func.__call__): {inspect.iscoroutinefunction(p.func.__call__)}')"
  - → exit=0: iscoroutinefunction(p.func.__call__): True
- **33** t+124.4 [1.025/0.0] 10551tok
  - read fastapi/dependencies/models.py L80-113
  - → ok: 34 lines
- **34** t+125.5 [7.383/0.1] 11121tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' @cached_property def _unwrapped_call(self) -> Any: if self.call is None: return self.call # pragma: no cover return inspect.unwrap(self.call) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' @cached_property def _unwrapped_call(self) -> Any: if self.call is None: return self.call # pragma: no …[+480 chars]
  - → exit=0: edited
- **35** t+132.9 [1.102/0.7] 11500tok {tool-error}
  - $ python -m py_compile fastapi/dependencies/models.py && python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_d0f3c6a8-790_bmzeg89y/tmp/repro.py", line 27, in <module> @app.get("/func") ~~~~~~~^^^^^^^^^ File "/tmp/swegemma_sandbox_d0f3c6a8-790_bmzeg89y/workspace/fastapi/routing.py", line 1072, in decorator self.add_api_route( ~~~~~~~~~~~~~~~~~~^ path, ^^^^^ ...<23 lines>... generate_unique_id_function=generate_unique_id_function, ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/tmp/swegemm …[+29 chars]
- **36** t+134.8 [5.966/0.1] 13198tok {tool-error}
  - $ cat > /tmp/old.txt <<'OLD_EOF' from inspect import iscoroutinefunction from asyncio import iscoroutinefunction OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' from inspect import iscoroutinefunction from asyncio import iscoroutinefunction from functools import partial NEW_EOF python3 - <<'PY_EOF' import pathlib; p = pathlib.Path("fastapi/dependencies/models.py"); s = p.read_text() o = o …[+213 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly
- **37** t+140.8 [1.025/0.0] 13601tok
  - read fastapi/dependencies/models.py L1-20
  - → ok: 20 lines
- **38** t+141.9 [4.574/0.1] 13906tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' from functools import cached_property OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' from functools import cached_property, partial NEW_EOF python3 - <<'PY_EOF' import pathlib; p = pathlib.Path("fastapi/dependencies/models.py"); s = p.read_text() o = open("/tmp/old.txt").read(); n = open("/tmp/new.txt").read() c = s.count(o); assert c == 1, "OLD matched % …[+108 chars]
  - → exit=0: edited
- **39** t+146.5 [0.977/0.7] 14174tok {repeat#2}
  - $ python -m py_compile fastapi/dependencies/models.py && python /tmp/repro.py
  - → exit=0: Testing partial func... Response: {'token': 'fixed'} Testing partial async... Response: {'token': 'fixed_async'} Testing partial class... Response: {'token': 'fixed_class'} All tests passed!
- **40** t+148.2 [0.371/0.0] 14344tok
  - submit_patch()
  - → ok: {'patch_size': 872, 'files_changed': 1}
  ── compaction-summary-request @call 41
     summary the model will continue from: The agent is investigating an issue in the `fastapi/fastapi` repository regarding inconsistent behavior when using `functools.partial()` as a dependency, specifically involving async functions and callable classes. **Key Progress:** * **Objective:** Standardize the resolution of `functools.partial()` to ensure it is consistently treated as a "dependable." * **Current Status:** The agent has begun the analysis phase by locating the `get_dependant` function to examine the dependency resolution logic. **Unresolved Tasks:** * Identify the root cause of the resolution inconsistency within the current logic. * Implement a fix that supports `functools.partial()` across both asyn …[+101 chars]
  ── context-reset (post-compaction) @call 42
- **42** t+151.9 [3.84/None] 3341tok fin=stop {no-tool-call}
  - thought: // The issue was that `functools.partial` objects were not consistently handled as dependables in FastAPI's dependency resolution logic, particularly when they wrapped async functions or callable classes. I modified `fastapi/dependencies/models.py` to explicitly check for `partial` objects and resolve them to their underlying callable using the `.func` attribute. This ensures t …[+265 chars]
  - (no tool call)
  - → text: 
