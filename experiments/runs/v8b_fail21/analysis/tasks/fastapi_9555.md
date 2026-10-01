# fastapi_9555 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, malformed-calls x7, late-first-edit (call 35), no-tests-after-last-edit, compacted x4, undeclared-tool-call
- budget: tool calls counted 34 / emitted 36 (malformed 7) · LLM calls 41 · wall 165.4s (LLM 132.8s, tools 5.5s)
- context: max prompt 15271 tok · max completion 758 · compactions 4 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 35 · edits 1/1 ok · tests run 0 (0 after last edit) · max identical streak 2
- near-duplicate consecutive calls 14 · scratch scripts written before the first edit 4
- compaction summaries built from agent history: 0/4
- malformed calls: 7 from call 15 · recovered afterwards: True (edit_file: 0 malformed, valid edit landed later: None) · shapes {'value-split-into-bogus-keys': 7}
- thinking: 1/41 model calls carried thoughts · 758 completion tokens on those calls
- visible reasoning in 2/37 responses · agent tool results with env errors: 0
- command mix: read_file=20, write-scratch=4, search=4, run-script=3, run_skill_script=1, edit=1, compile=1, get_status=1, submit_patch=1
- files: gold ['fastapi/dependencies/models.py'] (+14/-8) · agent ['fastapi/dependencies/models.py'] (+14/-11)
  - `fastapi/dependencies/models.py`: first seen call 29, read 29, edited 35, in patch True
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

