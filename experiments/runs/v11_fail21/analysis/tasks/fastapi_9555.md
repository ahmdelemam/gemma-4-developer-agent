# fastapi_9555 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, compacted x2, undeclared-tool-call
- budget: tool calls counted 18 / emitted 19 (malformed 0) · LLM calls 22 · wall 211.1s (LLM 159.0s, tools 10.2s)
- context: max prompt 16205 tok · max completion 1544 · compactions 2 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 12 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 2 · scratch scripts written before the first edit 4
- compaction summaries built from agent history: 2/2
- thinking: 19/22 model calls carried thoughts · 6026 completion tokens on those calls
- visible reasoning in 19/20 responses · agent tool results with env errors: 0
- command mix: write-scratch=5, run-script=5, view=3, read_file=2, run_skill_script=1, edit=1, test=1, submit_patch=1
- files: gold ['fastapi/dependencies/models.py'] (+14/-8) · agent ['fastapi/dependencies/models.py'] (+11/-8)
  - `fastapi/dependencies/models.py`: first seen call 11, read 11, edited 12, in patch True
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
- **0** t+0.0 [19.604/0.0] 7785tok
  - thought: The issue is that FastAPI's `solve_dependencies` does not handle wrapped dependencies (e.g., those wrapped by `@functools.cache` or a custom decorator like `reawaitable`). When a dependency is wrapped, FastAPI might not correctly identify if it's a coroutine or an async generator, leading to errors like `AttributeError: 'coroutine' object has no attribute 'foo'` because it does …[+352 chars]
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from pydantic import BaseSettings import asyncio from httpx import Asyn …[+1416 chars]
  - → exit=0: 
- **1** t+19.6 [13.072/0.0] 8548tok
  - thought: Wait, I used `@asyncio.main()` which is not a thing. I should just define `async def main()` and call `asyncio.run(main())`. Let me fix the repro script.
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from pydantic import BaseSettings import asyncio from httpx import Asyn …[+1343 chars]
  - → exit=0: 
- **2** t+32.7 [1.161/1.0] 9152tok {tool-error}
  - thought: Now run the repro script.
  - $ timeout 20 python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_3c67d46f-1bd_hcop8dhd/tmp/repro.py", line 12, in <module> from pydantic import BaseSettings File "/tmp/swegemma_sandbox_3c67d46f-1bd_hcop8dhd/venv/lib/python3.13/site-packages/pydantic/__init__.py", line 437, in __getattr__ return _getattr_migration(attr_name) File "/tmp/swegemma_sandbox_3c67d46f-1bd_hcop8dhd/venv/lib/python3.13/site-packages/pydantic/_migration.py", line 304, in wrapper raise Pydant …[+29 chars]
- **3** t+34.8 [13.809/0.0] 9879tok
  - thought: It seems the environment is using Pydantic v2, where `BaseSettings` has moved to `pydantic-settings`. I should update the repro script to use a simple class instead of `BaseSettings` to avoid this dependency issue, as the core of the problem is about how FastAPI handles the dependency call.
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI import asyncio from httpx import AsyncClient P = ParamSpec('P') T = Ty …[+1323 chars]
  - → exit=0: 
