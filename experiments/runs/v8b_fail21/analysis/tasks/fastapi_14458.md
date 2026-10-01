# fastapi_14458 — FAILED · budget-exhausted-before-edit (time-limit)

- repo `fastapi/fastapi` · end `time-limit` · error: Agent exceeded session timeout (6 min)
- labels: budget-exhausted-before-edit (time-limit), compacted x1, undeclared-tool-call
- budget: tool calls counted 6 / emitted 6 (malformed 0) · LLM calls 7 · wall 363.8s (LLM 30.0s, tools 3.3s)
- context: max prompt 17423 tok · max completion 330 · compactions 1 · nudges 0 · no-tool turns 0 · length stops 0
- work: first edit at call None · edits 0/0 ok · tests run 0 (0 after last edit) · max identical streak 1
- near-duplicate consecutive calls 2 · scratch scripts written before the first edit 3
- compaction summaries built from agent history: 0/1
- ⚠ stall: 329.5s of wall time after the last trace event (beyond grading): hung or runaway model call
- visible reasoning in 0/6 responses · agent tool results with env errors: 0
- command mix: write-scratch=3, read_file=2, run_skill_script=1
- files: gold ['fastapi/dependencies/models.py'] (+6/-1) · agent [] (+0/-0)
  - `fastapi/dependencies/models.py`: first seen call 1, read 1, edited None, in patch False
- hidden tests: no summary · target tests (added by test_patch): 0 · failed target 0 · failed other 0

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
(empty)
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [4.169/0.7] 6312tok {undeclared-tool}
  - run_skill_script({"args": ["is_coroutine_callable", "is_async_gen_callable", "is_gen_callable"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': 'find_code: 54 source files, 433 test files (paths relative to the repo root); terms: callable, coroutine, gen, is_async_gen_callable, is_coroutine_callable, is_gen_callable\nSource files (best first):\n1. f …[+1978 chars]
- **1** t+4.8 [1.405/0.0] 7232tok
  - read fastapi/dependencies/models.py L100-160
  - → ok: 61 lines
- **2** t+6.2 [1.415/0.0] 8118tok
  - read fastapi/dependencies/models.py L161-188
  - → ok: 28 lines
- **3** t+7.7 [7.652/1.3] 8590tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient from fastapi.dependencies.models import Dependant app = FastAPI() class AsyncCallDependency: async def __call__(self): return "hello" @app.get("/") async def root(dep: AsyncCallDependency = Depends(AsyncCallDependency)): return dep client …[+792 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_5e275e04-fd0_iv782nk8/tmp/repro.py", line 36, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_5e275e04-fd0_iv782nk8/tmp/repro.py", line 30, in test_repro response = client.get("/") File "/tmp/swegemma_sandbox_5e275e04-fd0_iv782nk8/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensi …[+29 chars]
- **4** t+16.6 [7.061/0.7] 13077tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncCallDependency: async def __call__(self): return "hello" @app.get("/") async def root(dep: str = Depends(AsyncCallDependency)): return dep client = TestClient(app) def test_repro(): response = client.get("/ …[+192 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_5e275e04-fd0_iv782nk8/tmp/repro.py", line 24, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_5e275e04-fd0_iv782nk8/tmp/repro.py", line 18, in test_repro response = client.get("/") File "/tmp/swegemma_sandbox_5e275e04-fd0_iv782nk8/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensi …[+29 chars]
- **5** t+24.3 [8.258/0.6] 17423tok
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncCallDependency: async def __call__(self): return "hello" @app.get("/") async def root(dep: str = Depends(AsyncCallDependency)): return dep client = TestClient(app) def test_repro(): try: response = …[+339 chars]
  - → no-result: (no tool result recorded: budget/time ended the task)
