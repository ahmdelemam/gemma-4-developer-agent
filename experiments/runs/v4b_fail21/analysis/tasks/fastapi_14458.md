# fastapi_14458 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, no-tests-after-last-edit, compacted x3
- budget: tool calls counted 21 / emitted 22 (malformed 0) · LLM calls 26 · wall 151.5s (LLM 118.6s, tools 7.5s)
- context: max prompt 18527 tok · max completion 603 · compactions 3 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 18 · edits 3/3 ok · tests run 0 (0 after last edit) · max identical streak 1
- near-duplicate consecutive calls 8 · scratch scripts written before the first edit 8
- compaction summaries built from agent history: 0/3
- visible reasoning in 0/23 responses · agent tool results with env errors: 0
- command mix: write-scratch=8, search=4, read_file=3, edit=3, run-script=1, compile=1, git-status=1, submit_patch=1
- files: gold ['fastapi/dependencies/models.py'] (+6/-1) · agent ['fastapi/dependencies/models.py'] (+6/-0)
  - `fastapi/dependencies/models.py`: first seen call 0, read 1, edited 18, in patch True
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
index af168a17..758afe09 100644
--- a/fastapi/dependencies/models.py
+++ b/fastapi/dependencies/models.py
@@ -110,6 +110,8 @@ class Dependant:
             _impartial(self.call)
         ) or inspect.isgeneratorfunction(_unwrapped_call(self.call)):
             return True
+        if inspect.isclass(self.call):
+            return False
         dunder_call = getattr(_impartial(self.call), "__call__", None)  # noqa: B004
         if dunder_call is None:
             return False  # pragma: no cover
@@ -134,6 +136,8 @@ class Dependant:
             _impartial(self.call)
         ) or inspect.isasyncgenfunction(_unwrapped_call(self.call)):
             return True
+        if inspect.isclass(self.call):
+            return False
         dunder_call = getattr(_impartial(self.call), "__call__", None)  # noqa: B004
         if dunder_call is None:
             return False  # pragma: no cover
@@ -162,6 +166,8 @@ class Dependant:
             _unwrapped_call(self.call)
         ):
             return True
+        if inspect.isclass(self.call):
+            return False
         dunder_call = getattr(_impartial(self.call), "__call__", None)  # noqa: B004
         if dunder_call is None:
             return False  # pragma: no cover

