# fastapi_14458 — FAILED · eval-env-broken (starlette>=1 in sandbox (fastapi tests need <1))

- repo `fastapi/fastapi` · end `submitted`
- labels: eval-env-broken (starlette>=1 in sandbox (fastapi tests need <1)), agent-hit-env-error x2
- budget: tool calls counted 15 / emitted 17 (malformed 0) · LLM calls 18 · wall 79.6s (LLM 67.2s, tools 3.1s)
- context: max prompt 11331 tok · max completion 646 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 5 · edits 3/3 ok · tests run 1 (1 after last edit) · max identical streak 2
- visible reasoning in 1/18 responses · agent tool results with env errors: 2
- command mix: search=5, edit_file=3, read_file=2, write-scratch=2, run-script=1, compile=1, test=1, get_status=1, submit_patch=1
- files: gold ['fastapi/dependencies/models.py'] (+6/-1) · agent ['fastapi/dependencies/models.py'] (+6/-0)
  - `fastapi/dependencies/models.py`: first seen call 0, read 1, edited 5, in patch True
- hidden tests: {'error': 1} · target tests (added by test_patch): 0 · failed target 1 · failed other 0 · signals ['collection-error']
- ⚠ eval-environment errors in hidden tests: ['starlette>=1 in sandbox (fastapi tests need <1)'] missing modules [] — the verdict may not reflect the patch
  - FAILED `tests/test_dependency_class.py` (target)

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
index af168a17..09719904 100644
--- a/fastapi/dependencies/models.py
+++ b/fastapi/dependencies/models.py
@@ -106,6 +106,8 @@ class Dependant:
     def is_gen_callable(self) -> bool:
         if self.call is None:
             return False  # pragma: no cover
+        if inspect.isclass(self.call):
+            return False
         if inspect.isgeneratorfunction(
             _impartial(self.call)
         ) or inspect.isgeneratorfunction(_unwrapped_call(self.call)):
@@ -130,6 +132,8 @@ class Dependant:
     def is_async_gen_callable(self) -> bool:
         if self.call is None:
             return False  # pragma: no cover
+        if inspect.isclass(self.call):
+            return False
         if inspect.isasyncgenfunction(
             _impartial(self.call)
         ) or inspect.isasyncgenfunction(_unwrapped_call(self.call)):
@@ -154,6 +158,8 @@ class Dependant:
     def is_coroutine_callable(self) -> bool:
         if self.call is None:
             return False  # pragma: no cover
+        if inspect.isclass(self.call):
+            return False
         if inspect.isroutine(_impartial(self.call)) and iscoroutinefunction(
             _impartial(self.call)
         ):

```
## Hidden-test failure excerpt
```text
E   TypeError: Router.__init__() got an unexpected keyword argument 'on_startup'
ERROR tests/test_dependency_class.py - TypeError: Router.__init__() got an un...
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [3.087/0.0] 5031tok
  - $ grep -rnE "is_coroutine_callable|is_async_gen_callable|is_gen_callable" --include=*.py .
  - → exit=0: ./fastapi/dependencies/utils.py:290: (dependant.is_gen_callable or dependant.is_async_gen_callable) ./fastapi/dependencies/utils.py:571: if dependant.is_async_gen_callable: ./fastapi/dependencies/utils.py:573: elif dependant.is_gen_callable: ./fastapi/dependencies/utils.py:656: use_sub_dependant.is_gen_callable or use_sub_dependant.is_async_gen_callable ./fastapi/dependencies/utils.py:666: elif use_sub_dependant.is_coroutine_callable: ./fastapi/dependencies/models.py:106: def …[+166 chars]
- **1** t+3.1 [1.105/0.0] 5427tok
  - read fastapi/dependencies/models.py L100-160
  - → ok: 61 lines
- **2** t+4.2 [1.365/0.0] 6313tok
  - read fastapi/dependencies/models.py L161-188
  - → ok: 28 lines
