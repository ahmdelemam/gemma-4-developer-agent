# fastapi_9555 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `stopped-without-submit`
- labels: resolved, compacted x4
- budget: tool calls counted 33 / emitted 34 (malformed 0) · LLM calls 38 · wall 370.5s (LLM 180.4s, tools 11.8s)
- context: max prompt 17190 tok · max completion 717 · compactions 4 · nudges 0 · no-tool turns 0 · length stops 0
- work: first edit at call 15 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 10 · scratch scripts written before the first edit 3
- compaction summaries built from agent history: 0/4
- ⚠ stall: 161.7s of wall time after the last trace event (beyond grading): hung or runaway model call
- visible reasoning in 0/34 responses · agent tool results with env errors: 0
- command mix: write-scratch=11, search=9, read_file=9, run-script=1, edit=1, compile=1, test=1, get_status=1
- files: gold ['fastapi/dependencies/models.py'] (+14/-8) · agent ['fastapi/dependencies/models.py'] (+11/-8)
  - `fastapi/dependencies/models.py`: first seen call 8, read 8, edited 15, in patch True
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
index fbb666a7..cdaf6321 100644
--- a/fastapi/dependencies/models.py
+++ b/fastapi/dependencies/models.py
@@ -77,25 +77,28 @@ class Dependant:
 
     @cached_property
     def is_gen_callable(self) -> bool:
-        if inspect.isgeneratorfunction(self.call):
+        call = inspect.unwrap(self.call)
+        if inspect.isgeneratorfunction(call):
             return True
-        dunder_call = getattr(self.call, "__call__", None)  # noqa: B004
+        dunder_call = getattr(call, "__call__", None)  # noqa: B004
         return inspect.isgeneratorfunction(dunder_call)
 
     @cached_property
     def is_async_gen_callable(self) -> bool:
-        if inspect.isasyncgenfunction(self.call):
+        call = inspect.unwrap(self.call)
+        if inspect.isasyncgenfunction(call):
             return True
-        dunder_call = getattr(self.call, "__call__", None)  # noqa: B004
+        dunder_call = getattr(call, "__call__", None)  # noqa: B004
         return inspect.isasyncgenfunction(dunder_call)
 
     @cached_property
     def is_coroutine_callable(self) -> bool:
-        if inspect.isroutine(self.call):
-            return iscoroutinefunction(self.call)
-        if inspect.isclass(self.call):
+        call = inspect.unwrap(self.call)
+        if inspect.isroutine(call):
+            return iscoroutinefunction(call)
+        if inspect.isclass(call):
             return False
-        dunder_call = getattr(self.call, "__call__", None)  # noqa: B004
+        dunder_call = getattr(call, "__call__", None)  # noqa: B004
         return iscoroutinefunction(dunder_call)
 
     @cached_property

