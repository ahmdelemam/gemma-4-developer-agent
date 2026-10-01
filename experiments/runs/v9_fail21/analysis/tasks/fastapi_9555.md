# fastapi_9555 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, compacted x2, undeclared-tool-call
- budget: tool calls counted 24 / emitted 25 (malformed 0) · LLM calls 28 · wall 161.3s (LLM 126.4s, tools 12.5s)
- context: max prompt 16673 tok · max completion 773 · compactions 2 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 11 · edits 5/5 ok · tests run 2 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 3 · scratch scripts written before the first edit 2
- compaction summaries built from agent history: 0/2
- visible reasoning in 1/26 responses · agent tool results with env errors: 0
- command mix: search=5, edit=5, view=4, run-script=3, write-scratch=2, read_file=2, test=2, run_skill_script=1, submit_patch=1
- files: gold ['fastapi/dependencies/models.py'] (+14/-8) · agent ['fastapi/dependencies/models.py', 'fastapi/dependencies/utils.py'] (+16/-12)
  - `fastapi/dependencies/models.py`: first seen call 19, read 20, edited 21, in patch True
- hidden tests: {'passed': 4} · target tests (added by test_patch): 1 · failed target 0 · failed other 0

## Issue
```text
✨ Handle wrapped dependencies

Use the unwrapped call in `solve_dependencies` to determine if a dependency is a coroutine or (async) generator.

Since non-async dependencies are run in a threadpool, it's generally preferably to use async dependencies. For dependencies that will not change during the lifetime of the server (like settings), it's preferable to use `functools.cache` to avoid duplicate work. There are two issues with this.

First is that `@cache` will cache the coroutine itself not the result, so the first call will succeed; however, subsequent calls will fail with `RuntimeError: cannot reuse already awaited coroutine`. This is fixable with @serhiy-storchaka's `reawaitable` decorator outlined in  https://github.com/python/cpython/issues/90780 .

The second issue is that when solving dependencies, FastAPI does not consider the `__wrapped__` attribute, so because the `lru_cache_wrapper` object is not a coroutine, FastAPI will not attempt to await it. In the example below this results in an error `AttributeError: 'coroutine' object has no attribute 'foo'`. This is the issue this PR solves by calling `inspect.unwrap` on the dependency call and using the unwrapped call to determine what type it is.

```py3
from functools import cache
from functools import wraps
from typing import Awaitable
from typing import Callable
from typing import Generic
from typing import Iterator
from typing import ParamSpec
from typing import TypeVar

from fastapi import Depends
from fastapi import FastAPI
from pydantic import BaseSettings


P = ParamSpec('P')
T = TypeVar('T')


# Based off https://github.com/python/cpython/issues/90780#issuecomment-1093943964
class Reawaitable(Generic[T]):
    __sentinel = object()

    def __init__(self, awaitable: Awaitable[T]) -> None:
        self.awaitable = awaitable
        self.result = self.__sentinel

    def __await__(self) -> Iterator[T]:
        if self.result is self.__sentinel:
            self.result = yield from self.awaitable.__await__()
        return self.result


def reawaitable(func: Callable[P, Awaitable[T]]) -> Callable[P, Reawaitable[T]]:
    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> Reawaitable[T]:
        return Reawaitable(func(*args, **kwargs))
    return wrapper


class Settings(BaseSettings):
    foo: str = 'bar'


app = FastAPI()


@cache
@reawaitable
async def get_settings() -> Settings:
    return Settings()


