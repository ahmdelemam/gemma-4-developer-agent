# fastapi_14458 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, compacted x1, undeclared-tool-call
- budget: tool calls counted 18 / emitted 19 (malformed 0) · LLM calls 21 · wall 261.4s (LLM 226.1s, tools 9.6s)
- context: max prompt 14589 tok · max completion 2278 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 11 · edits 3/4 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 1 · scratch scripts written before the first edit 4
- compaction summaries built from agent history: 1/1
- thinking: 18/21 model calls carried thoughts · 9347 completion tokens on those calls
- visible reasoning in 18/20 responses · agent tool results with env errors: 0
- command mix: write-scratch=4, run-script=4, edit=4, read_file=2, view=2, run_skill_script=1, test=1, submit_patch=1
- files: gold ['fastapi/dependencies/models.py'] (+6/-1) · agent ['fastapi/dependencies/models.py'] (+6/-0)
  - `fastapi/dependencies/models.py`: first seen call 1, read 1, edited 14, in patch True
- hidden tests: {'passed': 12} · target tests (added by test_patch): 0 · failed target 0 · failed other 0

## Issue
```text
🐛 Fix using class (not instance) dependency that has `__call__` method

As reported in https://github.com/fastapi/fastapi/discussions/14452, FastAPI 0.123.6 introduced a regression - if we use class (not instance) as dependency and this class has `__call__` method that is coroutine or generator, it is mistakenly treated as coroutine\generator (actually class is not coroutine\generator, instance of this class is).


So, to fix this we need to check if the callable is class before inspecting its `dunder_call` in `is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable`.
```
## Gold patch
```diff
--- a/fastapi/dependencies/models.py
+++ b/fastapi/dependencies/models.py
@@ -110,6 +110,8 @@ def is_gen_callable(self) -> bool:
             _impartial(self.call)
         ) or inspect.isgeneratorfunction(_unwrapped_call(self.call)):
             return True
+        if inspect.isclass(_unwrapped_call(self.call)):
+            return False
         dunder_call = getattr(_impartial(self.call), "__call__", None)  # noqa: B004
         if dunder_call is None:
             return False  # pragma: no cover
@@ -134,6 +136,8 @@ def is_async_gen_callable(self) -> bool:
             _impartial(self.call)
         ) or inspect.isasyncgenfunction(_unwrapped_call(self.call)):
             return True
+        if inspect.isclass(_unwrapped_call(self.call)):
+            return False
         dunder_call = getattr(_impartial(self.call), "__call__", None)  # noqa: B004
         if dunder_call is None:
             return False  # pragma: no cover
@@ -162,6 +166,8 @@ def is_coroutine_callable(self) -> bool:
             _unwrapped_call(self.call)
         ):
             return True
+        if inspect.isclass(_unwrapped_call(self.call)):
+            return False
         dunder_call = getattr(_impartial(self.call), "__call__", None)  # noqa: B004
         if dunder_call is None:
             return False  # pragma: no cover
@@ -176,7 +182,6 @@ def is_coroutine_callable(self) -> bool:
             _impartial(dunder_unwrapped_call)
         ) or iscoroutinefunction(_unwrapped_call(dunder_unwrapped_call)):
             return True
-        # if inspect.isclass(self.call): False, covered by default return
         return False
 
     @cached_property
```
## Hidden-test expectations (added test_patch lines that pin exact behavior)
```text
(none matched; see `task --full`)
```
## Agent patch
```diff
diff --git a/fastapi/dependencies/models.py b/fastapi/dependencies/models.py
index af168a17..287e1b90 100644
--- a/fastapi/dependencies/models.py
+++ b/fastapi/dependencies/models.py
@@ -110,6 +110,8 @@ class Dependant:
             _impartial(self.call)
         ) or inspect.isgeneratorfunction(_unwrapped_call(self.call)):
             return True
+        if inspect.isclass(_unwrapped_call(self.call)):
+            return False
         dunder_call = getattr(_impartial(self.call), "__call__", None)  # noqa: B004
         if dunder_call is None:
             return False  # pragma: no cover
@@ -134,6 +136,8 @@ class Dependant:
             _impartial(self.call)
         ) or inspect.isasyncgenfunction(_unwrapped_call(self.call)):
             return True
+        if inspect.isclass(_unwrapped_call(self.call)):
+            return False
         dunder_call = getattr(_impartial(self.call), "__call__", None)  # noqa: B004
         if dunder_call is None:
             return False  # pragma: no cover
@@ -162,6 +166,8 @@ class Dependant:
             _unwrapped_call(self.call)
         ):
             return True
+        if inspect.isclass(_unwrapped_call(self.call)):
+            return False
         dunder_call = getattr(_impartial(self.call), "__call__", None)  # noqa: B004
         if dunder_call is None:
             return False  # pragma: no cover

```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [4.273/0.7] 6399tok {undeclared-tool}
  - run_skill_script({"args": ["is_coroutine_callable", "is_async_gen_callable", "is_gen_callable"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 53 source files, 433 test files (paths relative to the repo root); terms: callable, coroutine, gen, is_async_gen_callable, is_coroutine_callable, is_gen_callable\nSource …[+1942 chars]
- **1** t+5.0 [1.404/0.0] 7280tok
  - read fastapi/dependencies/models.py L100-170
  - → ok: 71 lines
- **2** t+6.4 [14.706/1.2] 8286tok {tool-error}
  - thought: The issue is that when a class is used as a dependency and it has a `__call__` method that is a coroutine or generator, it is mistakenly treated as such. In `fastapi/dependencies/models.py`, the methods `is_gen_callable`, `is_async_gen_callable`, and `is_coroutine_callable` check for `__call__` on the callable. If `self.call` is a class, `getattr(self.call, "__call__", None)` w …[+252 chars]
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient from fastapi.dependencies.models import Dependant app = FastAPI() class MyDependency: async def __call__(self): return "hello" @app.get("/") async def root(dep=Depends(MyDependency)): return dep client = TestClient(app) def test_dependen …[+1241 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_3d2f9c9e-7f2_1p_exhtr/tmp/repro.py", line 44, in <module> test_dependency_class_call() ~~~~~~~~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_3d2f9c9e-7f2_1p_exhtr/tmp/repro.py", line 26, in test_dependency_class_call dependant = route.dependant_key # This is not quite right, let's check how to get the dependant ^^^^^^^^^^^^^^^^^^^ AttributeError: 'Route' object has no attribute 'dependant_key' [ex …[+28 chars]
- **3** t+22.4 [10.987/0.5] 9341tok
  - thought: The reproduction script failed because I tried to access `route.dependant_key` which doesn't exist. Let's try to reproduce the issue by directly using `Dependant` and checking its properties.
  - $ cat > /tmp/repro.py <<'EOF' import asyncio import inspect from fastapi.dependencies.models import Dependant class MyDependency: async def __call__(self): return "hello" def test_is_coroutine_callable(): # Create a Dependant object. # In FastAPI, Dependant is created when Depends() is used. # We can simulate this by creating a Dependant object manually …[+1171 chars]
  - → exit=0: 
- **4** t+33.9 [1.642/0.0] 9840tok
  - thought: I need to see the definition of `Dependant` in `fastapi/dependencies/models.py`.
  - $ sed -n '1,100p' fastapi/dependencies/models.py
  - → exit=0: import inspect import sys from dataclasses import dataclass, field from functools import cached_property, partial from typing import Any, Callable, List, Optional, Union from fastapi._compat import ModelField from fastapi.security.base import SecurityBase from fastapi.types import DependencyCacheKey from typing_extensions import Literal if sys.version_info >= (3, 13): # pragma: no cover from inspect import iscoroutinefunction else: # pragma: no cover from asyncio import iscor …[+184 chars]
- **5** t+35.5 [11.379/0.5] 10968tok {tool-error}
  - thought: Now I can create a proper reproduction script. I'll check `is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable` for a class that has the corresponding `__call__` method.
  - $ cat > /tmp/repro.py <<'EOF' import asyncio import inspect from fastapi.dependencies.models import Dependant class CoroutineCall: async def __call__(self): return "hello" class AsyncGenCall: async def __call__(self): yield "hello" class GenCall: def __call__(self): yield "hello" def test_repro(): # Test coroutine dep_coro = Dependa …[+912 chars]
  - → error: CommandError: CoroutineCall is_coroutine_callable: True Assertion failed: CoroutineCall should NOT be treated as coroutine callable [exit=1] CoroutineCall is_coroutine_callable: True Assertion failed: CoroutineCall should NOT be treated as coroutine callable
- **6** t+47.4 [23.2/0.1] 11546tok {tool-error}
  - thought: The reproduction script failed as expected. `CoroutineCall` was treated as a coroutine callable because it has a `__call__` method that is a coroutine function. Now I need to fix it in `fastapi/dependencies/models.py`. The fix is to check if `self.call` is a class before inspecting its `__call__` method. Let's look at the code again. ```python @cached_property def is_gen_callab …[+2480 chars]
  - $ python3 -c "import inspect; class A: pass; print(inspect.isroutine(A))"
  - → error: CommandError: File "<string>", line 1 import inspect; class A: pass; print(inspect.isroutine(A)) ^^^^^ SyntaxError: invalid syntax [exit=1] File "<string>", line 1 import inspect; class A: pass; print(inspect.isroutine(A)) ^^^^^ SyntaxError: invalid syntax
- **7** t+70.7 [1.554/0.1] 12680tok
  - thought: Ah, I cannot use semicolons like that for class definition.
  - $ python3 -c " import inspect class A: pass print(inspect.isroutine(A)) "
  - → exit=0: False
- **8** t+72.3 [40.549/0.1] 12777tok
  - thought: Correct. So in `is_coroutine_callable`, the first two `if` blocks will be skipped if `self.call` is a class. Then it reaches `dunder_call = getattr(_impartial(self.call), "__call__", None)`. Since `self.call` is a class, `getattr(self.call, "__call__", None)` will return the `__call__` method of the class. If that `__call__` method is a coroutine function, `iscoroutinefunction` …[+4130 chars]
  - $ cat > /tmp/test_isclass.py <<'EOF' import inspect from functools import partial class A: def __call__(self): yield 1 def wrapper(func): def wrapped(*args, **kwargs): return func(*args, **kwargs) return wrapped # Case 1: Just the class print(f"Class: {inspect.isclass(A)}") # Case 2: Partial of the class p = partial(A) print(f"Partial Class: {inspect.iscla …[+389 chars]
  - → exit=0: Class: True Partial Class: False Partial Class unwrapped: False Wrapped Class: False Wrapped Class unwrapped: False
- **9** t+113.0 [13.713/0.1] 14589tok
  - thought: Wait, `inspect.unwrap` only works if the decorator uses `functools.wraps`. In FastAPI, `_impartial` is used to remove `partial`. If `self.call` is a class, `_impartial(self.call)` is the class. If `self.call` is a `partial(Class)`, `_impartial(self.call)` is the class. So `if inspect.isclass(_impartial(self.call)): return False` should cover most cases. What about `_unwrapped_c …[+950 chars]
  - $ python3 -c " import functools import inspect class A: def __call__(self): yield 1 def decorator(cls): @functools.wraps(cls) def wrapper(*args, **kwargs): return cls(*args, **kwargs) return wrapper B = decorator(A) print(f'B is class: {inspect.isclass(B)}') print(f'B unwrapped is class: {inspect.isclass(inspect.unwrap(B))}') "
  - → exit=0: B is class: False B unwrapped is class: True
  ── compaction-summary-request @call 10
     summary the model will continue from: The conversation centers on fixing a regression in `fastapi` (introduced in version 0.123.6) where a class used as a dependency is incorrectly identified as a coroutine or generator if that class defines a `__call__` method that is a coroutine or generator. **Key Information & Progress:** * **Root Cause:** In `fastapi/dependencies/models.py`, the properties `is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable` inspect the `__call__` method of the provided callable. If the callable is a class, it mistakenly treats the class's `__call__` implementation as the behavior of the dependency itself, rather than recognizing that the class must be instantiated fir …[+615 chars]
  ── context-reset (post-compaction) @call 11
- **11** t+141.7 [52.557/0.1] 6389tok {tool-error}
  - thought: Okay, so `_unwrapped_call(self.call)` can be a class even if `_impartial(self.call)` is not. So we should check both, or just check `_unwrapped_call(self.call)`. Wait, if `_unwrapped_call(self.call)` is a class, then `inspect.isclass(_unwrapped_call(self.call))` is True. If we put `if inspect.isclass(_unwrapped_call(self.call)): return False` before checking `dunder_call`, it s …[+5952 chars]
  - $ cat > /tmp/old.txt <<'OLD_EOF' if inspect.iscoroutinefunction( _impartial(self.call) ) or inspect.iscoroutinefunction(_unwrapped_call(self.call)): return True dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if inspect.iscoroutinefunction( _impa …[+674 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly
- **12** t+194.3 [1.508/0.0] 8812tok
  - thought: Ah, I might have missed some whitespace or something. Let me read the file again.
  - read fastapi/dependencies/models.py L100-
  - → ok: 89 lines
- **13** t+195.9 [6.517/0.0] 10046tok
  - thought: Ah, `is_coroutine_callable` is implemented differently! ```python @cached_property def is_coroutine_callable(self) -> bool: if self.call is None: return False # pragma: no cover if inspect.isroutine(_impartial(self.call)) and iscoroutinefunction( _impartial(self.call) ): return True if inspect.isroutine(_unwrapped_call(self.call)) and iscoroutinefunction( _unwrapped_call(self.c …[+303 chars]
  - $ head -n 50 fastapi/dependencies/models.py
  - → exit=0: import inspect import sys from dataclasses import dataclass, field from functools import cached_property, partial from typing import Any, Callable, List, Optional, Union from fastapi._compat import ModelField from fastapi.security.base import SecurityBase from fastapi.types import DependencyCacheKey from typing_extensions import Literal if sys.version_info >= (3, 13): # pragma: no cover from inspect import iscoroutinefunction else: # pragma: no cover from asyncio import iscor …[+184 chars]
- **14** t+202.4 [20.651/0.1] 10893tok
  - thought: Yes, `iscoroutinefunction` is imported from `inspect` or `asyncio`. Now I can fix all three. For `is_gen_callable`: ```python if inspect.isgeneratorfunction( _impartial(self.call) ) or inspect.isgeneratorfunction(_unwrapped_call(self.call)): return True if inspect.isclass(_unwrapped_call(self.call)): return False dunder_call = getattr(_impartial(self.call), "__call__", None) #  …[+1099 chars]
  - $ cat > /tmp/old.txt <<'OLD_EOF' if inspect.isgeneratorfunction( _impartial(self.call) ) or inspect.isgeneratorfunction(_unwrapped_call(self.call)): return True dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if inspect.isgeneratorfunction( _impa …[+674 chars]
  - → exit=0: edited, compiles
- **15** t+223.1 [8.887/0.1] 11820tok
  - thought: Now `is_async_gen_callable`.
  - $ cat > /tmp/old.txt <<'OLD_EOF' if inspect.isasyncgenfunction( _impartial(self.call) ) or inspect.isasyncgenfunction(_unwrapped_call(self.call)): return True dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if inspect.isasyncgenfunction( _imparti …[+670 chars]
  - → exit=0: edited, compiles
- **16** t+232.1 [8.794/0.1] 12236tok
  - thought: Now `is_coroutine_callable`.
  - $ cat > /tmp/old.txt <<'OLD_EOF' if inspect.isroutine(_unwrapped_call(self.call)) and iscoroutinefunction( _unwrapped_call(self.call) ): return True dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if inspect.isroutine(_unwrapped_call(self.call)) and iscorout …[+650 chars]
  - → exit=0: edited, compiles
- **17** t+241.0 [1.258/0.5] 12647tok
  - thought: Now let's verify with the repro script.
  - $ timeout 20 python /tmp/repro.py
  - → exit=0: CoroutineCall is_coroutine_callable: False AsyncGenCall is_async_gen_callable: False GenCall is_gen_callable: False All tests passed!
- **18** t+242.8 [1.435/5.4] 12765tok {undeclared-tool}
  - thought: The repro script passed! Now I will run the verify script.
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: fastapi/dependencies/models.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nCoroutineCall is_coroutine_callable: False\nAsyncGenCall is_async_gen_callable: False\nGenCall i …[+337 chars]
- **19** t+249.6 [0.841/0.0] 13037tok
  - thought: Everything looks good. I'll submit the patch.
  - submit_patch()
  - → ok: {'patch_size': 1376, 'files_changed': 1}
- **20** t+250.4 [0.279/None] 13099tok fin=stop {no-tool-call}
  - thought: Done.
  - (no tool call)
  - → text: 
