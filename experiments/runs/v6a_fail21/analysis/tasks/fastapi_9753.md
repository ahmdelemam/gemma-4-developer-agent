# fastapi_9753 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, late-first-edit (call 25), compacted x3
- budget: tool calls counted 36 / emitted 37 (malformed 0) · LLM calls 41 · wall 198.4s (LLM 165.4s, tools 8.8s)
- context: max prompt 16998 tok · max completion 477 · compactions 3 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 25 · edits 4/6 ok · tests run 3 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 8 · scratch scripts written before the first edit 7
- compaction summaries built from agent history: 0/3
- visible reasoning in 0/38 responses · agent tool results with env errors: 0
- command mix: search=9, read_file=9, write-scratch=7, edit=6, test=3, run-script=1, compile=1, submit_patch=1
- files: gold ['fastapi/dependencies/models.py'] (+5/-2) · agent ['fastapi/dependencies/models.py'] (+18/-9)
  - `fastapi/dependencies/models.py`: first seen call 15, read 17, edited 25, in patch True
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
index 13486dd1..ec2d9823 100644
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
@@ -83,25 +83,34 @@ class Dependant:
 
     @cached_property
     def is_gen_callable(self) -> bool:
-        if inspect.isgeneratorfunction(self._unwrapped_call):
+        call = self._unwrapped_call
+        while isinstance(call, partial):
+            call = call.func
+        if inspect.isgeneratorfunction(call):
             return True
-        dunder_call = getattr(self._unwrapped_call, "__call__", None)  # noqa: B004
+        dunder_call = getattr(call, "__call__", None)  # noqa: B004
         return inspect.isgeneratorfunction(dunder_call)
 
     @cached_property
     def is_async_gen_callable(self) -> bool:
-        if inspect.isasyncgenfunction(self._unwrapped_call):
+        call = self._unwrapped_call
+        while isinstance(call, partial):
+            call = call.func
+        if inspect.isasyncgenfunction(call):
             return True
-        dunder_call = getattr(self._unwrapped_call, "__call__", None)  # noqa: B004
+        dunder_call = getattr(call, "__call__", None)  # noqa: B004
         return inspect.isasyncgenfunction(dunder_call)
 
     @cached_property
     def is_coroutine_callable(self) -> bool:
-        if inspect.isroutine(self._unwrapped_call):
-            return iscoroutinefunction(self._unwrapped_call)
-        if inspect.isclass(self._unwrapped_call):
+        call = self._unwrapped_call
+        while isinstance(call, partial):
+            call = call.func
+        if inspect.isroutine(call):
+            return iscoroutinefunction(call)
+        if inspect.isclass(call):
             return False
-        dunder_call = getattr(self._unwrapped_call, "__call__", None)  # noqa: B004
+        dunder_call = getattr(call, "__call__", None)  # noqa: B004
         return iscoroutinefunction(dunder_call)
 
     @cached_property