- **3** t+5.6 [8.605/0.6] 6785tok {env-error, tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import asyncio import inspect from fastapi import FastAPI, Depends from fastapi.dependencies.models import Dependant app = FastAPI() class MyDependency: async def __call__(self): return "hello" # This is a class, not an instance. # Its __call__ is a coroutine function. # The issue is that FastAPI might treat the class itself as a corou …[+844 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_e6cb0b52-036_1kais2zv/tmp/repro.py", line 6, in <module> app = FastAPI() File "/tmp/swegemma_sandbox_e6cb0b52-036_1kais2zv/workspace/fastapi/applications.py", line 932, in __init__ ] = webhooks or routing.APIRouter() ~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_e6cb0b52-036_1kais2zv/workspace/fastapi/routing.py", line 915, in __init__ super().__init__( ~~~~~~~~~~~~~~~~^ routes=routes, ^^^^^^^^^^^^ …[+28 chars]
- **4** t+14.8 [5.856/0.5] 7759tok
  - $ cat > /tmp/repro.py <<'EOF' import asyncio import inspect from fastapi.dependencies.models import Dependant class MyDependency: async def __call__(self): return "hello" dependant = Dependant(call=MyDependency) print(f"is_coroutine_callable: {dependant.is_coroutine_callable}") class MyGenDependency: def __call__(self): yield "hello" dependant_gen = De …[+333 chars]
  - → exit=0: is_coroutine_callable: True is_gen_callable: True is_async_gen_callable: True
- **5** t+21.2 [14.254/0.0] 8066tok
  - edit fastapi/dependencies/models.py old=23L/1036c new=25L/1100c
  - → ok: occurrences=1 strategy=exact
  - ⟳ identical call and result repeated 1 more time(s): calls 6–6
- **7** t+50.5 [4.883/0.0] 9740tok
  - edit fastapi/dependencies/models.py old=8L/286c new=10L/350c
  - → ok: occurrences=1 strategy=exact
- **8** t+55.4 [0.696/0.5] 10142tok
  - $ python3 /tmp/repro.py
  - → exit=0: is_coroutine_callable: False is_gen_callable: False is_async_gen_callable: False
- **9** t+56.6 [0.72/0.1] 10234tok
  - $ python -m py_compile fastapi/dependencies/models.py
  - → exit=0: 
- **10** t+57.4 [0.866/0.0] 10302tok
  - $ grep -rln "is_coroutine_callable" tests | head -n 20
  - → exit=0: 
- **11** t+58.3 [0.857/0.0] 10377tok
  - $ grep -rln "is_gen_callable" tests | head -n 20
  - → exit=0: 
- **12** t+59.1 [0.768/0.0] 10451tok
  - $ grep -rln "Dependant" tests | head -n 20
  - → exit=0: 
- **13** t+59.9 [0.563/0.0] 10522tok
  - $ find tests -name "*dependencies*"
  - → exit=0: tests/test_tutorial/test_dependencies tests/test_tutorial/test_testing_dependencies tests/test_ws_dependencies.py
- **14** t+60.5 [1.053/1.4] 10619tok {env-error, tool-error}
  - $ timeout 100 python -m pytest tests/test_tutorial/test_dependencies -x -q -p no:cacheprovider
  - → error: CommandError: [2026-09-27 11:05:47,851] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json. [exit=1] ==================================== ERRORS ==================================== __ ERROR collecting tests/test_tutorial/test_dependencies/test_tutorial001.py __ ImportError while importing test module '/tmp/swegemma_sandbox_e6cb0b52-036_1kais2zv/workspace/tests/test_tutorial/test_dependencies/test_tutori …[+28 chars]
- **15** t+62.9 [0.525/0.0] 11115tok
  - get_status()
  - → ok: {'tool_calls_used': 15, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 25, 'max_tool_calls': 40, 'time_seconds_remaining': 296.51976305300013, 'max_time_minutes': 6, 'agent_elapsed_seconds': 63.480238094000015, 'max_turns': 60, 'command_timeout_seconds': 120}
- **16** t+63.5 [0.394/0.0] 11280tok
  - submit_patch()
  - → ok: {'patch_size': 1272, 'files_changed': 1}
- **17** t+63.9 [6.604/None] 11331tok fin=stop {no-tool-call}
  - thought: The issue was that FastAPI mistakenly treated classes with a `__call__` method as coroutine or generator callables when used as dependencies. This happened because the `is_gen_callable`, `is_async_gen_callable`, and `is_coroutine_callable` properties in `Dependant` were inspecting the `__call__` method of the provided callable without first checking if the callable itself was a …[+731 chars]
  - (no tool call)
  - → text: 
