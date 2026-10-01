# fastapi_9555 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, malformed-calls x1, no-tests-after-last-edit, compacted x3, nudged
- budget: tool calls counted 25 / emitted 27 (malformed 1) · LLM calls 32 · wall 156.6s (LLM 124.0s, tools 5.8s)
- context: max prompt 15633 tok · max completion 744 · compactions 3 · nudges 1 · no-tool turns 2 · length stops 0
- work: first edit at call 16 · edits 1/1 ok · tests run 0 (0 after last edit) · max identical streak 2
- near-duplicate consecutive calls 4 · scratch scripts written before the first edit 3
- compaction summaries built from agent history: 0/3
- malformed calls: 1 from call 21 · recovered afterwards: True (edit_file: 0 malformed, valid edit landed later: None) · shapes {'tool-call-as-text': 1}
- ⚠ tool calls written as text (lost turns): 1
- visible reasoning in 2/29 responses · agent tool results with env errors: 0
- command mix: search=8, read_file=8, write-scratch=5, view=1, run-script=1, edit=1, compile=1, get_status=1, submit_patch=1
- files: gold ['fastapi/dependencies/models.py'] (+14/-8) · agent ['fastapi/dependencies/models.py'] (+11/-8)
  - `fastapi/dependencies/models.py`: first seen call 14, read 15, edited 16, in patch True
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
index fbb666a7..3537ca77 100644
--- a/fastapi/dependencies/models.py
+++ b/fastapi/dependencies/models.py
@@ -77,25 +77,28 @@ class Dependant:
 
     @cached_property
     def is_gen_callable(self) -> bool:
-        if inspect.isgeneratorfunction(self.call):
+        call = inspect.unwrap(self.call) if self.call is not None else None
+        if inspect.isgeneratorfunction(call):
             return True
-        dunder_call = getattr(self.call, "__call__", None)  # noqa: B004
+        dunder_call = getattr(call, "__call__", None)  # noqa: B004
         return inspect.isgeneratorfunction(dunder_call)
 
     @cached_property
     def is_async_gen_callable(self) -> bool:
-        if inspect.isasyncgenfunction(self.call):
+        call = inspect.unwrap(self.call) if self.call is not None else None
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
+        call = inspect.unwrap(self.call) if self.call is not None else None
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
- **0** t+0.0 [3.683/0.0] 6923tok
  - $ grep -rn "solve_dependencies" --include=*.py .
  - → exit=0: ./fastapi/dependencies/utils.py:565:async def solve_dependencies( ./fastapi/dependencies/utils.py:616: solved_result = await solve_dependencies( ./fastapi/routing.py:46: solve_dependencies, ./fastapi/routing.py:381: solved_result = await solve_dependencies( ./fastapi/routing.py:451: solved_result = await solve_dependencies(
- **1** t+3.7 [0.863/0.0] 7097tok
  - read fastapi/dependencies/utils.py L565-
  - → ok: 150 lines TRUNCATED
- **2** t+4.6 [12.254/1.0] 8982tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar import asyncio from fastapi import Depends from fastapi import FastAPI from pydantic import BaseSettings P = ParamSpec('P') T …[+1305 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_92d7cb62-0fc_4z08japh/tmp/repro.py", line 13, in <module> from pydantic import BaseSettings File "/tmp/swegemma_sandbox_92d7cb62-0fc_4z08japh/venv/lib/python3.13/site-packages/pydantic/__init__.py", line 437, in __getattr__ return _getattr_migration(attr_name) File "/tmp/swegemma_sandbox_92d7cb62-0fc_4z08japh/venv/lib/python3.13/site-packages/pydantic/_migration.py", line 304, in wrapper raise Pydant …[+29 chars]
- **3** t+17.8 [12.053/0.9] 10193tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar import asyncio from fastapi import Depends from fastapi import FastAPI from pydantic import BaseModel P = ParamSpec('P') T = T …[+1299 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_92d7cb62-0fc_4z08japh/tmp/repro.py", line 54, in <module> response = client.get("/foo") File "/tmp/swegemma_sandbox_92d7cb62-0fc_4z08japh/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensions, ^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/usr/local/lib/python3.13/dist-packages/httpx/_client.py", line 1053, in  …[+29 chars]
- **4** t+30.7 [3.884/0.6] 14818tok {tool-error}
  - $ cat /tmp/repro.py; echo "---" python /tmp/repro.py 2>&1
  - → error: CommandError: from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar import asyncio from fastapi import Depends from fastapi import FastAPI from pydantic import BaseModel P = ParamSpec('P') T = TypeVar('T') class Reawaitable(Generic[T]): __sentinel = object() def __init__(self, awaitable: Awaitable[T]) -> None …[+29 chars]
  ── compaction-summary-request @call 5
     summary the model will continue from: The user has provided a problem statement for a software engineering task in the `fastapi/fastapi` repository. **Summary of the Issue:** FastAPI's `solve_dependencies` function currently fails to correctly identify the nature (async vs. sync) of dependencies that have been wrapped (e.g., using `@functools.cache` or custom decorators). Because FastAPI does not check the `__wrapped__` attribute, a cached async dependency is treated as a synchronous function. This leads to a `AttributeError: 'coroutine' object has no attribute...` because the resulting coroutine is not awaited. **Key Technical Details:** - **Root Cause:** FastAPI does not use `inspect.unwrap()` when evaluati …[+771 chars]
  ── context-reset (post-compaction) @call 6
- **6** t+43.2 [7.489/0.2] 13328tok
  - $ grep -rn "solve_dependencies" . | head -20
  - → exit=0: ./docs/en/docs/release-notes.md:384:* ♻️ Create `dependency-cache` dict in `solve_dependencies` only if `None` (don't re-create if empty). PR [#13689](https://github.com/fastapi/fastapi/pull/13689) by [@bokshitsky](https://github.com/bokshitsky). ./docs/en/docs/release-notes.md:1559:* ♻️ Refactor and simplify internal data from `solve_dependencies()` using dataclasses. PR [#12100](https://github.com/fastapi/fastapi/pull/12100) by [@tiangolo](https://github.com/tiangolo). ./fa …[+204 chars]
- **7** t+50.9 [1.043/0.0] 13748tok {repeat#2}
  - read fastapi/dependencies/utils.py L565-
  - → ok: 150 lines TRUNCATED
- **8** t+51.9 [2.038/0.0] 15633tok
  - read fastapi/dependencies/utils.py L1-
  - → ok: 150 lines TRUNCATED
  ── compaction-summary-request @call 9
     summary the model will continue from: The AI agent has analyzed a bug report for the `fastapi/fastapi` repository regarding the `solve_dependencies` function. **Key Information:** * **Issue:** FastAPI fails to correctly identify async dependencies that have been wrapped by decorators (e.g., `@functools.cache`), treating them as synchronous. This results in an `AttributeError` because the returning coroutine is not awaited. * **Root Cause:** The system does not check the `__wrapped__` attribute of dependencies. * **Proposed Solution:** Use `inspect.unwrap()` within `solve_dependencies` to accurately determine if a dependency is a coroutine or async generator. **Decisions Made:** * The problem is confirmed as r …[+278 chars]
  ── context-reset (post-compaction) @call 10
- **10** t+58.3 [13.6/0.6] 7341tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from pydantic import BaseModel P = ParamSpec('P') T = TypeVar('T') cl …[+1173 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_92d7cb62-0fc_4z08japh/tmp/repro.py", line 52, in <module> response = client.get('/foo') File "/tmp/swegemma_sandbox_92d7cb62-0fc_4z08japh/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensions, ^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/usr/local/lib/python3.13/dist-packages/httpx/_client.py", line 1053, in  …[+29 chars]
- **11** t+72.6 [3.566/0.7] 11916tok
  - $ timeout 20 python /tmp/repro.py 2>&1 | tail -n 20
  - → exit=0: File "/tmp/swegemma_sandbox_92d7cb62-0fc_4z08japh/venv/lib/python3.13/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app raise exc File "/tmp/swegemma_sandbox_92d7cb62-0fc_4z08japh/venv/lib/python3.13/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app await app(scope, receive, sender) File "/tmp/swegemma_sandbox_92d7cb62-0fc_4z08japh/workspace/fastapi/routing.py", line 111, in app response = await f(request) ^^^^^^^^^^^^^^^^ File "/tm …[+158 chars]
- **12** t+76.8 [1.337/0.0] 12454tok
  - read fastapi/dependencies/utils.py L610-630
  - → ok: 21 lines
- **13** t+78.2 [1.135/0.0] 12766tok
  - read fastapi/dependencies/utils.py L631-650
  - → ok: 20 lines
- **14** t+79.3 [0.919/0.2] 13148tok
  - $ grep -rn "class Dependant" .
  - → exit=0: ./fastapi/dependencies/models.py:25:class Dependant:
- **15** t+80.4 [0.653/0.0] 13231tok
  - read fastapi/dependencies/models.py
  - → ok: 107 lines
- **16** t+81.1 [18.364/0.1] 14511tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' @cached_property def is_gen_callable(self) -> bool: if inspect.isgeneratorfunction(self.call): return True dunder_call = getattr(self.call, "__call__", None) # noqa: B004 return inspect.isgeneratorfunction(dunder_call) @cached_property def is_async_gen_callable(self) -> bool: if inspect …[+1963 chars]
  - → exit=0: edited
  ── compaction-summary-request @call 17
     summary the model will continue from: The AI agent is addressing a bug in the `fastapi/fastapi` repository where the `solve_dependencies` function fails to recognize async dependencies that have been wrapped by decorators (such as `@functools.cache`). This causes the system to treat them as synchronous, leading to an `AttributeError` because the resulting coroutines are not awaited. **Key Decisions & Findings:** * **Root Cause:** The dependency resolution logic fails to check the `__wrapped__` attribute of functions. * **Proposed Fix:** Implement `inspect.unwrap()` within `solve_dependencies` to correctly identify async coroutines and generators. * **Status:** The issue is confirmed and reproducible; a tempor …[+231 chars]
  ── context-reset (post-compaction) @call 18
- **18** t+103.4 [13.356/0.5] 5712tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from pydantic import BaseSettings import asyncio P = ParamSpec('P') T …[+1342 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_92d7cb62-0fc_4z08japh/tmp/repro.py", line 12, in <module> from pydantic import BaseSettings File "/tmp/swegemma_sandbox_92d7cb62-0fc_4z08japh/venv/lib/python3.13/site-packages/pydantic/__init__.py", line 437, in __getattr__ return _getattr_migration(attr_name) File "/tmp/swegemma_sandbox_92d7cb62-0fc_4z08japh/venv/lib/python3.13/site-packages/pydantic/_migration.py", line 304, in wrapper raise Pydant …[+29 chars]
- **19** t+117.3 [11.702/0.6] 6935tok
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI import asyncio P = ParamSpec('P') T = TypeVar('T') class Reawaitable( …[+1322 chars]
  - → exit=0: Success
- **20** t+129.6 [1.025/0.0] 7484tok
  - $ grep -rln "is_coroutine_callable" tests | head -3
  - → exit=0: 
- **21** t+130.7 [0.61/0.0] 7557tok fin=stop {no-tool-call, text-tool-call}
  - thought: <|tool_call>call:grep -rn "is_coroutine_callable" . <|"|>}<tool_call|>
  - (no tool call)
  - → text: 
  ── nudge @call 22: Your previous response reached the token limit before the tool call finished closing (<|tool_call|> was cut off). Do NOT repeat your prior reasoning in thought—emit your next tool  …[+106 chars]
- **22** t+131.3 [0.789/0.0] 7648tok {repeat#2}
  - $ grep -rln "is_coroutine_callable" tests | head -3
  - → exit=0: 
- **23** t+132.1 [0.773/0.1] 7717tok
  - $ grep -r "is_coroutine_callable" .
  - → exit=0: ./fastapi/dependencies/utils.py: elif use_sub_dependant.is_coroutine_callable: ./fastapi/dependencies/models.py: def is_coroutine_callable(self) -> bool: [stderr] grep: ./fastapi/dependencies/__pycache__/utils.cpython-313.pyc: binary file matches grep: ./fastapi/dependencies/__pycache__/models.cpython-313.pyc: binary file matches
- **24** t+133.0 [0.777/0.2] 7893tok
  - $ grep -rln "solve_dependencies" .
  - → exit=0: ./docs/en/docs/release-notes.md ./fastapi/dependencies/utils.py ./fastapi/dependencies/__pycache__/utils.cpython-313.pyc ./fastapi/__pycache__/routing.cpython-313.pyc ./fastapi/routing.py
- **25** t+134.0 [0.621/0.0] 8035tok
  - read fastapi/dependencies/utils.py
  - → ok: 150 lines TRUNCATED
- **26** t+134.6 [1.522/0.0] 9478tok
  - $ grep -n "def solve_dependencies" fastapi/dependencies/utils.py
  - → exit=0: 565:async def solve_dependencies(
- **27** t+136.2 [0.942/0.0] 9561tok
  - read fastapi/dependencies/utils.py L565-650
  - → ok: 86 lines
- **28** t+137.1 [1.432/0.1] 10714tok
  - $ python -m py_compile fastapi/dependencies/models.py
  - → exit=0: 
- **29** t+138.6 [0.316/0.0] 10783tok
  - get_status()
  - → ok: {'tool_calls_used': 25, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 15, 'max_tool_calls': 40, 'time_seconds_remaining': 221.05132504199992, 'max_time_minutes': 6, 'agent_elapsed_seconds': 138.94867583199994, 'max_turns': 60, 'command_timeout_seconds': 120}
- **30** t+138.9 [0.364/0.0] 10948tok
  - submit_patch()
  - → ok: {'patch_size': 1793, 'files_changed': 1}
- **31** t+139.3 [6.875/None] 10999tok fin=stop {no-tool-call}
  - thought: The issue was that FastAPI's dependency resolution logic did not account for wrapped functions (e.g., those decorated with `@functools.cache`). When a dependency was wrapped, the `Dependant` model's properties (`is_gen_callable`, `is_async_gen_callable`, and `is_coroutine_callable`) would return `False` because they checked the wrapper instead of the underlying function. This l …[+855 chars]
  - (no tool call)
  - → text: 
