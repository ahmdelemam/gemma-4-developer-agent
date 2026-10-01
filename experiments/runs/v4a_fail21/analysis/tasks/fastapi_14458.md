# fastapi_14458 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, no-tests-after-last-edit
- budget: tool calls counted 14 / emitted 16 (malformed 0) · LLM calls 17 · wall 85.2s (LLM 72.6s, tools 2.1s)
- context: max prompt 12596 tok · max completion 613 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 6 · edits 3/3 ok · tests run 0 (0 after last edit) · max identical streak 1
- near-duplicate consecutive calls 5 · scratch scripts written before the first edit 1
- visible reasoning in 1/17 responses · agent tool results with env errors: 0
- command mix: search=4, read_file=4, edit=3, write-scratch=1, run-script=1, compile=1, get_status=1, submit_patch=1
- files: gold ['fastapi/dependencies/models.py'] (+6/-1) · agent ['fastapi/dependencies/models.py'] (+6/-6)
  - `fastapi/dependencies/models.py`: first seen call 0, read 1, edited 6, in patch True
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
index af168a17..625fb24c 100644
--- a/fastapi/dependencies/models.py
+++ b/fastapi/dependencies/models.py
@@ -111,14 +111,14 @@ class Dependant:
         ) or inspect.isgeneratorfunction(_unwrapped_call(self.call)):
             return True
         dunder_call = getattr(_impartial(self.call), "__call__", None)  # noqa: B004
-        if dunder_call is None:
+        if dunder_call is None or inspect.isclass(_impartial(self.call)):
             return False  # pragma: no cover
         if inspect.isgeneratorfunction(
             _impartial(dunder_call)
         ) or inspect.isgeneratorfunction(_unwrapped_call(dunder_call)):
             return True
         dunder_unwrapped_call = getattr(_unwrapped_call(self.call), "__call__", None)  # noqa: B004
-        if dunder_unwrapped_call is None:
+        if dunder_unwrapped_call is None or inspect.isclass(_unwrapped_call(self.call)):
             return False  # pragma: no cover
         if inspect.isgeneratorfunction(
             _impartial(dunder_unwrapped_call)
@@ -135,14 +135,14 @@ class Dependant:
         ) or inspect.isasyncgenfunction(_unwrapped_call(self.call)):
             return True
         dunder_call = getattr(_impartial(self.call), "__call__", None)  # noqa: B004
-        if dunder_call is None:
+        if dunder_call is None or inspect.isclass(_impartial(self.call)):
             return False  # pragma: no cover
         if inspect.isasyncgenfunction(
             _impartial(dunder_call)
         ) or inspect.isasyncgenfunction(_unwrapped_call(dunder_call)):
             return True
         dunder_unwrapped_call = getattr(_unwrapped_call(self.call), "__call__", None)  # noqa: B004
-        if dunder_unwrapped_call is None:
+        if dunder_unwrapped_call is None or inspect.isclass(_unwrapped_call(self.call)):
             return False  # pragma: no cover
         if inspect.isasyncgenfunction(
             _impartial(dunder_unwrapped_call)
@@ -163,14 +163,14 @@ class Dependant:
         ):
             return True
         dunder_call = getattr(_impartial(self.call), "__call__", None)  # noqa: B004
-        if dunder_call is None:
+        if dunder_call is None or inspect.isclass(_impartial(self.call)):
             return False  # pragma: no cover
         if iscoroutinefunction(_impartial(dunder_call)) or iscoroutinefunction(
             _unwrapped_call(dunder_call)
         ):
             return True
         dunder_unwrapped_call = getattr(_unwrapped_call(self.call), "__call__", None)  # noqa: B004
