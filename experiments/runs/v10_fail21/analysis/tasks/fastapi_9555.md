# fastapi_9555 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, compacted x3, undeclared-tool-call
- budget: tool calls counted 13 / emitted 14 (malformed 0) · LLM calls 18 · wall 249.3s (LLM 165.5s, tools 19.1s)
- context: max prompt 14899 tok · max completion 1534 · compactions 3 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 7 · edits 1/1 ok · tests run 3 (2 after last edit) · max identical streak 1
- near-duplicate consecutive calls 1 · scratch scripts written before the first edit 1
- compaction summaries built from agent history: 3/3
- thinking: 15/18 model calls carried thoughts · 6101 completion tokens on those calls
- visible reasoning in 15/15 responses · agent tool results with env errors: 0
- command mix: test=3, write-scratch=2, run-script=2, view=2, read_file=2, run_skill_script=1, edit=1, submit_patch=1
- files: gold ['fastapi/dependencies/models.py'] (+14/-8) · agent ['fastapi/dependencies/models.py'] (+11/-8)
  - `fastapi/dependencies/models.py`: first seen call 6, read 6, edited 7, in patch True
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
- **0** t+0.0 [21.153/1.0] 7746tok {tool-error}
  - thought: The user wants to fix a bug in FastAPI where wrapped dependencies (e.g., using `@functools.cache`) are not correctly identified as async if the original function was async. The issue is that FastAPI's `solve_dependencies` function doesn't use `inspect.unwrap` on the dependency call, so it doesn't see through the wrapper to determine if it should be awaited. Plan: 1. Reproduce t …[+298 chars]
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI from pydantic import BaseSettings import asyncio from httpx import Asyn …[+1714 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_d37fd24e-cf7_5fbar32v/tmp/repro.py", line 12, in <module> from pydantic import BaseSettings File "/tmp/swegemma_sandbox_d37fd24e-cf7_5fbar32v/venv/lib/python3.13/site-packages/pydantic/__init__.py", line 437, in __getattr__ return _getattr_migration(attr_name) File "/tmp/swegemma_sandbox_d37fd24e-cf7_5fbar32v/venv/lib/python3.13/site-packages/pydantic/_migration.py", line 304, in wrapper raise Pydant …[+29 chars]
- **1** t+22.1 [13.175/0.9] 9236tok {tool-error}
  - thought: It seems the environment is using Pydantic v2, where `BaseSettings` has moved to `pydantic-settings`. I should adjust the repro script.
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI try: from pydantic_settings import BaseSettings except ImportError: …[+1316 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_d37fd24e-cf7_5fbar32v/tmp/repro.py", line 57, in <module> response = client.get("/foo") File "/tmp/swegemma_sandbox_d37fd24e-cf7_5fbar32v/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensions, ^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/usr/local/lib/python3.13/dist-packages/httpx/_client.py", line 1053, in  …[+29 chars]
- **2** t+36.2 [6.02/0.7] 13752tok
  - thought: The output was truncated, but it seems to be failing. Let me try to run it again and capture the full traceback if possible, or just look at the end of the traceback. Actually, the traceback is very long. Let me try to run it and print only the last few lines of the traceback. Wait, the issue description says: `AttributeError: 'coroutine' object has no attribute 'foo'`. Let me  …[+30 chars]
  - $ timeout 20 python /tmp/repro.py 2>&1 | tail -n 20
  - → exit=0: File "/tmp/swegemma_sandbox_d37fd24e-cf7_5fbar32v/venv/lib/python3.13/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app raise exc File "/tmp/swegemma_sandbox_d37fd24e-cf7_5fbar32v/venv/lib/python3.13/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app await app(scope, receive, sender) File "/tmp/swegemma_sandbox_d37fd24e-cf7_5fbar32v/workspace/fastapi/routing.py", line 111, in app response = await f(request) ^^^^^^^^^^^^^^^^ File "/tm …[+158 chars]
- **3** t+42.9 [10.444/0.7] 14375tok {undeclared-tool}
  - thought: Wait, the error is `AttributeError: 'Reawaitable' object has no attribute 'foo'`. The issue description said `AttributeError: 'coroutine' object has no attribute 'foo'`. This is because in my repro script, `get_settings` is wrapped by `@cache` and `@reawaitable`. `@reawaitable` returns a `Reawaitable` object. If FastAPI doesn't await it, it passes the `Reawaitable` object to th …[+975 chars]
  - run_skill_script({"args": ["\"solve_dependencies\""], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 53 source files, 426 test files (paths relative to the repo root); terms: dependencies, solve, solve_dependencies\nSource files (best first; similar scores = equally like …[+1536 chars]
  ── compaction-summary-request @call 4
     summary the model will continue from: The conversation consists of a user providing a software engineering task for the `fastapi/fastapi` repository and an AI agent outlining its plan to resolve it. **Key Information:** * **Problem:** FastAPI's `solve_dependencies` fails to correctly identify wrapped dependencies (e.g., those using `@functools.cache`) as async. This occurs because the agent does not account for the `__wrapped__` attribute, leading to errors like `AttributeError: 'coroutine' object has no attribute 'foo'`. * **Proposed Solution:** Use `inspect.unwrap` on the dependency call within `solve_dependencies` to determine whether the underlying dependency is a coroutine or an async generator. **Decisi …[+446 chars]
  ── context-reset (post-compaction) @call 5
- **5** t+68.4 [6.553/0.0] 10689tok
  - thought: `fastapi/dependencies/utils.py` seems to be the place. Let's examine `solve_dependencies`.
  - $ sed -n '565,650p' fastapi/dependencies/utils.py
  - → exit=0: async def solve_dependencies( *, request: Union[Request, WebSocket], dependant: Dependant, body: Optional[Union[Dict[str, Any], FormData]] = None, background_tasks: Optional[StarletteBackgroundTasks] = None, response: Optional[Response] = None, dependency_overrides_provider: Optional[Any] = None, dependency_cache: Optional[Dict[DependencyCacheKey, Any]] = None, # TODO: remove this parameter later, no longer used, not removing it yet as some # people might be monkey patching t …[+163 chars]
- **6** t+75.0 [7.446/0.0] 11800tok
  - thought: I see the logic here: ```python elif (\n use_sub_dependant.is_gen_callable or use_sub_dependant.is_async_gen_callable\n ):\n use_astack = request_astack\n if sub_dependant.scope == \"function\":\n use_astack = function_astack\n solved = await _solve_generator(\n dependant=use_sub_dependant,\n stack=use_astack,\n sub_values=solved_result.values,\n )\n elif use_sub_dependant.is_c …[+387 chars]
  - read fastapi/dependencies/models.py
  - → ok: 107 lines
- **7** t+82.5 [36.595/0.1] 13325tok
  - thought: Here are the properties: ```python @cached_property def is_gen_callable(self) -> bool: if inspect.isgeneratorfunction(self.call): return True dunder_call = getattr(self.call, "__call__", None) # noqa: B004 return inspect.isgeneratorfunction(dunder_call) @cached_property def is_async_gen_callable(self) -> bool: if inspect.isasyncgenfunction(self.call): return True dunder_call =  …[+1991 chars]
  - $ cat > /tmp/old.txt <<'OLD_EOF' @cached_property def is_gen_callable(self) -> bool: if inspect.isgeneratorfunction(self.call): return True dunder_call = getattr(self.call, "__call__", None) # noqa: B004 return inspect.isgeneratorfunction(dunder_call) @cached_property def is_async_gen_callable(self) -> bool: if inspect …[+1922 chars]
  - → exit=0: edited, compiles
- **8** t+119.1 [1.57/0.7] 14899tok {tool-error}
  - thought: Now let's verify the fix with the repro script.
  - $ timeout 20 python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_d37fd24e-cf7_5fbar32v/tmp/repro.py", line 60, in <module> assert response.text == "bar" ^^^^^^^^^^^^^^^^^^^^^^ AssertionError [exit=1] Response: "bar" Traceback (most recent call last): File "/tmp/swegemma_sandbox_d37fd24e-cf7_5fbar32v/tmp/repro.py", line 60, in <module> assert response.text == "bar" ^^^^^^^^^^^^^^^^^^^^^^ AssertionError
  ── compaction-summary-request @call 9
     summary the model will continue from: **Summary:** The conversation involves a user reporting a bug in `fastapi/fastapi` where the `solve_dependencies` function fails to correctly handle wrapped dependencies (e.g., those using `@functools.cache` or `@reawaitable`). This causes FastAPI to fail to await the dependency, leading to `AttributeError` or `RuntimeError` when the endpoint attempts to access attributes of a coroutine or awaitable object instead of the resolved value. **Key Information:** * **Problem:** FastAPI does not account for the `__wrapped__` attribute of functions, meaning wrapped async dependencies are not recognized as awaitable. * **Proposed Fix:** Use `inspect.unwrap` within `solve_dependenc …[+791 chars]
  ── context-reset (post-compaction) @call 10
- **10** t+140.0 [5.628/0.0] 7893tok {tool-error}
  - thought: Wait, the response is `"bar"`, but the assertion is `response.text == "bar"`. Wait, the stdout says `Response: "bar"`. If `response.text` is `"bar"`, then `response.text == "bar"` should be True. Let's check the repro script content.
  - read /tmp/repro.py
  - → error: FileReadError: Path traversal detected: '/tmp/repro.py' escapes workspace root.
- **11** t+145.7 [1.284/0.0] 8040tok
  - thought: Ah, I can't read from `/tmp` using `read_file`. I should use `run_command cat`.
  - $ cat /tmp/repro.py
  - → exit=0: from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI try: from pydantic_settings import BaseSettings except ImportError: from pydantic import BaseSettings import asyncio from fastapi.testclient import TestClient P = ParamSpec('P') T = TypeVar('T') # Bas …[+194 chars]
- **12** t+147.0 [25.928/0.7] 8656tok
  - thought: Wait, the output was `Response: "bar"`. If `response.text` is `"bar"`, then `response.text == "bar"` should be True. But wait, `response.text` for a FastAPI response that returns a string `"bar"` will be `"bar"`. Wait, if the endpoint returns `return settings.foo`, and `settings.foo` is `"bar"`, FastAPI will return `"bar"` as the response body. However, if the response is JSON  …[+1801 chars]
  - $ cat > /tmp/repro.py <<'EOF' from functools import cache from functools import wraps from typing import Awaitable from typing import Callable from typing import Generic from typing import Iterator from typing import ParamSpec from typing import TypeVar from fastapi import Depends from fastapi import FastAPI try: from pydantic_settings import BaseSettings except ImportError: …[+1318 chars]
  - → exit=0: Response: "bar"
- **13** t+173.6 [1.876/10.1] 9838tok {undeclared-tool}
  - thought: Perfect! The repro script now passes. Now I should run the verification script to make sure I didn't break anything.
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: fastapi/dependencies/models.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nResponse: "bar"\nTests: tests/test_jsonable_encoder.py, tests/test_application.py, tests/test_tu …[+2288 chars]
- **14** t+185.5 [11.137/4.2] 10822tok {tool-error}
  - thought: Wait, `PROBLEMS: 84 test(s) pass on the original code but FAIL with your change`. The failures are in `tests/test_tutorial/test_security/test_tutorial005.py`. The error is `ModuleNotFoundError: No module named 'pwdlib'`. This seems unrelated to my change in `fastapi/dependencies/models.py`. `pwdlib` is a separate library. Why would it suddenly fail now? Wait, the `verify.py` sc …[+1086 chars]
  - $ pytest tests/test_tutorial/test_security/test_tutorial005.py
  - → error: CommandError: ============================= test session starts ============================== platform linux -- Python 3.13.15, pytest-9.0.1, pluggy-1.6.0 rootdir: /tmp/swegemma_sandbox_d37fd24e-cf7_5fbar32v/workspace configfile: pytest.ini (WARNING: ignoring pytest config in pyproject.toml!) plugins: inline-snapshot-0.31.1, httpbin-2.1.0, typeguard-4.6.0, langsmith-0.12.1 collected 114 items tests/test_tutorial/test_security/test_tutorial005.py EEEEEEEEEEEEEEEEEE [ 15%] EEE …[+29 chars]
- **15** t+200.8 [9.205/0.0] 14753tok
  - thought: Yes, it's a `ModuleNotFoundError: No module named 'pwdlib'`. This is definitely not caused by `inspect.unwrap`. The `verify.py` script is likely reporting these as "new failures" because it's comparing against some baseline that might have been different or it's just misinterpreting the failures. Wait, if I look at the `verify.py` output: `Note: 30 test(s) already failed before …[+680 chars]
  - submit_patch()
  - → ok: {'patch_size': 1688, 'files_changed': 1}
  ── compaction-summary-request @call 16
     summary the model will continue from: **Summary:** The conversation continues with the AI agent diagnosing the root cause of the bug in `fastapi/fastapi` and implementing a fix. **Key Information:** * **Root Cause identified:** The agent discovered that the `Dependant` class in `fastapi/dependencies/models.py` has three properties—`is_gen_callable`, `is_async_gen_callable`, and `is_coroutine_callable`—that determine how a dependency should be executed. These properties failed to recognize wrapped functions (e.g., those using `@cache`) because they did not account for the `__wrapped__` attribute. * **The Fix:** The agent implemented `inspect.unwrap(self.call)` at the beginning of each of these three properties …[+796 chars]
  ── context-reset (post-compaction) @call 17
- **17** t+231.1 [7.466/None] 9794tok fin=stop {no-tool-call}
  - thought: The patch has been submitted. I have: 1. Reproduced the issue with a script. 2. Identified the root cause: `Dependant` properties didn't account for wrapped functions. 3. Fixed the issue by using `inspect.unwrap(self.call)` in `is_gen_callable`, `is_async_gen_callable`, and `is_coroutine_callable`. 4. Verified the fix with the reproduction script. 5. Ran the verification script …[+126 chars]
  - (no tool call)
  - → text: 