@app.get('/foo')
async def foo(settings: Settings =  …[+375 chars]
```
## Gold patch
```diff
--- a/fastapi/dependencies/models.py
+++ b/fastapi/dependencies/models.py
@@ -75,27 +75,33 @@ def _uses_scopes(self) -> bool:
                 return True
         return False
 
+    @cached_property
+    def _unwrapped_call(self) -> Any:
+        if self.call is None:
+            return self.call  # pragma: no cover
+        return inspect.unwrap(self.call)
+
     @cached_property
     def is_gen_callable(self) -> bool:
-        if inspect.isgeneratorfunction(self.call):
+        if inspect.isgeneratorfunction(self._unwrapped_call):
             return True
-        dunder_call = getattr(self.call, "__call__", None)  # noqa: B004
+        dunder_call = getattr(self._unwrapped_call, "__call__", None)  # noqa: B004
         return inspect.isgeneratorfunction(dunder_call)
 
     @cached_property
     def is_async_gen_callable(self) -> bool:
-        if inspect.isasyncgenfunction(self.call):
+        if inspect.isasyncgenfunction(self._unwrapped_call):
             return True
-        dunder_call = getattr(self.call, "__call__", None)  # noqa: B004
+        dunder_call = getattr(self._unwrapped_call, "__call__", None)  # noqa: B004
         return inspect.isasyncgenfunction(dunder_call)
 
     @cached_property
     def is_coroutine_callable(self) -> bool:
-        if inspect.isroutine(self.call):
-            return iscoroutinefunction(self.call)
-        if inspect.isclass(self.call):
+        if inspect.isroutine(self._unwrapped_call):
+            return iscoroutinefunction(self._unwrapped_call)
+        if inspect.isclass(self._unwrapped_call):
             return False
-        dunder_call = getattr(self.call, "__call__", None)  # noqa: B004
+        dunder_call = getattr(self._unwrapped_call, "__call__", None)  # noqa: B004
         return iscoroutinefunction(dunder_call)
 
     @cached_property
```
## Hidden-test expectations (added test_patch lines that pin exact behavior)
```text
assert response.status_code == 200, response.text
```
## Agent patch
```diff
diff --git a/fastapi/dependencies/models.py b/fastapi/dependencies/models.py
index fbb666a7..fbe5ebf0 100644
--- a/fastapi/dependencies/models.py
+++ b/fastapi/dependencies/models.py
@@ -77,26 +77,29 @@ class Dependant:
 
     @cached_property
     def is_gen_callable(self) -> bool:
-        if inspect.isgeneratorfunction(self.call):
+        call = inspect.unwrap(self.call) if self.call else None
+        if inspect.isgeneratorfunction(call):
             return True
-        dunder_call = getattr(self.call, "__call__", None)  # noqa: B004
-        return inspect.isgeneratorfunction(dunder_call)
+        dunder_call = getattr(call, "__call__", None)  # noqa: B004
+        return inspect.isgeneratorfunction(dunder_call) if dunder_call else False
 
     @cached_property
     def is_async_gen_callable(self) -> bool:
-        if inspect.isasyncgenfunction(self.call):
+        call = inspect.unwrap(self.call) if self.call else None
+        if inspect.isasyncgenfunction(call):
             return True
-        dunder_call = getattr(self.call, "__call__", None)  # noqa: B004
-        return inspect.isasyncgenfunction(dunder_call)
+        dunder_call = getattr(call, "__call__", None)  # noqa: B004
+        return inspect.isasyncgenfunction(dunder_call) if dunder_call else False
 
     @cached_property
     def is_coroutine_callable(self) -> bool:
-        if inspect.isroutine(self.call):
-            return iscoroutinefunction(self.call)
-        if inspect.isclass(self.call):
+        call = inspect.unwrap(self.call) if self.call else None
+        if inspect.isroutine(call):
+            return iscoroutinefunction(call)
+        if inspect.isclass(call):
             return False
-        dunder_call = getattr(self.call, "__call__", None)  # noqa: B004
-        return iscoroutinefunction(dunder_call)
+        dunder_call = getattr(call, "__call__", None)  # noqa: B004
+        return iscoroutinefunction(dunder_call) if dunder_call else False
 
     @cached_property
     def computed_scope(self) -> Union[str, None]:
diff --git a/fastapi/dependencies/utils.py b/fastapi/dependencies/utils.py
index ef3f5641..325a6f4f 100644
--- a/fastapi/dependencies/utils.py
+++ b/fastapi/dependencies/utils.py
@@ -631,7 +631,8 @@ async def solve_dependencies(
         if sub_dependant.use_cache and sub_dependant.cache_key in dependency_cache:
             solved = dependency_cache[sub_dependant.cache_key]
         elif (
-            use_sub_dependant.is_gen_callable or use_sub_dependant.is_async_gen_callable
+            use_sub_dependant.is_gen_callable 
+            or use_sub_dependant.is_async_gen_callable
         ):
             use_astack = request_astack
             if sub_dependant.scope == "function":

```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [4.557/0.7] 7769tok {undeclared-tool}
  - run_skill_script({"args": ["\"solve_dependencies\""], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 53 source files, 426 test files (paths relative to the repo root); terms: dependencies, solve, solve_dependencies\nSource files (best first; similar scores = equally like …[+1536 chars]
- **1** t+5.3 [11.024/1.4] 8472tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from pydantic import BaseModel P = ParamSpec('P') T = TypeVar('T') cl …[+1212 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_f9c2c4ac-84f_sg1627d6/tmp/repro.py", line 58, in <module> raise e File "/tmp/swegemma_sandbox_f9c2c4ac-84f_sg1627d6/tmp/repro.py", line 53, in <module> response = client.get("/foo") File "/tmp/swegemma_sandbox_f9c2c4ac-84f_sg1627d6/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensions, ^^^^^^^^^^^^ …[+29 chars]
- **2** t+17.7 [3.621/0.0] 13011tok
  - $ sed -n '560,640p' fastapi/dependencies/utils.py
  - → exit=0: background_tasks: Optional[StarletteBackgroundTasks] response: Response dependency_cache: Dict[DependencyCacheKey, Any] async def solve_dependencies( *, request: Union[Request, WebSocket], dependant: Dependant, body: Optional[Union[Dict[str, Any], FormData]] = None, background_tasks: Optional[StarletteBackgroundTasks] = None, response: Optional[Response] = None, dependency_overrides_provider: Optional[Any] = None, dependency_cache: Optional[Dict[DependencyCacheKey, Any]] = No …[+164 chars]
- **3** t+21.3 [1.57/0.0] 14005tok
  - $ sed -n '641,750p' fastapi/dependencies/utils.py
  - → exit=0: stack=use_astack, sub_values=solved_result.values, ) elif use_sub_dependant.is_coroutine_callable: solved = await call(**solved_result.values) else: solved = await run_in_threadpool(call, **solved_result.values) if sub_dependant.name is not None: values[sub_dependant.name] = solved if sub_dependant.cache_key not in dependency_cache: dependency_cache[sub_dependant.cache_key] = solved path_values, path_errors = request_params_to_args( dependant.path_params, request.path_params  …[+79 chars]
- **4** t+22.9 [1.709/0.0] 15287tok
  - $ grep -n "is_coroutine_callable" fastapi/dependencies/utils.py
  - → exit=0: 644: elif use_sub_dependant.is_coroutine_callable:
  ── compaction-summary-request @call 5
     summary the model will continue from: The user is requesting an evaluation and fix for a software engineering task in the `fastapi/fastapi` repository. **Problem Statement:** FastAPI currently fails to correctly identify whether a dependency is a coroutine or async generator if it has been wrapped (e.g., by `@functools.cache`). This happens because FastAPI checks the wrapper object rather than the original function. When a cached async dependency is used, FastAPI treats it as a non-async dependency and runs it in a threadpool, which leads to an `AttributeError: 'coroutine' object has no attribute '...'` because the returned coroutine is never awaited. **Key Technical Details:** - **Root Cause:** `solve_depend …[+746 chars]
  ── context-reset (post-compaction) @call 6
- **6** t+32.4 [13.46/0.0] 6887tok
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar import asyncio from fastapi import Depends from fastapi import FastAPI from pydantic import BaseModel P = ParamSpec('P') T = T …[+1223 chars]
  - → exit=0: 
- **7** t+45.9 [0.862/0.7] 7392tok {tool-error}
  - $ timeout 20 python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_f9c2c4ac-84f_sg1627d6/tmp/repro.py", line 59, in <module> raise e File "/tmp/swegemma_sandbox_f9c2c4ac-84f_sg1627d6/tmp/repro.py", line 54, in <module> response = client.get("/foo") File "/tmp/swegemma_sandbox_f9c2c4ac-84f_sg1627d6/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensions, ^^^^^^^^^^^^ …[+29 chars]
- **8** t+47.5 [3.257/0.0] 11485tok
  - $ grep -n "import inspect" fastapi/dependencies/utils.py || echo "inspect not imported"
  - → exit=0: 2:import inspect
- **9** t+50.7 [0.884/0.0] 11561tok
  - $ sed -n '640,650p' fastapi/dependencies/utils.py
  - → exit=0: dependant=use_sub_dependant, stack=use_astack, sub_values=solved_result.values, ) elif use_sub_dependant.is_coroutine_callable: solved = await call(**solved_result.values) else: solved = await run_in_threadpool(call, **solved_result.values) if sub_dependant.name is not None: values[sub_dependant.name] = solved if sub_dependant.cache_key not in dependency_cache:
- **10** t+51.6 [0.959/0.0] 11765tok
  - $ sed -n '630,645p' fastapi/dependencies/utils.py
  - → exit=0: continue if sub_dependant.use_cache and sub_dependant.cache_key in dependency_cache: solved = dependency_cache[sub_dependant.cache_key] elif ( use_sub_dependant.is_gen_callable or use_sub_dependant.is_async_gen_callable ): use_astack = request_astack if sub_dependant.scope == "function": use_astack = function_astack solved = await _solve_generator( dependant=use_sub_dependant, stack=use_astack, sub_values=solved_result.values, ) elif use_sub_dependant.is_coroutine_callable: s …[+33 chars]
- **11** t+52.6 [11.934/0.1] 12031tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' elif ( use_sub_dependant.is_gen_callable or use_sub_dependant.is_async_gen_callable ): use_astack = request_astack if sub_dependant.scope == "function": use_astack = function_astack solved = await _solve_generator( dependant=use_sub_dependant, …[+1256 chars]
  - → exit=0: edited, compiles
- **12** t+64.6 [1.098/0.7] 12578tok {tool-error, repeat#2}
  - $ timeout 20 python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_f9c2c4ac-84f_sg1627d6/tmp/repro.py", line 59, in <module> raise e File "/tmp/swegemma_sandbox_f9c2c4ac-84f_sg1627d6/tmp/repro.py", line 54, in <module> response = client.get("/foo") File "/tmp/swegemma_sandbox_f9c2c4ac-84f_sg1627d6/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensions, ^^^^^^^^^^^^ …[+29 chars]
- **13** t+66.4 [3.686/0.0] 16673tok {repeat#2}
  - $ grep -n "is_coroutine_callable" fastapi/dependencies/utils.py
  - → exit=0: 645: elif inspect.unwrap(use_sub_dependant.call).is_coroutine_callable:
  ── compaction-summary-request @call 14
     summary the model will continue from: The AI agent is tasked with fixing a bug in the `fastapi/fastapi` repository where wrapped async dependencies (e.g., those using `@functools.cache`) are incorrectly identified as synchronous. This causes FastAPI to run them in a threadpool without awaiting the resulting coroutine, leading to an `AttributeError`. **Key Information:** * **Root Cause:** The `solve_dependencies` function checks the wrapper object instead of the original underlying function. * **Proposed Solution:** Integrate `inspect.unwrap()` within `solve_dependencies` to correctly identify the original function's async status. **Status:** * **Decisions:** No implementation decisions have been finalized yet …[+182 chars]
  ── context-reset (post-compaction) @call 15
- **15** t+73.8 [5.298/0.0] 9134tok
  - read fastapi/dependencies/utils.py L600-660
  - → ok: 61 lines
- **16** t+79.1 [12.179/0.1] 9962tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' elif ( inspect.unwrap(use_sub_dependant.call).is_gen_callable or inspect.unwrap(use_sub_dependant.call).is_async_gen_callable ): use_astack = request_astack if sub_dependant.scope == "function": use_astack = function_astack solved = await _solve_generator( …[+1269 chars]
  - → exit=0: edited, compiles
- **17** t+91.4 [11.665/0.1] 10512tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' elif ( use_sub_dependant.is_gen_callable or use_sub_dependant.is_async_gen_callable ): use_astack = request_astack if sub_dependant.scope == "function": use_astack = function_astack solved = await _solve_generator( dependant=use_sub_dependa …[+1206 chars]
  - → exit=0: edited, compiles
- **18** t+103.2 [1.116/0.0] 11044tok {tool-error}
  - $ grep -n "class Dependant" fastapi/dependencies/utils.py
  - → error: CommandError: [exit=1]
- **19** t+104.3 [0.652/0.0] 11125tok
  - $ grep -rn "class Dependant" fastapi/
  - → exit=0: fastapi/dependencies/models.py:25:class Dependant:
- **20** t+105.0 [0.61/0.0] 11201tok
  - read fastapi/dependencies/models.py
  - → ok: 107 lines
- **21** t+105.6 [18.605/0.1] 12453tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' @cached_property def is_gen_callable(self) -> bool: if inspect.isgeneratorfunction(self.call): return True dunder_call = getattr(self.call, "__call__", None) # noqa: B004 return inspect.isgeneratorfunction(dunder_call) @cached_property def is_async_gen_callable(self) -> bool: if inspect …[+2069 chars]
  - → exit=0: edited, compiles
- **22** t+124.3 [0.709/0.7] 13266tok {repeat#3}
  - $ timeout 20 python /tmp/repro.py
  - → exit=0: Status: 200, Body: bar
- **23** t+125.6 [0.934/4.1] 13339tok {undeclared-tool}
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: fastapi/dependencies/models.py, fastapi/dependencies/utils.py\nImport check: 2 changed module(s)\nRepro (/tmp/repro.py): exit 0\nStatus: 200, Body: bar\nTests: tests/test_multipart_installation. …[+147 chars]
- **24** t+130.7 [11.726/0.1] 13534tok {repeat#2}
  - $ cat > /tmp/old.txt <<'OLD_EOF' elif ( use_sub_dependant.is_gen_callable or use_sub_dependant.is_async_gen_callable ): use_astack = request_astack if sub_dependant.scope == "function": use_astack = function_astack solved = await _solve_generator( dependant=use_sub_dependa …[+1206 chars]
  - → exit=0: edited, compiles
- **25** t+142.5 [1.261/3.7] 14066tok {undeclared-tool, repeat#2}
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: fastapi/dependencies/models.py, fastapi/dependencies/utils.py\nImport check: 2 changed module(s)\nRepro (/tmp/repro.py): exit 0\nStatus: 200, Body: bar\nTests: tests/test_multipart_installation. …[+147 chars]
- **26** t+147.5 [0.543/0.0] 14261tok
  - submit_patch()
  - → ok: {'patch_size': 2740, 'files_changed': 2}
- **27** t+148.1 [2.432/None] 14307tok fin=stop {no-tool-call}
  - thought: Successfully fixed the issue where wrapped async dependencies were incorrectly identified as synchronous. The root cause was that `Dependant` properties (`is_gen_callable`, `is_async_gen_callable`, `is_coroutine_callable`) were checking the wrapper instead of the original function. I updated these properties in `fastapi/dependencies/models.py` to use `inspect.unwrap(self.call)` …[+55 chars]
  - (no tool call)
  - → text: 