```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [3.591/0.0] 6759tok
  - $ grep -rn "solve_dependencies" --include=*.py .
  - → exit=0: ./fastapi/dependencies/utils.py:565:async def solve_dependencies( ./fastapi/dependencies/utils.py:616: solved_result = await solve_dependencies( ./fastapi/routing.py:46: solve_dependencies, ./fastapi/routing.py:381: solved_result = await solve_dependencies( ./fastapi/routing.py:451: solved_result = await solve_dependencies(
- **1** t+3.6 [0.863/0.0] 6933tok
  - read fastapi/dependencies/utils.py L565-
  - → ok: 150 lines TRUNCATED
- **2** t+4.5 [11.65/1.3] 8818tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar import asyncio from fastapi import Depends from fastapi import FastAPI from pydantic import BaseModel P = ParamSpec('P') T = T …[+1216 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/tmp/repro.py", line 59, in <module> raise e File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/tmp/repro.py", line 54, in <module> response = client.get("/foo") File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensions, ^^^^^^^^^^^^ …[+29 chars]
- **3** t+17.4 [3.528/0.0] 13507tok
  - read fastapi/dependencies/utils.py L1-
  - → ok: 150 lines TRUNCATED
- **4** t+21.0 [1.663/0.0] 14956tok
  - read fastapi/dependencies/utils.py L610-
  - → ok: 150 lines TRUNCATED
  ── compaction-summary-request @call 5
     summary the model will continue from: The user provided a problem statement for the `fastapi/fastapi` repository regarding the handling of wrapped dependencies (e.g., those using `functools.cache`). **Key Information:** * **Issue:** FastAPI's `solve_dependencies` function does not check the `__wrapped__` attribute of a dependency. Consequently, if a dependency is wrapped by a decorator like `@cache`, FastAPI fails to recognize it as a coroutine or async generator, leading to an `AttributeError: 'coroutine' object has no attribute '...'` because the resulting coroutine is not awaited. * **Proposed Solution:** Use `inspect.unwrap` on the dependency call within `solve_dependencies` to determine the actual type o …[+641 chars]
  ── context-reset (post-compaction) @call 6
- **6** t+29.8 [6.266/0.0] 11371tok
  - $ grep -rn "def solve_dependencies" fastapi/dependencies/utils.py
  - → exit=0: 565:async def solve_dependencies(
- **7** t+36.1 [0.785/0.0] 11453tok {repeat#2}
  - read fastapi/dependencies/utils.py L565-
  - → ok: 150 lines TRUNCATED
- **8** t+36.9 [1.693/0.0] 13338tok
  - read fastapi/dependencies/models.py
  - → ok: 107 lines
- **9** t+38.6 [1.496/0.2] 14618tok {tool-error}
  - $ grep -rn "inspect.unwrap" .
  - → error: CommandError: [exit=1]
  ── compaction-summary-request @call 10
     summary the model will continue from: The user reported a bug in the `fastapi/fastapi` repository where `solve_dependencies` fails to recognize async dependencies when they are wrapped by decorators (e.g., `functools.cache`), causing them to not be awaited and resulting in an `AttributeError`. **Key Details:** * **Cause:** The current implementation does not check the `__wrapped__` attribute of dependencies. * **Proposed Fix:** Use `inspect.unwrap` within `solve_dependencies` to identify the underlying type of the dependency. * **Note:** This is specifically critical for async dependencies using `functools.cache`, which may also require a `reawaitable` decorator to avoid `RuntimeError`. **Status:** * **Decisi …[+276 chars]
  ── context-reset (post-compaction) @call 11
- **11** t+44.5 [13.735/0.5] 6665tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from pydantic import BaseSettings import asyncio P = ParamSpec('P') T …[+1292 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/tmp/repro.py", line 12, in <module> from pydantic import BaseSettings File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/venv/lib/python3.13/site-packages/pydantic/__init__.py", line 437, in __getattr__ return _getattr_migration(attr_name) File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/venv/lib/python3.13/site-packages/pydantic/_migration.py", line 304, in wrapper raise Pydant …[+29 chars]
- **12** t+58.8 [11.451/0.7] 7888tok
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI import asyncio P = ParamSpec('P') T = TypeVar('T') class Reawaitable( …[+1244 chars]
  - → exit=0: Failure: 'Reawaitable' object has no attribute 'foo' [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/tmp/repro.py", line 59, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/tmp/repro.py", line 53, in test_repro response = client.get("/foo") File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~ …[+135 chars]
- **13** t+70.9 [1.978/0.7] 10499tok
  - $ python /tmp/repro.py
  - → exit=0: Failure: 'Reawaitable' object has no attribute 'foo' [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/tmp/repro.py", line 59, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/tmp/repro.py", line 53, in test_repro response = client.get("/foo") File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~ …[+135 chars]
- **14** t+73.5 [2.275/0.0] 12647tok
  - read fastapi/dependencies/models.py L75-107
  - → ok: 33 lines
- **15** t+75.8 [17.043/0.1] 13133tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' @cached_property def is_gen_callable(self) -> bool: if inspect.isgeneratorfunction(self.call): return True dunder_call = getattr(self.call, "__call__", None) # noqa: B004 return inspect.isgeneratorfunction(dunder_call) @cached_property def is_async_gen_callable(self) -> bool: if inspect …[+1858 chars]
  - → exit=0: edited
- **16** t+92.9 [1.363/0.7] 13890tok
  - $ python -m py_compile fastapi/dependencies/models.py && python /tmp/repro.py
  - → exit=0: Success
- **17** t+95.0 [0.794/0.0] 13970tok
  - $ grep -rln "is_coroutine_callable" tests | head -3
  - → exit=0: 
- **18** t+95.8 [0.795/0.0] 14042tok
  - $ grep -rln "is_gen_callable" tests | head -3
  - → exit=0: 
- **19** t+96.6 [0.771/0.0] 14113tok
  - $ grep -rln "solve_dependencies" tests | head -3
  - → exit=0: 
- **20** t+97.4 [0.923/0.0] 14182tok
  - $ find tests -name "*.py" | xargs grep -l "Depends" | head -3
  - → exit=0: tests/test_dependency_class.py tests/test_dependency_duplicates.py tests/test_dependency_after_yield_raise.py
- **21** t+98.4 [1.759/2.4] 14294tok
  - $ timeout 100 sh -c 'python -m pytest tests/test_dependency_class.py tests/test_dependency_duplicates.py tests/test_dependency_after_yield_raise.py -x -q -p no:cacheprovider'
  - → exit=0: ................. [100%] 17 passed in 0.52s
- **22** t+102.5 [0.354/0.0] 14427tok
  - get_status()
  - → ok: {'tool_calls_used': 20, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 20, 'max_tool_calls': 40, 'time_seconds_remaining': 257.14848746300004, 'max_time_minutes': 6, 'agent_elapsed_seconds': 102.85151398900007, 'max_turns': 60, 'command_timeout_seconds': 120}
  ── compaction-summary-request @call 23
     summary the model will continue from: The user reported a bug in `fastapi/fastapi` where `solve_dependencies` fails to recognize async dependencies wrapped in decorators (such as `functools.cache`), leading to an `AttributeError` because the dependencies are not awaited. **Key Information:** * **Cause:** The system does not currently check the `__wrapped__` attribute of dependencies. * **Proposed Solution:** Integrate `inspect.unwrap` within `solve_dependencies` to correctly identify the underlying dependency type. * **Additional Note:** Async dependencies using `functools.cache` may further require a `reawaitable` decorator to prevent `RuntimeError`. **Status:** * **Decisions:** The root cause has been ident …[+225 chars]
  ── context-reset (post-compaction) @call 24
- **24** t+106.7 [2.128/0.2] 3810tok
  - $ grep -rn "def solve_dependencies" .
  - → exit=0: ./fastapi/dependencies/utils.py:565:async def solve_dependencies(
- **25** t+109.0 [0.774/0.0] 3896tok {repeat#3}
  - read fastapi/dependencies/utils.py L565-
  - → ok: 150 lines TRUNCATED
- **26** t+109.8 [11.72/0.5] 5781tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from pydantic import BaseSettings from fastapi.testclient import TestCli …[+1327 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/tmp/repro.py", line 11, in <module> from pydantic import BaseSettings File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/venv/lib/python3.13/site-packages/pydantic/__init__.py", line 437, in __getattr__ return _getattr_migration(attr_name) File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/venv/lib/python3.13/site-packages/pydantic/_migration.py", line 304, in wrapper raise Pydant …[+29 chars]
- **27** t+122.1 [11.656/0.7] 7011tok
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from pydantic import BaseModel from fastapi.testclient import TestClient …[+1321 chars]
  - → exit=0: Test passed!
- **28** t+134.4 [12.895/0.7] 7559tok
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from pydantic import BaseModel from fastapi.testclient import TestClient …[+1599 chars]
  - → exit=0: Test passed!
- **29** t+147.9 [13.018/0.6] 8174tok
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from pydantic import BaseModel from fastapi.testclient import TestClient …[+1548 chars]
  - → exit=0: Test passed!
- **30** t+161.6 [11.616/0.6] 8787tok
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from pydantic import BaseModel from fastapi.testclient import TestClient …[+1277 chars]
  - → exit=0: Response 1: 200, "bar" Response 2: 200, "bar"
- **31** t+173.9 [14.276/0.6] 9359tok
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from pydantic import BaseModel from fastapi.testclient import TestClient …[+1747 chars]
  - → exit=0: Response: 200, "bar"
- **32** t+188.8 [0.823/0.0] 10031tok {repeat#2}
  - read fastapi/dependencies/utils.py L1-
  - → ok: 150 lines TRUNCATED
- **33** t+189.6 [1.551/0.0] 11480tok
  - $ grep -n "class Dependant" fastapi/dependencies/models.py
  - → exit=0: 25:class Dependant:
- **34** t+191.2 [0.777/0.0] 11594tok
  - read fastapi/dependencies/models.py L25-
  - → ok: 86 lines
- **35** t+192.0 [5.988/0.7] 12753tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from typing import Any from fastapi import Depends, FastAPI from fastapi.testclient import TestClient import asyncio async def get_settings(): return {"foo": "bar"} @cache def wrapped_get_settings(): return get_settings() app = FastAPI() @app.get('/foo') async def foo(settings: Any = Depends(wrapped_get_setting …[+346 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/tmp/repro.py", line 29, in <module> test_wrapped_dependency() ~~~~~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/tmp/repro.py", line 23, in test_wrapped_dependency response = client.get('/foo') File "/tmp/swegemma_sandbox_b617964b-307_i_uq_qrb/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ ur …[+28 chars]
- **36** t+198.6 [8.432/0.6] 17190tok
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from typing import Any from fastapi import Depends, FastAPI from fastapi.testclient import TestClient async def get_settings(): return {"foo": "bar"} @cache def wrapped_get_settings(): return get_settings() app = FastAPI() @app.get('/foo') async def foo(settings: Any = Depends(wrapped_get_settings)): return …[+331 chars]
  - → no-result: (no tool result recorded: budget/time ended the task)