```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [17.046/0.9] 7698tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from pydantic import BaseSettings import asyncio from httpx import Asyn …[+1662 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_136c0c57-f0c_zrr3u6yo/tmp/repro.py", line 12, in <module> from pydantic import BaseSettings File "/tmp/swegemma_sandbox_136c0c57-f0c_zrr3u6yo/venv/lib/python3.13/site-packages/pydantic/__init__.py", line 437, in __getattr__ return _getattr_migration(attr_name) File "/tmp/swegemma_sandbox_136c0c57-f0c_zrr3u6yo/venv/lib/python3.13/site-packages/pydantic/_migration.py", line 304, in wrapper raise Pydant …[+29 chars]
- **1** t+18.0 [12.234/0.8] 9036tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from pydantic import BaseModel import asyncio from httpx import AsyncCl …[+1287 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_136c0c57-f0c_zrr3u6yo/tmp/repro.py", line 56, in <module> response = client.get("/foo") File "/tmp/swegemma_sandbox_136c0c57-f0c_zrr3u6yo/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensions, ^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/usr/local/lib/python3.13/dist-packages/httpx/_client.py", line 1053, in  …[+29 chars]
- **2** t+31.1 [3.752/0.6] 13728tok
  - $ python3 /tmp/repro.py 2>&1 | tail -n 20
  - → exit=0: File "/tmp/swegemma_sandbox_136c0c57-f0c_zrr3u6yo/venv/lib/python3.13/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app raise exc File "/tmp/swegemma_sandbox_136c0c57-f0c_zrr3u6yo/venv/lib/python3.13/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app await app(scope, receive, sender) File "/tmp/swegemma_sandbox_136c0c57-f0c_zrr3u6yo/workspace/fastapi/routing.py", line 111, in app response = await f(request) ^^^^^^^^^^^^^^^^ File "/tm …[+158 chars]
- **3** t+35.4 [1.535/0.6] 14275tok {undeclared-tool}
  - run_skill_script({"args": ["solve_dependencies"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': 'find_code: 54 source files, 426 test files (paths relative to the repo root); terms: dependencies, solve, solve_dependencies\nSource files (best first):\n1. .adk_exec_13426502.py (score 4.4)\n L8 def _mater …[+1470 chars]
- **4** t+37.6 [1.214/0.0] 14991tok
  - read fastapi/dependencies/utils.py L565-
  - → ok: 150 lines TRUNCATED
  ── compaction-summary-request @call 5
     summary the model will continue from: The user has provided a problem statement for a software engineering task in the `fastapi/fastapi` repository. **Summary of the Problem:** FastAPI currently fails to correctly identify wrapped dependencies (e.g., those using `@functools.cache`) as coroutines or async generators. Because the `solve_dependencies` logic does not account for the `__wrapped__` attribute, it treats wrapped async functions as synchronous, leading to `AttributeError` or `RuntimeError` (when coroutines are reused) because the async results are not properly awaited. **Key Technical Details:** - **Root Cause:** `solve_dependencies` needs to use `inspect.unwrap` on the dependency call to determine if …[+504 chars]
  ── context-reset (post-compaction) @call 6
- **6** t+45.5 [4.296/0.0] 7542tok
  - read fastapi/dependencies/utils.py L229-260
  - → ok: 32 lines
- **7** t+49.8 [1.223/0.0] 8017tok
  - read fastapi/dependencies/utils.py L229-245
  - → ok: 17 lines
- **8** t+51.0 [1.063/0.0] 8301tok
  - read fastapi/dependencies/utils.py L1-60
  - → ok: 60 lines
- **9** t+52.1 [1.279/0.0] 8846tok
  - read fastapi/dependencies/utils.py L250-280
  - → ok: 31 lines
- **10** t+53.4 [1.176/0.0] 9338tok
  - read fastapi/dependencies/utils.py L281-310
  - → ok: 30 lines
- **11** t+54.6 [1.137/0.0] 9763tok
  - read fastapi/dependencies/utils.py L311-350
  - → ok: 40 lines
- **12** t+55.7 [1.179/0.0] 10256tok
  - read fastapi/dependencies/utils.py L351-400
  - → ok: 50 lines
- **13** t+56.9 [1.278/0.0] 10905tok
  - read fastapi/dependencies/utils.py L401-450
  - → ok: 50 lines
- **14** t+58.2 [1.264/0.0] 11529tok
  - read fastapi/dependencies/utils.py L451-500
  - → ok: 50 lines
- **15** t+59.5 [1.387/0.0] 12305tok {malformed-args}
  - read fastapi/dependencies/utils.py L-564
  - raw args (missing [], unexpected ['start_line\\"']): `{"end_line": 564, "filepath": "fastapi/dependencies/utils.py", "start_line\\\"": 501}`
  - → ok: 150 lines TRUNCATED
  - ⟳ identical call and result repeated 1 more time(s): calls 16–16
- **17** t+62.7 [2.006/0.0] 15223tok {malformed-args}
  - read fastapi/dependencies/utils.py L-610
  - raw args (missing [], unexpected ['start_line\\"']): `{"end_line": 610, "filepath": "fastapi/dependencies/utils.py", "start_line\\\"": 565}`
  - → ok: 150 lines TRUNCATED
  ── compaction-summary-request @call 18
     summary the model will continue from: The AI agent has analyzed a bug report for the `fastapi/fastapi` repository regarding the failure to correctly identify wrapped dependencies (such as those using `@functools.cache`) as asynchronous. **Key Information & Decisions:** * **Root Cause:** The `solve_dependencies` logic fails to account for the `__wrapped__` attribute, causing wrapped async functions to be treated as synchronous. This results in `AttributeError` or `RuntimeError` because the coroutines are not properly awaited. * **Proposed Solution:** Integrate `inspect.unwrap` on dependency calls within `solve_dependencies` to accurately determine if the underlying function is a coroutine or async generator. * …[+163 chars]
  ── context-reset (post-compaction) @call 19
- **19** t+68.3 [4.762/0.0] 8700tok
  - $ grep -n "def solve_dependencies" fastapi/dependencies/utils.py
  - → exit=0: 565:async def solve_dependencies(
- **20** t+73.1 [1.052/0.0] 8782tok {malformed-args}
  - read fastapi/dependencies/utils.py L-700
  - raw args (missing [], unexpected ['start_line\\"']): `{"end_line": 700, "filepath": "fastapi/dependencies/utils.py", "start_line\\\"": 565}`
  - → ok: 150 lines TRUNCATED
  - ⟳ identical call and result repeated 1 more time(s): calls 21–21
- **22** t+76.0 [1.711/0.0] 11700tok
  - $ grep -n "async def solve_dependencies" fastapi/dependencies/utils.py
  - → exit=0: 565:async def solve_dependencies(
- **23** t+77.8 [1.095/0.0] 11783tok {malformed-args, repeat#3}
  - read fastapi/dependencies/utils.py L-700
  - raw args (missing [], unexpected ['start_line\\"']): `{"end_line": 700, "filepath": "fastapi/dependencies/utils.py", "start_line\\\"": 565}`
  - → ok: 150 lines TRUNCATED
- **24** t+78.9 [1.826/0.0] 13242tok
  - $ grep -C 20 "def solve_dependencies" fastapi/dependencies/utils.py
  - → exit=0: async def _solve_generator( *, dependant: Dependant, stack: AsyncExitStack, sub_values: Dict[str, Any] ) -> Any: assert dependant.call if dependant.is_gen_callable: cm = contextmanager_in_threadpool(contextmanager(dependant.call)(**sub_values)) elif dependant.is_async_gen_callable: cm = asynccontextmanager(dependant.call)(**sub_values) return await stack.enter_async_context(cm) @dataclass class SolvedDependency: values: Dict[str, Any] errors: List[Any] background_tasks: Optio …[+146 chars]
- **25** t+80.7 [1.418/0.0] 13812tok {malformed-args}
  - read fastapi/dependencies/utils.py L-800
  - raw args (missing [], unexpected ['start_line\\"']): `{"end_line": 800, "filepath": "fastapi/dependencies/utils.py", "start_line\\\"": 600}`
  - → ok: 150 lines TRUNCATED
- **26** t+82.1 [1.777/0.0] 15271tok
  - $ grep -n "def get_dependant" fastapi/dependencies/utils.py
  - → exit=0: 229:def get_dependant(
  ── compaction-summary-request @call 27
     summary the model will continue from: The AI agent has identified a bug in the `fastapi/fastapi` repository where dependencies wrapped by decorators (e.g., `@functools.cache`) are incorrectly identified as synchronous, leading to `AttributeError` or `RuntimeError` during execution. **Key Information & Decisions:** * **Root Cause:** The `solve_dependencies` function ignores the `__wrapped__` attribute of functions, failing to detect the asynchronous nature of wrapped coroutines. * **Proposed Solution:** Use `inspect.unwrap` within the `solve_dependencies` logic to correctly identify the underlying function type. **Unresolved Tasks:** * Implement the `inspect.unwrap` fix in the codebase. * Validate the fix usin …[+35 chars]
  ── context-reset (post-compaction) @call 28
- **28** t+87.1 [3.628/0.0] 6414tok
  - read fastapi/dependencies/utils.py L220-300
  - → ok: 81 lines
- **29** t+90.7 [1.398/0.0] 7403tok
  - read fastapi/dependencies/models.py L1-250
  - → ok: 107 lines
- **30** t+92.1 [11.006/0.5] 8697tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from pydantic import BaseSettings P = ParamSpec('P') T = TypeVar('T') …[+1151 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_136c0c57-f0c_zrr3u6yo/tmp/repro.py", line 12, in <module> from pydantic import BaseSettings File "/tmp/swegemma_sandbox_136c0c57-f0c_zrr3u6yo/venv/lib/python3.13/site-packages/pydantic/__init__.py", line 437, in __getattr__ return _getattr_migration(attr_name) File "/tmp/swegemma_sandbox_136c0c57-f0c_zrr3u6yo/venv/lib/python3.13/site-packages/pydantic/_migration.py", line 304, in wrapper raise Pydant …[+29 chars]
- **31** t+103.6 [11.103/0.6] 9880tok
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from pydantic import BaseModel P = ParamSpec('P') T = TypeVar('T') cl …[+1145 chars]
  - → exit=0: Caught exception: 'Reawaitable' object has no attribute 'foo' [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_136c0c57-f0c_zrr3u6yo/tmp/repro.py", line 52, in <module> response = client.get('/foo') File "/tmp/swegemma_sandbox_136c0c57-f0c_zrr3u6yo/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensions, ^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/usr/local/lib/p …[+117 chars]
- **32** t+115.4 [2.17/0.6] 12452tok
  - $ timeout 20 python /tmp/repro.py
  - → exit=0: Caught exception: 'Reawaitable' object has no attribute 'foo' [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_136c0c57-f0c_zrr3u6yo/tmp/repro.py", line 52, in <module> response = client.get('/foo') File "/tmp/swegemma_sandbox_136c0c57-f0c_zrr3u6yo/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensions, ^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/usr/local/lib/p …[+117 chars]
- **33** t+118.2 [2.301/0.0] 14631tok
  - read fastapi/dependencies/models.py L1-110
  - → ok: 107 lines
  ── compaction-summary-request @call 34
     summary the model will continue from: The AI agent has identified a bug in the `fastapi/fastapi` repository where dependencies wrapped by decorators (such as `@functools.cache`) are misidentified as synchronous, causing `AttributeError` or `RuntimeError`. **Key Information & Decisions:** * **Root Cause:** The `solve_dependencies` function fails to check the `__wrapped__` attribute of functions, thereby missing the asynchronous nature of wrapped coroutines. * **Proposed Solution:** Integrate `inspect.unwrap` into the `solve_dependencies` logic to correctly detect the underlying function type. **Unresolved Tasks:** * Implement the `inspect.unwrap` fix. * Verify the resolution using the reproduction script.
  ── context-reset (post-compaction) @call 35
- **35** t+123.4 [22.182/0.1] 10373tok
  - thought: �<|channel>thought
  - $ cat > /tmp/old.txt <<'OLD_EOF' @cached_property def is_gen_callable(self) -> bool: if inspect.isgeneratorfunction(self.call): return True dunder_call = getattr(self.call, "__call__", None) # noqa: B004 return inspect.isgeneratorfunction(dunder_call) @cached_property def is_async_gen_callable(self) -> bool: if inspect …[+2005 chars]
  - → exit=0: edited
- **36** t+145.7 [1.122/0.7] 11204tok {repeat#2}
  - $ timeout 20 python /tmp/repro.py
  - → exit=0: Response: bar
- **37** t+147.5 [0.753/0.1] 11311tok
  - $ python -m py_compile fastapi/dependencies/models.py
  - → exit=0: 
- **38** t+148.3 [0.312/0.0] 11414tok
  - get_status()
  - → ok: {'tool_calls_used': 34, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 6, 'max_tool_calls': 40, 'time_seconds_remaining': 211.3752294220012, 'max_time_minutes': 6, 'agent_elapsed_seconds': 148.6247714229994, 'max_turns': 60, 'command_timeout_seconds': 120}
- **39** t+148.6 [0.362/0.0] 11576tok
  - submit_patch()
  - → ok: {'patch_size': 2048, 'files_changed': 1}
- **40** t+149.0 [6.045/None] 11627tok fin=stop {no-tool-call}
  - thought: The issue was that FastAPI did not consider the `__wrapped__` attribute of dependency callables when determining if they were coroutines or generators. This caused problems when dependencies were wrapped by decorators like `functools.cache`, as they were misidentified as synchronous, leading to `AttributeError` or `RuntimeError` during execution. I fixed this by using `inspect. …[+665 chars]
  - (no tool call)
  - → text: 