- **4** t+48.7 [1.231/0.8] 10502tok {tool-error, repeat#2}
  - thought: Now run the repro script again.
  - $ timeout 20 python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_3c67d46f-1bd_hcop8dhd/tmp/repro.py", line 61, in <module> asyncio.run(main()) ~~~~~~~~~~~^^^^^^^^ File "/usr/lib/python3.13/asyncio/runners.py", line 196, in run return runner.run(main) ~~~~~~~~~~^^^^^^ File "/usr/lib/python3.13/asyncio/runners.py", line 119, in run return self._loop.run_until_complete(task) ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^ File "/usr/lib/python3.13/asyncio/base_events.py", line 7 …[+29 chars]
- **5** t+50.7 [21.492/0.0] 11242tok
  - thought: Ah, `AsyncClient` in newer versions of `httpx` doesn't take `app` in `__init__`. I should use `AsyncClient(app=app, base_url="http://test")` is wrong, it should be `AsyncClient(app=app, base_url="http://test")` but wait, `httpx.AsyncClient` DOES take `app` if it's used for testing. Let me check the `httpx` version or just use `app` in `AsyncClient` correctly. Actually, for Fast …[+1020 chars]
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from fastapi.testclient import TestClient P = ParamSpec('P') T = TypeV …[+1276 chars]
  - → exit=0: 
- **6** t+72.2 [1.242/0.7] 12194tok {tool-error, repeat#3}
  - thought: Now run the repro script.
  - $ timeout 20 python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_3c67d46f-1bd_hcop8dhd/tmp/repro.py", line 60, in <module> test_foo() ~~~~~~~~^^ File "/tmp/swegemma_sandbox_3c67d46f-1bd_hcop8dhd/tmp/repro.py", line 53, in test_foo response = client.get("/foo") File "/tmp/swegemma_sandbox_3c67d46f-1bd_hcop8dhd/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensions …[+29 chars]
- **7** t+74.1 [6.322/0.7] 16205tok {undeclared-tool}
  - thought: The traceback is cut off, but it's likely the same issue. Let's see the end of the traceback if possible. Wait, the traceback is very long. Let me try to run it and pipe to a file or just look at the last few lines. Actually, if I look at the provided issue, the error should be `AttributeError: 'coroutine' object has no attribute 'foo'`. Let's try to find where `solve_dependencies` is.
  - run_skill_script({"args": ["solve_dependencies"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 53 source files, 426 test files (paths relative to the repo root); terms: dependencies, solve, solve_dependencies\nSource files (best first; similar scores = equally like …[+1536 chars]
  ── compaction-summary-request @call 8
     summary the model will continue from: The conversation centers on a bug in the `fastapi/fastapi` repository where `solve_dependencies` fails to correctly identify whether a dependency is a coroutine or async generator if it has been wrapped (e.g., by `@functools.cache` or a custom decorator). This results in the dependency not being awaited, leading to errors such as `AttributeError: 'coroutine' object has no attribute '...'`. **Key Information & Decisions:** * **Root Cause:** FastAPI does not consider the `__wrapped__` attribute of the dependency call when determining its type. * **Proposed Solution:** Use `inspect.unwrap` on the dependency call within `solve_dependencies` before determining if it is a corou …[+636 chars]
  ── context-reset (post-compaction) @call 9
- **9** t+98.0 [6.337/0.0] 10300tok
  - thought: Okay, `solve_dependencies` is in `fastapi/dependencies/utils.py`. Let's examine it.
  - $ sed -n '560,640p' fastapi/dependencies/utils.py
  - → exit=0: background_tasks: Optional[StarletteBackgroundTasks] response: Response dependency_cache: Dict[DependencyCacheKey, Any] async def solve_dependencies( *, request: Union[Request, WebSocket], dependant: Dependant, body: Optional[Union[Dict[str, Any], FormData]] = None, background_tasks: Optional[StarletteBackgroundTasks] = None, response: Optional[Response] = None, dependency_overrides_provider: Optional[Any] = None, dependency_cache: Optional[Dict[DependencyCacheKey, Any]] = No …[+164 chars]
- **10** t+104.3 [2.157/0.0] 11324tok
  - thought: I need to see more of `solve_dependencies` to see where it checks if it's a coroutine or async generator.
  - $ sed -n '641,750p' fastapi/dependencies/utils.py
  - → exit=0: stack=use_astack, sub_values=solved_result.values, ) elif use_sub_dependant.is_coroutine_callable: solved = await call(**solved_result.values) else: solved = await run_in_threadpool(call, **solved_result.values) if sub_dependant.name is not None: values[sub_dependant.name] = solved if sub_dependant.cache_key not in dependency_cache: dependency_cache[sub_dependant.cache_key] = solved path_values, path_errors = request_params_to_args( dependant.path_params, request.path_params  …[+79 chars]
- **11** t+106.5 [7.942/0.0] 12638tok
  - thought: I see where it's checking: ```python elif (\n use_sub_dependant.is_gen_callable or use_sub_dependant.is_async_gen_callable\n ):\n use_astack = request_astack\n if sub_dependant.scope == \"function\":\n use_astack = function_astack\n solved = await _solve_generator(\n dependant=use_sub_dependant,\n stack=use_astack,\n sub_values=solved_result.values,\n )\n elif use_sub_dependant …[+455 chars]
  - read fastapi/dependencies/models.py
  - → ok: 107 lines
- **12** t+114.4 [37.196/0.1] 14174tok
  - thought: I found the properties: `is_gen_callable`, `is_async_gen_callable`, and `is_coroutine_callable`. ```python @cached_property def is_gen_callable(self) -> bool: if inspect.isgeneratorfunction(self.call): return True dunder_call = getattr(self.call, "__call__", None) # noqa: B004 return inspect.isgeneratorfunction(dunder_call) @cached_property def is_async_gen_callable(self) -> bo …[+2059 chars]
  - $ cat > /tmp/old.txt <<'OLD_EOF' @cached_property def is_gen_callable(self) -> bool: if inspect.isgeneratorfunction(self.call): return True dunder_call = getattr(self.call, "__call__", None) # noqa: B004 return inspect.isgeneratorfunction(dunder_call) @cached_property def is_async_gen_callable(self) -> bool: if inspect …[+1922 chars]
  - → exit=0: edited, compiles
- **13** t+151.7 [1.58/0.6] 15758tok {tool-error, repeat#4}
  - thought: Now let's run the repro script again.
  - $ timeout 20 python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_3c67d46f-1bd_hcop8dhd/tmp/repro.py", line 60, in <module> test_foo() ~~~~~~~~^^ File "/tmp/swegemma_sandbox_3c67d46f-1bd_hcop8dhd/tmp/repro.py", line 57, in test_foo assert response.text == "bar" ^^^^^^^^^^^^^^^^^^^^^^ AssertionError [exit=1] Status: 200 Content: "bar" Traceback (most recent call last): File "/tmp/swegemma_sandbox_3c67d46f-1bd_hcop8dhd/tmp/repro.py", line 60, in <module> test_foo() ~ …[+28 chars]
  ── compaction-summary-request @call 14
     summary the model will continue from: **Summary:** The conversation focuses on resolving a bug in the `fastapi/fastapi` repository where the `solve_dependencies` function fails to correctly identify wrapped dependencies (e.g., those using `@functools.cache` or custom decorators) as coroutines or async generators. This leads to an `AttributeError` because the resulting coroutine object is not awaited. **Key Information & Decisions:** * **Root Cause:** `solve_dependencies` does not account for the `__wrapped__` attribute of a dependency call. * **Proposed Solution:** Use `inspect.unwrap` on the dependency call within `solve_dependencies` to correctly identify its type. * **Reproduction Progress:** The AI agent  …[+558 chars]
  ── context-reset (post-compaction) @call 15
- **15** t+168.4 [7.833/0.0] 8016tok {tool-error}
  - thought: Wait, the `AssertionError` is on `assert response.text == "bar"`. But the stdout says: `Status: 200` `Content: "bar"` Wait, `response.text` might be `"\"bar\""` (with quotes) because the endpoint returns a string and FastAPI might be JSON encoding it? Let's check the repro script. ```python @app.get('/foo') async def foo(settings: Settings = Depends(get_settings)) -> str: retur …[+175 chars]
  - read /tmp/repro.py
  - → error: FileReadError: Path traversal detected: '/tmp/repro.py' escapes workspace root.
- **16** t+176.2 [1.671/0.0] 8258tok
  - thought: Ah, I cannot read `/tmp/repro.py` with `read_file` because it's outside the workspace root. I should use `run_command cat /tmp/repro.py`.
  - $ cat /tmp/repro.py
  - → exit=0: from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from fastapi.testclient import TestClient P = ParamSpec('P') T = TypeVar('T') # Based off https://github.com/python/cpython/issues/90780#issuecomment-1093943964 class Reawaitable(Generic[T]): __sentin …[+173 chars]
- **17** t+177.9 [12.627/0.0] 8896tok
  - thought: Yes, `response.text` will be `"\"bar\""` because FastAPI returns it as JSON. Let's fix the repro script to expect `"\"bar\""`.
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from fastapi.testclient import TestClient P = ParamSpec('P') T = TypeV …[+1278 chars]
  - → exit=0: 
- **18** t+190.6 [1.231/0.7] 9477tok {repeat#5}
  - thought: Now let's run it again.
  - $ timeout 20 python /tmp/repro.py
  - → exit=0: Status: 200 Content: "bar"
- **19** t+192.5 [1.555/5.6] 9565tok {undeclared-tool}
  - thought: Great! The repro script now passes. This means the fix is working. Now I'll run the verification script.
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: fastapi/dependencies/models.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nStatus: 200\nContent: "bar"\nTests: tests/test_tutorial/test_dependencies/test_tutorial008e.py, …[+292 chars]
- **20** t+199.7 [0.828/0.0] 9843tok
  - thought: The verification script passed. I'm ready to submit.
  - submit_patch()
  - → ok: {'patch_size': 1688, 'files_changed': 1}
- **21** t+200.5 [0.104/None] 9906tok fin=stop {no-tool-call}
  - (no tool call)
  - → empty: 