```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [3.241/0.0] 5300tok
  - $ grep -rnE "is_coroutine_callable|is_async_gen_callable|is_gen_callable" --include=*.py .
  - → exit=0: ./fastapi/dependencies/utils.py:290: (dependant.is_gen_callable or dependant.is_async_gen_callable) ./fastapi/dependencies/utils.py:571: if dependant.is_async_gen_callable: ./fastapi/dependencies/utils.py:573: elif dependant.is_gen_callable: ./fastapi/dependencies/utils.py:656: use_sub_dependant.is_gen_callable or use_sub_dependant.is_async_gen_callable ./fastapi/dependencies/utils.py:666: elif use_sub_dependant.is_coroutine_callable: ./fastapi/dependencies/models.py:106: def …[+166 chars]
- **1** t+3.3 [0.945/0.0] 5696tok
  - read fastapi/dependencies/models.py L100-
  - → ok: 89 lines
- **2** t+4.2 [8.936/1.3] 6932tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient import inspect app = FastAPI() class AsyncCallDep: async def __call__(self): return "hello" @app.get("/") async def root(dep = Depends(AsyncCallDep)): return dep client = TestClient(app) def test_repro(): # If AsyncCallDep is treated …[+895 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/tmp/repro.py", line 39, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/tmp/repro.py", line 33, in test_repro response = client.get("/") File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensi …[+29 chars]
- **3** t+14.5 [3.497/0.7] 11471tok
  - $ timeout 20 python3 /tmp/repro.py 2>&1 | tail -n 20
  - → exit=0: await self.app(scope, receive, send) File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/workspace/fastapi/routing.py", line 119, in app await wrap_app_handling_exceptions(app, request)(scope, receive, send) File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/venv/lib/python3.13/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app raise exc File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/venv/lib/python3.13/site-packages/starlette/_exception_handler.py", line …[+190 chars]
- **4** t+18.7 [4.461/0.7] 12042tok {tool-error}
  - $ cat > /tmp/repro_gen.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class GenDep: def __call__(self): yield "hello" @app.get("/") async def root(dep = Depends(GenDep)): return dep client = TestClient(app) def test_repro(): response = client.get("/") print(f"Response: {response …[+125 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/workspace/fastapi/concurrency.py", line 27, in contextmanager_in_threadpool yield await run_in_threadpool(cm.__enter__) ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/venv/lib/python3.13/site-packages/starlette/concurrency.py", line 32, in run_in_threadpool return await anyio.to_thread.run_sync(func) ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ F …[+29 chars]
- **5** t+23.8 [7.274/0.7] 16251tok {tool-error}
  - $ cat > /tmp/repro_async_gen.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncGenDep: async def __call__(self): yield "hello" @app.get("/") async def root(dep = Depends(AsyncGenDep)): return dep client = TestClient(app) def test_repro(): response = client.get("/") print …[+153 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/tmp/repro_async_gen.py", line 23, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/tmp/repro_async_gen.py", line 18, in test_repro response = client.get("/") File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>.. …[+29 chars]
  ── compaction-summary-request @call 6
     summary the model will continue from: The user has provided a detailed problem statement for a regression in `fastapi` (version 0.123.6). **Problem Summary:** When a class (rather than an instance) is used as a dependency and that class implements a `__call__` method that is a coroutine or generator, FastAPI mistakenly treats the class itself as a coroutine/generator. This occurs because the logic currently inspects the `__call__` method without first verifying if the callable is a class. **Required Fix:** Modify the utility functions `is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable` to check if the callable is a class before inspecting its `__call__` method. **Constraints & Environment: …[+308 chars]
  ── context-reset (post-compaction) @call 7
- **7** t+37.8 [6.594/0.0] 11806tok
  - $ grep -rn "is_coroutine_callable" fastapi/dependencies/utils.py
  - → exit=0: 666: elif use_sub_dependant.is_coroutine_callable:
- **8** t+44.4 [0.977/0.0] 11900tok {tool-error}
  - $ grep -rn "def is_coroutine_callable" fastapi/dependencies/utils.py
  - → error: CommandError: [exit=1]
- **9** t+45.4 [0.717/0.2] 11994tok
  - $ grep -rn "is_coroutine_callable" .
  - → exit=0: ./fastapi/dependencies/utils.py:666: elif use_sub_dependant.is_coroutine_callable: ./fastapi/dependencies/models.py:154: def is_coroutine_callable(self) -> bool: ./fastapi/routing.py:305: is_coroutine = dependant.is_coroutine_callable [stderr] grep: ./fastapi/dependencies/__pycache__/utils.cpython-313.pyc: binary file matches grep: ./fastapi/dependencies/__pycache__/models.cpython-313.pyc: binary file matches grep: ./fastapi/__pycache__/routing.cpython-313.pyc: binary file matches
- **10** t+46.3 [0.893/0.0] 12231tok
  - read fastapi/dependencies/models.py L140-
  - → ok: 49 lines
- **11** t+47.2 [1.148/0.0] 12951tok {repeat#2}
  - read fastapi/dependencies/models.py L100-
  - → ok: 89 lines
- **12** t+48.4 [5.129/0.7] 14187tok {tool-error}
  - $ cat > /tmp/repro_final.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncCallDep: async def __call__(self): return "hello" @app.get("/") async def root(dep = Depends(AsyncCallDep)): return dep client = TestClient(app) def test_repro(): response = client.get("/") print( …[+148 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/tmp/repro_final.py", line 23, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/tmp/repro_final.py", line 18, in test_repro response = client.get("/") File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extens …[+29 chars]
- **13** t+54.2 [7.409/0.7] 18527tok
  - $ cat > /tmp/repro_final.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncCallDep: async def __call__(self): return "hello" @app.get("/") async def root(dep = Depends(AsyncCallDep())): return dep client = TestClient(app) def test_repro(): response = client.get("/") prin …[+150 chars]
  - → exit=0: Response: hello
  ── compaction-summary-request @call 14
     summary the model will continue from: The AI agent has been tasked with fixing a regression in `fastapi` (version 0.123.6) where classes used as dependencies are incorrectly identified as coroutines or generators if they implement a `__call__` method. **Key Information:** * **Root Cause:** The utility functions `is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable` inspect the `__call__` method of a callable without first verifying if the callable is a class. * **Required Action:** Update these three utility functions to explicitly check if the callable is a class before inspecting its `__call__` behavior. * **Constraints:** The agent must operate within a strict budget (6 minutes / 40 tool c …[+275 chars]
  ── context-reset (post-compaction) @call 15
- **15** t+66.8 [8.705/0.7] 8466tok
  - $ cat > /tmp/repro_final.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncCallDep: async def __call__(self): return "hello" @app.get("/") async def root(dep = Depends(AsyncCallDep)): return dep client = TestClient(app) def test_repro(): try: response = client.get("/ …[+300 chars]
  - → exit=0: Caught expected exception: object AsyncCallDep can't be used in 'await' expression [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/tmp/repro_final.py", line 19, in test_repro response = client.get("/") File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensions, ^^^^^^^^^^^^^^^^^^^^^^  …[+130 chars]
- **16** t+76.1 [6.513/0.7] 10786tok
  - $ cat > /tmp/repro_final.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncCallDep: async def __call__(self): return "hello" @app.get("/") async def root(dep = Depends(AsyncCallDep)): return dep client = TestClient(app) def test_repro(): try: response = client.get("/ …[+311 chars]
  - → exit=0: Caught exception: TypeError: object AsyncCallDep can't be used in 'await' expression [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/tmp/repro_final.py", line 19, in test_repro response = client.get("/") File "/tmp/swegemma_sandbox_71df9774-5df_yv_ln684/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensions, ^^^^^^^^^^^^^^^^^^^^^ …[+130 chars]
- **17** t+83.3 [6.339/0.7] 13114tok
  - $ cat > /tmp/repro_final.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncCallDep: async def __call__(self): return "hello" @app.get("/") async def root(dep = Depends(AsyncCallDep)): return dep client = TestClient(app) def test_repro(): try: response = client.get("/ …[+256 chars]
  - → exit=0: Caught exception: TypeError: object AsyncCallDep can't be used in 'await' expression
- **18** t+90.3 [13.968/0.1] 13384tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 if dunder_call is None: return False # pragma: no cover if inspect.isgeneratorfunction( _impartial(dunder_call) ) or inspect.isgeneratorfunction(_unwrapped_call(dunder_call)): return True dunder_ …[+1513 chars]
  - → exit=0: edited
- **19** t+104.4 [14.528/0.1] 14023tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 if dunder_call is None: return False # pragma: no cover if inspect.isasyncgenfunction( _impartial(dunder_call) ) or inspect.isasyncgenfunction(_unwrapped_call(dunder_call)): return True dunder_un …[+1505 chars]
  - → exit=0: edited
- **20** t+119.0 [13.941/0.1] 14670tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 if dunder_call is None: return False # pragma: no cover if iscoroutinefunction(_impartial(dunder_call)) or iscoroutinefunction( _unwrapped_call(dunder_call) ): return True dunder_unwrapped_call = …[+1449 chars]
  - → exit=0: edited
  ── compaction-summary-request @call 21
     summary the model will continue from: The AI agent is tasked with fixing a regression in `fastapi` (v0.123.6) where classes implementing a `__call__` method are incorrectly identified as coroutines or generators when used as dependencies. **Key Details:** * **Root Cause:** Three utility functions (`is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable`) fail to verify if a callable is a class before inspecting its `__call__` method. * **Required Fix:** Update these functions to explicitly check if the callable is a class before analyzing its behavior. * **Constraints:** The agent must complete the task within a budget of 6 minutes / 40 tool calls at `/workspace`. **Status:** * **Decisions Made …[+185 chars]
  ── context-reset (post-compaction) @call 22
- **22** t+137.1 [2.474/0.1] 4564tok
  - $ python -m py_compile fastapi/dependencies/models.py
  - → exit=0: 
- **23** t+139.7 [0.547/0.0] 4632tok
  - $ git status --short && git diff --stat
  - → exit=0: M fastapi/dependencies/models.py fastapi/dependencies/models.py | 6 ++++++ 1 file changed, 6 insertions(+)
- **24** t+140.3 [0.288/0.0] 4732tok
  - submit_patch()
  - → ok: {'patch_size': 1325, 'files_changed': 1}
- **25** t+140.6 [0.091/None] 4783tok fin=stop {no-tool-call}
  - (no tool call)
  - → empty: 
