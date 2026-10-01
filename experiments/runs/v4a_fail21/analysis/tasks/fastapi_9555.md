# fastapi_9555 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, malformed-calls x3, identical-call-streak x3, edit-failures x3, compacted x2
- budget: tool calls counted 21 / emitted 26 (malformed 3) · LLM calls 29 · wall 169.6s (LLM 137.6s, tools 9.3s)
- context: max prompt 16729 tok · max completion 717 · compactions 2 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 14 · edits 1/4 ok · tests run 3 (3 after last edit) · max identical streak 3
  - streak ×3 from call 14, ended by self: edit fastapi/dependencies/models.py old=0L/0c new=25L/971c
- near-duplicate consecutive calls 2 · scratch scripts written before the first edit 3
- compaction summaries built from agent history: 0/2
- malformed calls: 3 from call 14 · recovered afterwards: False (edit_file: 3 malformed, valid edit landed later: False) · shapes {'backtick-then-next-key-inline': 3}
- visible reasoning in 1/27 responses · agent tool results with env errors: 0 · longest action cycle: period 1 × 3
- command mix: search=10, read_file=3, write-scratch=3, edit_file=3, test=3, edit=1, compile=1, get_status=1, submit_patch=1
- files: gold ['fastapi/dependencies/models.py'] (+14/-8) · agent ['fastapi/dependencies/models.py'] (+11/-8)
  - `fastapi/dependencies/models.py`: first seen call 9, read 10, edited 17, in patch True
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
- **0** t+0.0 [3.742/0.0] 6686tok
  - $ grep -rn "solve_dependencies" --include=*.py . | head -30
  - → exit=0: ./fastapi/dependencies/utils.py:565:async def solve_dependencies( ./fastapi/dependencies/utils.py:616: solved_result = await solve_dependencies( ./fastapi/routing.py:46: solve_dependencies, ./fastapi/routing.py:381: solved_result = await solve_dependencies( ./fastapi/routing.py:451: solved_result = await solve_dependencies(
- **1** t+3.8 [0.873/0.0] 6865tok
  - read fastapi/dependencies/utils.py L565-
  - → ok: 150 lines TRUNCATED
- **2** t+4.7 [12.108/1.0] 8750tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar import asyncio from fastapi import Depends from fastapi import FastAPI from pydantic import BaseSettings P = ParamSpec('P') T …[+1288 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_7bfe7786-7a6_qmxiccqv/tmp/repro.py", line 13, in <module> from pydantic import BaseSettings File "/tmp/swegemma_sandbox_7bfe7786-7a6_qmxiccqv/venv/lib/python3.13/site-packages/pydantic/__init__.py", line 437, in __getattr__ return _getattr_migration(attr_name) File "/tmp/swegemma_sandbox_7bfe7786-7a6_qmxiccqv/venv/lib/python3.13/site-packages/pydantic/_migration.py", line 304, in wrapper raise Pydant …[+29 chars]
- **3** t+17.7 [11.935/0.8] 9951tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar import asyncio from fastapi import Depends from fastapi import FastAPI from pydantic import BaseModel P = ParamSpec('P') T = T …[+1282 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_7bfe7786-7a6_qmxiccqv/tmp/repro.py", line 60, in <module> raise e File "/tmp/swegemma_sandbox_7bfe7786-7a6_qmxiccqv/tmp/repro.py", line 54, in <module> response = client.get("/foo") File "/tmp/swegemma_sandbox_7bfe7786-7a6_qmxiccqv/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensions, ^^^^^^^^^^^^ …[+29 chars]
- **4** t+30.5 [3.645/0.0] 14552tok
  - $ grep -C 5 "is_coroutine_callable" fastapi/dependencies/utils.py
  - → exit=0: solved = await _solve_generator( dependant=use_sub_dependant, stack=use_astack, sub_values=solved_result.values, ) elif use_sub_dependant.is_coroutine_callable: solved = await call(**solved_result.values) else: solved = await run_in_threadpool(call, **solved_result.values) if sub_dependant.name is not None: values[sub_dependant.name] = solved
  ── compaction-summary-request @call 5
     summary the model will continue from: The conversation consists of a problem statement provided to an AI agent for a software engineering task in the `fastapi/fastapi` repository. **Problem Summary:** FastAPI's `solve_dependencies` function fails to correctly identify async dependencies when they are wrapped (e.g., using `functools.cache`), leading to an `AttributeError: 'coroutine' object has no attribute...` because the wrapper is not recognized as a coroutine and thus is not awaited. **Proposed Solution:** Use `inspect.unwrap` on the dependency call within `solve_dependencies` to access the original function. This allows FastAPI to accurately determine if the underlying dependency is a coroutine or an asyn …[+705 chars]
  ── context-reset (post-compaction) @call 6
- **6** t+41.5 [5.04/0.0] 9421tok
  - $ grep -rn "solve_dependencies" fastapi/dependencies/utils.py
  - → exit=0: 565:async def solve_dependencies( 616: solved_result = await solve_dependencies(
- **7** t+46.5 [0.949/0.0] 9517tok
  - read fastapi/dependencies/utils.py L565-650
  - → ok: 86 lines
- **8** t+47.5 [1.448/0.0] 10670tok {tool-error}
  - $ grep -rn "class Dependant" fastapi/dependencies/utils.py
  - → error: CommandError: [exit=1]
- **9** t+49.0 [0.773/0.0] 10760tok
  - $ grep -rn "class Dependant" fastapi/ | head -20
  - → exit=0: fastapi/dependencies/models.py:25:class Dependant:
- **10** t+49.7 [0.593/0.0] 10847tok
  - read fastapi/dependencies/models.py
  - → ok: 107 lines
- **11** t+50.3 [12.334/0.6] 12127tok {tool-error}
  - $ cat > /tmp/repro_fixed.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar import asyncio import inspect from fastapi import Depends from fastapi import FastAPI from pydantic import BaseModel P = …[+1309 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_7bfe7786-7a6_qmxiccqv/tmp/repro_fixed.py", line 61, in <module> raise e File "/tmp/swegemma_sandbox_7bfe7786-7a6_qmxiccqv/tmp/repro_fixed.py", line 55, in <module> response = client.get("/foo") File "/tmp/swegemma_sandbox_7bfe7786-7a6_qmxiccqv/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensions,  …[+29 chars]
- **12** t+63.3 [3.84/0.0] 16729tok
  - $ grep -n "is_coroutine_callable" fastapi/dependencies/models.py
  - → exit=0: 93: def is_coroutine_callable(self) -> bool:
  ── compaction-summary-request @call 13
     summary the model will continue from: The conversation outlines a software engineering task within the `fastapi/fastapi` repository to fix a bug where `solve_dependencies` fails to recognize async dependencies when they are wrapped (e.g., by `functools.cache`). This results in an `AttributeError` because the wrapped function is not awaited. **Key Decisions & Proposed Solution:** * **Technical Fix:** The agent proposes using `inspect.unwrap` on the dependency call within `solve_dependencies`. This will allow FastAPI to access the original underlying function and correctly identify if it is a coroutine or async generator. * **Context:** The issue is triggered by the interaction between decorators (specifically  …[+336 chars]
  ── context-reset (post-compaction) @call 14
- **14** t+71.4 [17.305/0.0] 9315tok {malformed-args, tool-error}
  - edit fastapi/dependencies/models.py old=0L/0c new=25L/971c
  - raw args (missing ['old_string'], unexpected ['"__call__", None)  # noqa', '@cached_property\n    def is_gen_callable(self) -> bool']): `{"filepath": "fastapi/dependencies/models.py", "new_string": " @cached_property\n def is_gen_callable(self) -> bool:\n call = inspect.unwrap(self.call)\n if inspect.isgeneratorfunction(call):\n return True\n dunder_call = getattr(call, \"__call__\", None) # noqa: B004\n return inspect.isgeneratorfunction(dunder_call)\n\n @cached_property\n def is_async_gen_callable(self) -> boo …[+130 chars]`
  - → adk-error: Invoking `edit_file()` failed as the following mandatory input parameters are not present: old_string You could retry calling this tool, but it is IMPORTANT for you to provide all the mandatory parameters.
- **15** t+88.7 [13.37/0.0] 9765tok {malformed-args, tool-error}
  - edit fastapi/dependencies/models.py old=0L/0c new=25L/971c
  - raw args (missing ['old_string'], unexpected ['"__call__", None)  # noqa', '@cached_property\n    def is_gen_callable(self) -> bool']): `{"filepath": "fastapi/dependencies/models.py", "new_string": " @cached_property\n def is_gen_callable(self) -> bool:\n call = inspect.unwrap(self.call)\n if inspect.isgeneratorfunction(call):\n return True\n dunder_call = getattr(call, \"__call__\", None) # noqa: B004\n return inspect.isgeneratorfunction(dunder_call)\n\n @cached_property\n def is_async_gen_callable(self) -> boo …[+130 chars]`
  - → adk-error: Invoking `edit_file()` failed as the following mandatory input parameters are not present: old_string You could retry calling this tool, but it is IMPORTANT for you to provide all the mandatory parameters.
  - ⟳ identical call and result repeated 1 more time(s): calls 16–16
- **17** t+115.5 [16.711/0.1] 10665tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' @cached_property def is_gen_callable(self) -> bool: if inspect.isgeneratorfunction(self.call): return True dunder_call = getattr(self.call, "__call__", None) # noqa: B004 return inspect.isgeneratorfunction(dunder_call) @cached_property def is_async_gen_callable(self) -> bool: if inspect …[+1858 chars]
  - → exit=0: edited
- **18** t+132.3 [1.36/0.7] 11422tok
  - $ python -m py_compile fastapi/dependencies/models.py && python /tmp/repro_fixed.py
  - → exit=0: Status: 200, Body: "bar"
- **19** t+134.4 [0.294/0.0] 11517tok
  - get_status()
  - → ok: {'tool_calls_used': 14, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 26, 'max_tool_calls': 40, 'time_seconds_remaining': 225.31222192099995, 'max_time_minutes': 6, 'agent_elapsed_seconds': 134.68777895200037, 'max_turns': 60, 'command_timeout_seconds': 120}
- **20** t+134.7 [0.927/0.0] 11682tok
  - $ grep -rln "is_coroutine_callable" tests | head -n 20
  - → exit=0: 
- **21** t+135.6 [0.783/0.0] 11757tok
  - $ grep -rln "Dependant" tests | head -n 20
  - → exit=0: 
- **22** t+136.4 [0.806/0.2] 11828tok
  - $ grep -rln "solve_dependencies" . | head -n 20
  - → exit=0: ./docs/en/docs/release-notes.md ./fastapi/dependencies/utils.py ./fastapi/dependencies/__pycache__/utils.cpython-313.pyc ./fastapi/__pycache__/routing.cpython-313.pyc ./fastapi/routing.py
- **23** t+137.4 [1.096/1.8] 11976tok {tool-error}
  - $ timeout 100 python -m pytest fastapi/tests/test_dependencies.py -x -q -p no:cacheprovider
  - → error: CommandError: ERROR: file or directory not found: fastapi/tests/test_dependencies.py [exit=4] no tests ran in 0.03s ERROR: file or directory not found: fastapi/tests/test_dependencies.py
- **24** t+140.3 [0.656/0.0] 12135tok
  - $ find tests -name "*dependencies*"
  - → exit=0: tests/test_tutorial/test_dependencies tests/test_tutorial/test_testing_dependencies tests/test_ws_dependencies.py
- **25** t+141.0 [1.098/2.4] 12232tok
  - $ timeout 100 python -m pytest tests/test_tutorial/test_dependencies -x -q -p no:cacheprovider
  - → exit=0: ........................................................................ [ 50%] ....................................................................... [100%] 143 passed in 1.01s
- **26** t+144.5 [1.114/1.7] 12353tok
  - $ timeout 100 python -m pytest tests/test_ws_dependencies.py -x -q -p no:cacheprovider
  - → exit=0: ... [100%] 3 passed in 0.33s
- **27** t+147.2 [0.32/0.0] 12458tok
  - submit_patch()
  - → ok: {'patch_size': 1688, 'files_changed': 1}
- **28** t+147.6 [11.023/None] 12509tok fin=stop {no-tool-call}
  - thought: The issue was that FastAPI's dependency resolution did not consider the `__wrapped__` attribute of a dependency call. This caused problems when dependencies were wrapped with decorators like `functools.cache` or custom reawaitable wrappers, as the wrapper itself might not be identified as a coroutine or async generator, even if the underlying function is. I fixed this by applyi …[+1265 chars]
  - (no tool call)
  - → text: 