```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [3.1/0.0] 5602tok
  - $ grep -rn "partial" --include=*.py . | head -30
  - → exit=0: ./fastapi/routing.py:92: func if is_async_callable(func) else functools.partial(run_in_threadpool, func) # type:ignore ./tests/test_callable_endpoint.py:1:from functools import partial ./tests/test_callable_endpoint.py:12:endpoint = partial(main, "foo") ./tests/test_callable_endpoint.py:22:def test_partial(): ./scripts/translate.py:750: "UNLESS you were instructed earlier to behave different, there MUST NOT be whole sentences or partial sentences in the updated translation, w …[+191 chars]
- **1** t+3.1 [1.073/0.0] 5915tok
  - $ grep -rn "dependency" --include=*.py fastapi/ | grep "solve" | head -20
  - → exit=0: fastapi/dependencies/utils.py:634: solved = dependency_cache[sub_dependant.cache_key] fastapi/dependencies/utils.py:653: dependency_cache[sub_dependant.cache_key] = solved
- **2** t+4.2 [0.951/0.0] 6054tok
  - $ grep -rn "get_dependant" --include=*.py fastapi/ | head -20
  - → exit=0: fastapi/dependencies/utils.py:131: return get_dependant( fastapi/dependencies/utils.py:231:def get_dependant( fastapi/dependencies/utils.py:283: sub_dependant = get_dependant( fastapi/dependencies/utils.py:610: use_sub_dependant = get_dependant( fastapi/routing.py:41: get_dependant, fastapi/routing.py:477: self.dependant = get_dependant( fastapi/routing.py:630: self.dependant = get_dependant(
- **3** t+5.2 [1.052/0.0] 6286tok
  - read fastapi/dependencies/utils.py L231-350
  - → ok: 120 lines
- **4** t+6.2 [1.623/0.0] 7678tok
  - $ grep -rn "get_typed_signature" --include=*.py fastapi/ | head -20
  - → exit=0: fastapi/dependencies/utils.py:193:def get_typed_signature(call: Callable[..., Any]) -> inspect.Signature: fastapi/dependencies/utils.py:252: endpoint_signature = get_typed_signature(call)
- **5** t+7.9 [0.968/0.0] 7815tok
  - read fastapi/dependencies/utils.py L193-205
  - → ok: 13 lines
- **6** t+8.9 [10.366/0.0] 8064tok
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from functools import partial from fastapi import FastAPI, Depends from fastapi.testclient import TestClient import pytest app = FastAPI() async def async_dep(foo: str): return foo def dep_func(foo: str): return foo class DepClass: def __call__(self, foo: str): return foo dep_class_inst = DepClass() # partial …[+1065 chars]
  - → exit=0: 
- **7** t+19.2 [0.657/1.7] 8566tok {tool-error}
  - $ timeout 20 python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_4167f5b2-0df_g_k9nke9/workspace/fastapi/encoders.py", line 337, in jsonable_encoder data = dict(obj) TypeError: 'coroutine' object is not iterable During handling of the above exception, another exception occurred: Traceback (most recent call last): File "/tmp/swegemma_sandbox_4167f5b2-0df_g_k9nke9/workspace/fastapi/encoders.py", line 342, in jsonable_encoder data = vars(obj) TypeError: vars() argume …[+29 chars]
- **8** t+21.6 [9.987/0.7] 12633tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from functools import partial from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() async def async_dep(foo: str): return foo def dep_func(foo: str): return foo class DepClass: def __call__(self, foo: str): return foo dep_class_inst = DepClass() @app.get("/async") async …[+578 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_4167f5b2-0df_g_k9nke9/workspace/fastapi/encoders.py", line 337, in jsonable_encoder data = dict(obj) TypeError: 'coroutine' object is not iterable During handling of the above exception, another exception occurred: Traceback (most recent call last): File "/tmp/swegemma_sandbox_4167f5b2-0df_g_k9nke9/workspace/fastapi/encoders.py", line 342, in jsonable_encoder data = vars(obj) TypeError: vars() argume …[+29 chars]
- **9** t+32.2 [12.756/0.7] 16998tok
  - $ cat > /tmp/repro_debug.py <<'EOF' import asyncio from functools import partial from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() async def async_dep(foo: str): return foo def dep_func(foo: str): return foo class DepClass: def __call__(self, foo: str): return foo dep_class_inst = DepClass() @app.get("/async") …[+814 chars]
  - → exit=0: Async Error: [TypeError("'coroutine' object is not iterable"), TypeError('vars() argument must have __dict__ attribute')] Sync: {'foo': 'sync_partial'} Class: {'foo': 'class_partial'} [stderr] <sys>:0: RuntimeWarning: coroutine 'async_dep' was never awaited RuntimeWarning: Enable tracemalloc to get the object allocation traceback
  ── compaction-summary-request @call 10
     summary the model will continue from: The user has provided a software engineering task for the `fastapi/fastapi` repository. **Problem Summary:** The goal is to ensure that `functools.partial()` works consistently when used with "dependables" (dependencies). Currently, it works for plain functions but is inconsistent when used with asynchronous functions or callable classes. **Key Objectives:** - Implement a fix to make `functools.partial()` work consistently across all combinations of dependables. - Update tests accordingly; specifically, `test_dependency_class.py` should be renamed to `test_dependency_types.py` to reflect a broader scope. - Address potential repetition in tests while balancing simplicity.  …[+385 chars]
  ── context-reset (post-compaction) @call 11
- **11** t+51.7 [6.753/0.0] 11931tok
  - $ grep -rn "Depends" --include=*.py . | grep "dependencies" | head -20
  - → exit=0: ./docs_src/bigger_applications/app_an/main.py:7:app = FastAPI(dependencies=[Depends(get_query_token)]) ./docs_src/bigger_applications/app_an/main.py:16: dependencies=[Depends(get_token_header)], ./docs_src/bigger_applications/app_an/routers/items.py:8: dependencies=[Depends(get_token_header)], ./docs_src/bigger_applications/app_an_py39/main.py:7:app = FastAPI(dependencies=[Depends(get_query_token)]) ./docs_src/bigger_applications/app_an_py39/main.py:16: dependencies=[Depends( …[+203 chars]
- **12** t+58.4 [1.294/0.0] 12723tok
  - $ grep -rn "solve_dependencies" --include=*.py .
  - → exit=0: ./fastapi/dependencies/utils.py:567:async def solve_dependencies( ./fastapi/dependencies/utils.py:618: solved_result = await solve_dependencies( ./fastapi/routing.py:45: solve_dependencies, ./fastapi/routing.py:375: solved_result = await solve_dependencies( ./fastapi/routing.py:445: solved_result = await solve_dependencies(
- **13** t+59.7 [1.044/0.0] 12901tok
  - read fastapi/dependencies/utils.py L567-650
  - → ok: 84 lines
- **14** t+60.8 [1.633/0.0] 14023tok
  - read fastapi/dependencies/utils.py L500-566
  - → ok: 67 lines
- **15** t+62.4 [1.23/0.0] 14866tok
  - $ grep -rn "class Dependant" --include=*.py .
  - → exit=0: ./fastapi/dependencies/models.py:25:class Dependant:
  ── compaction-summary-request @call 16
     summary the model will continue from: The AI agent has been tasked with fixing an inconsistency in the `fastapi/fastapi` repository regarding how `functools.partial()` interacts with "dependables" (dependencies). While it currently works for plain functions, it fails or behaves inconsistently with asynchronous functions and callable classes. **Key Objectives:** * Ensure `functools.partial()` works consistently across all dependency types. * Rename `test_dependency_class.py` to `test_dependency_types.py` and update tests to cover the broader scope while minimizing redundancy. **Constraints:** * **Time/Tool Budget:** 6 minutes / 40 tool calls. * **Environment:** Offline source code located in `/workspace`. * ** …[+154 chars]
  ── context-reset (post-compaction) @call 17
- **17** t+67.5 [2.56/0.0] 4974tok
  - read fastapi/dependencies/models.py
  - → ok: 113 lines
- **18** t+70.1 [10.947/0.7] 6335tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from functools import partial from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() async def async_dep(): return "async" def sync_dep(): return "sync" class CallClass: def __call__(self): return "class" class AsyncCallClass: async def __call__(self): return …[+1116 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_4167f5b2-0df_g_k9nke9/workspace/fastapi/encoders.py", line 337, in jsonable_encoder data = dict(obj) TypeError: 'coroutine' object is not iterable During handling of the above exception, another exception occurred: Traceback (most recent call last): File "/tmp/swegemma_sandbox_4167f5b2-0df_g_k9nke9/workspace/fastapi/encoders.py", line 342, in jsonable_encoder data = vars(obj) TypeError: vars() argume …[+29 chars]
- **19** t+81.7 [3.286/0.0] 10918tok
  - read fastapi/dependencies/models.py L75-
  - → ok: 39 lines
- **20** t+85.0 [10.317/0.1] 11477tok
  - $ cat > /tmp/repro_debug.py <<'EOF' import inspect from functools import partial from asyncio import iscoroutinefunction async def async_dep(): return "async" def sync_dep(): return "sync" class CallClass: def __call__(self): return "class" class AsyncCallClass: async def __call__(self): return "async_class" def debug_callable(name, func): …[+926 chars]
  - → exit=0: --- partial_async_dep --- unwrapped: functools.partial(<function async_dep at 0x7e1848da94e0>) is_routine: False is_class: False dunder_call: <method-wrapper '__call__' of functools.partial object at 0x7e1848003b50> is_coroutine_func(dunder_call): False is_coroutine_func(unwrapped): True --- partial_sync_dep --- unwrapped: functools.partial(<function sync_dep at 0x7e1848827100>) is_routine: False is_class: False dunder_call: <method-wrapper '__call__' of functools.partial obj …[+213 chars]
- **21** t+95.4 [10.8/0.1] 12407tok
  - $ cat > /tmp/repro_debug_v2.py <<'EOF' import inspect from functools import partial from asyncio import iscoroutinefunction async def async_dep(): return "async" def sync_dep(): return "sync" class CallClass: def __call__(self): return "class" class AsyncCallClass: async def __call__(self): return "async_class" def debug_callable(name, func): …[+1028 chars]
  - → exit=0: --- partial_async_dep --- Is partial: True Inner: <function async_dep at 0x7f36b91b54e0> Inner is routine: True Inner is coroutine: True Inner call is coroutine: False --- partial_sync_dep --- Is partial: True Inner: <function sync_dep at 0x7f36b8c3b100> Inner is routine: True Inner is coroutine: False Inner call is coroutine: False --- partial_call_class --- Is partial: True Inner: <__main__.CallClass object at 0x7f36b840d400> Inner is routine: False Inner is coroutine: Fals …[+220 chars]
- **22** t+106.3 [9.66/0.1] 13164tok
  - $ cat > /tmp/repro_debug_v3.py <<'EOF' import inspect from functools import partial from asyncio import iscoroutinefunction async def async_dep(): return "async" def sync_dep(): return "sync" class CallClass: def __call__(self): return "class" class AsyncCallClass: async def __call__(self): return "async_class" def check_is_coroutine_callable( …[+815 chars]
  - → exit=0: partial_async_dep: False partial_sync_dep: False partial_call_class: False partial_async_call_class: False
- **23** t+116.1 [10.451/0.1] 13633tok
  - $ cat > /tmp/repro_debug_v4.py <<'EOF' import inspect from functools import partial from asyncio import iscoroutinefunction async def async_dep(): return "async" def sync_dep(): return "sync" class CallClass: def __call__(self): return "class" class AsyncCallClass: async def __call__(self): return "async_class" def check_is_coroutine_callable( …[+962 chars]
  - → exit=0: partial_async_dep: True partial_sync_dep: False partial_call_class: False partial_async_call_class: True
- **24** t+126.7 [1.059/0.0] 14142tok
  - read fastapi/dependencies/models.py L95-
  - → ok: 19 lines
- **25** t+127.8 [9.81/0.1] 14493tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' @cached_property def is_coroutine_callable(self) -> bool: if inspect.isroutine(self._unwrapped_call): return iscoroutinefunction(self._unwrapped_call) if inspect.isclass(self._unwrapped_call): return False dunder_call = getattr(self._unwrapped_call, "__call__", None) # noqa: B004 ret …[+837 chars]
  - → exit=0: edited
  ── compaction-summary-request @call 26
     summary the model will continue from: The AI agent is tasked with resolving an inconsistency in the `fastapi/fastapi` repository where `functools.partial()` does not behave consistently across different dependency types (plain functions, async functions, and callable classes). **Key Objectives:** * Implement a fix to ensure `functools.partial()` works consistently for all "dependables." * Rename `test_dependency_class.py` to `test_dependency_types.py` and expand the test suite to cover these cases while reducing redundancy. **Status and Constraints:** * **Status:** The task is defined, but implementation and code analysis have not yet begun. * **Constraints:** The agent must operate within a 6-minute/40-tool- …[+55 chars]
  ── context-reset (post-compaction) @call 27
- **27** t+141.0 [10.405/0.1] 4209tok {tool-error}
  - $ cat > /tmp/old.txt <<'OLD_EOF' @cached_property def is_async_gen_callable(self) -> bool: if inspect.isroutine(self._unwrapped_call): return inspect.isasyncgenfunction(self._unwrapped_call) if inspect.isclass(self._unwrapped_call): return False dunder_call = getattr(self._unwrapped_call, "__call__", None) # noqa: B004 …[+865 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly
- **28** t+151.5 [1.153/0.0] 4781tok
  - read fastapi/dependencies/models.py L80-100
  - → ok: 21 lines
- **29** t+152.7 [7.863/0.1] 5152tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' @cached_property def is_async_gen_callable(self) -> bool: if inspect.isasyncgenfunction(self._unwrapped_call): return True dunder_call = getattr(self._unwrapped_call, "__call__", None) # noqa: B004 return inspect.isasyncgenfunction(dunder_call) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' @cached_property …[+677 chars]
  - → exit=0: edited
- **30** t+160.6 [7.615/0.1] 5559tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' @cached_property def is_gen_callable(self) -> bool: if inspect.isgeneratorfunction(self._unwrapped_call): return True dunder_call = getattr(self._unwrapped_call, "__call__", None) # noqa: B004 return inspect.isgeneratorfunction(dunder_call) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' @cached_property …[+669 chars]
  - → exit=0: edited
- **31** t+168.3 [0.658/0.1] 5958tok
  - $ python -m py_compile fastapi/dependencies/models.py
  - → exit=0: 
- **32** t+169.0 [0.735/0.0] 6026tok
  - $ grep -rln "is_coroutine_callable" tests | head -3
  - → exit=0: 
- **33** t+169.8 [0.729/0.0] 6134tok
  - $ grep -rln "Dependency" tests | head -3
  - → exit=0: tests/test_dependency_class.py tests/test_dependency_contextmanager.py tests/test_ws_router.py
- **34** t+170.5 [1.127/2.1] 6270tok {tool-error}
  - $ timeout 100 sh -c 'python -m pytest tests/test_dependency_class.py -x -q -p no:cacheprovider'
  - → error: CommandError: ==================================== ERRORS ==================================== _______________ ERROR collecting tests/test_dependency_class.py ________________ tests/test_dependency_class.py:51: in <module> @app.get("/callable-dependency") ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ fastapi/routing.py:1072: in decorator self.add_api_route( fastapi/routing.py:1011: in add_api_route route = route_class( fastapi/routing.py:630: in __init__ self.dependant = get_dependant( fas …[+29 chars]
- **35** t+173.8 [4.843/0.1] 7177tok {tool-error}
  - $ cat > /tmp/old.txt <<'OLD_EOF' import inspect from asyncio import iscoroutinefunction OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' import inspect from asyncio import iscoroutinefunction from functools import partial NEW_EOF python3 - <<'PY_EOF' import pathlib; p = pathlib.Path("fastapi/dependencies/models.py"); s = p.read_text() o = open("/tmp/old.txt").read(); n = open("/tmp/new.txt …[+163 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly
- **36** t+178.7 [0.918/0.0] 7570tok
  - read fastapi/dependencies/models.py L1-20
  - → ok: 20 lines
- **37** t+179.6 [4.364/0.1] 7875tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' from functools import cached_property OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' from functools import cached_property, partial NEW_EOF python3 - <<'PY_EOF' import pathlib; p = pathlib.Path("fastapi/dependencies/models.py"); s = p.read_text() o = open("/tmp/old.txt").read(); n = open("/tmp/new.txt").read() c = s.count(o); assert c == 1, "OLD matched % …[+108 chars]
  - → exit=0: edited
- **38** t+184.1 [1.152/1.8] 8143tok {repeat#2}
  - $ timeout 100 sh -c 'python -m pytest tests/test_dependency_class.py -x -q -p no:cacheprovider'
  - → exit=0: ........ [100%] 8 passed in 0.41s
- **39** t+187.0 [0.343/0.0] 8288tok
  - submit_patch()
  - → ok: {'patch_size': 2259, 'files_changed': 1}
- **40** t+187.4 [0.106/None] 8339tok fin=stop {no-tool-call}
  - (no tool call)
  - → empty: 