-        if dunder_unwrapped_call is None:
+        if dunder_unwrapped_call is None or inspect.isclass(_unwrapped_call(self.call)):
             return False  # pragma: no cover
         if iscoroutinefunction(
             _impartial(dunder_unwrapped_call)

```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [2.911/0.2] 5300tok
  - $ grep -rn "is_coroutine_callable" . | head -20
  - → exit=0: ./fastapi/dependencies/utils.py:666: elif use_sub_dependant.is_coroutine_callable: ./fastapi/dependencies/models.py:154: def is_coroutine_callable(self) -> bool: ./fastapi/routing.py:305: is_coroutine = dependant.is_coroutine_callable
- **1** t+3.1 [0.831/0.0] 5456tok
  - read fastapi/dependencies/models.py L150-
  - → ok: 39 lines
- **2** t+3.9 [1.196/0.0] 6015tok
  - read fastapi/dependencies/models.py L160-200
  - → ok: 29 lines
- **3** t+5.1 [0.964/0.0] 6492tok
  - read fastapi/dependencies/models.py L1-
  - → ok: 150 lines TRUNCATED
- **4** t+6.1 [13.071/1.0] 8315tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.dependencies.models import Dependant app = FastAPI() class AsyncCallDep: async def __call__(self): return "hello" class GenCallDep: def __call__(self): yield "hello" class AsyncGenCallDep: async def __call__(self): yield "hello" # The issue is th …[+1392 chars]
  - → error: CommandError: AsyncCallDep class is_coroutine_callable: True GenCallDep class is_gen_callable: True AsyncGenCallDep class is_async_gen_callable: True Assertion failed: AsyncCallDep class should not be is_coroutine_callable [exit=1] AsyncCallDep class is_coroutine_callable: True GenCallDep class is_gen_callable: True AsyncGenCallDep class is_async_gen_callable: True Assertion failed: AsyncCallDep class should not be is_coroutine_callable
- **5** t+20.2 [1.372/0.0] 9038tok
  - read fastapi/dependencies/models.py L120-188
  - → ok: 69 lines
- **6** t+21.5 [14.383/0.1] 10035tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 if dunder_call is None: return False # pragma: no cover if inspect.isgeneratorfunction( _impartial(dunder_call) ) or inspect.isgeneratorfunction(_unwrapped_call(dunder_call)): return True dunder_ …[+1538 chars]
  - → exit=0: edited
- **7** t+36.0 [14.429/0.1] 10684tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 if dunder_call is None: return False # pragma: no cover if inspect.isasyncgenfunction( _impartial(dunder_call) ) or inspect.isasyncgenfunction(_unwrapped_call(dunder_call)): return True dunder_un …[+1530 chars]
  - → exit=0: edited
- **8** t+50.5 [13.772/0.1] 11341tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 if dunder_call is None: return False # pragma: no cover if iscoroutinefunction(_impartial(dunder_call)) or iscoroutinefunction( _unwrapped_call(dunder_call) ): return True dunder_unwrapped_call = …[+1474 chars]
  - → exit=0: edited
- **9** t+64.4 [0.603/0.5] 11982tok
  - $ python3 /tmp/repro.py
  - → exit=0: AsyncCallDep class is_coroutine_callable: False GenCallDep class is_gen_callable: False AsyncGenCallDep class is_async_gen_callable: False All tests passed!
- **10** t+65.5 [0.726/0.1] 12095tok
  - $ python -m py_compile fastapi/dependencies/models.py
  - → exit=0: 
- **11** t+66.3 [0.847/0.0] 12163tok
  - $ grep -rln "is_coroutine_callable" tests | head -20
  - → exit=0: 
- **12** t+67.2 [0.816/0.0] 12236tok
  - $ grep -rln "is_gen_callable" tests | head -20
  - → exit=0: 
- **13** t+68.0 [0.854/0.0] 12308tok
  - $ grep -rln "is_async_gen_callable" tests | head -20
  - → exit=0: 
- **14** t+68.9 [0.304/0.0] 12382tok
  - get_status()
  - → ok: {'tool_calls_used': 14, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 26, 'max_tool_calls': 40, 'time_seconds_remaining': 290.8183390549998, 'max_time_minutes': 6, 'agent_elapsed_seconds': 69.18166191800037, 'max_turns': 60, 'command_timeout_seconds': 120}
- **15** t+69.2 [0.359/0.0] 12545tok
  - submit_patch()
  - → ok: {'patch_size': 2853, 'files_changed': 1}
- **16** t+69.6 [5.187/None] 12596tok fin=stop {no-tool-call}
  - thought: The issue was that FastAPI mistakenly treated classes as coroutines or generators if they had a `__call__` method that was a coroutine or generator. This happened because the `is_coroutine_callable`, `is_gen_callable`, and `is_async_gen_callable` properties in `Dependant` were inspecting the `__call__` method without first verifying if the callable itself was a class. I have fi …[+491 chars]
  - (no tool call)
  - → text: 
