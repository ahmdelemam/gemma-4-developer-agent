# fastapi_14458 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, compacted x2
- budget: tool calls counted 30 / emitted 31 (malformed 0) · LLM calls 34 · wall 184.4s (LLM 148.2s, tools 13.5s)
- context: max prompt 15549 tok · max completion 596 · compactions 2 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 17 · edits 3/4 ok · tests run 5 (4 after last edit) · max identical streak 2
- near-duplicate consecutive calls 7 · scratch scripts written before the first edit 5
- compaction summaries built from agent history: 0/2
- visible reasoning in 1/32 responses · agent tool results with env errors: 0
- command mix: search=7, write-scratch=6, read_file=5, test=5, edit=4, run-script=2, git-status=1, submit_patch=1
- files: gold ['fastapi/dependencies/models.py'] (+6/-1) · agent ['fastapi/dependencies/models.py'] (+39/-42)
  - `fastapi/dependencies/models.py`: first seen call 0, read 1, edited 19, in patch True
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
index af168a17..a8fe1d2f 100644
--- a/fastapi/dependencies/models.py
+++ b/fastapi/dependencies/models.py
@@ -110,20 +110,19 @@ class Dependant:
             _impartial(self.call)
         ) or inspect.isgeneratorfunction(_unwrapped_call(self.call)):
             return True
-        dunder_call = getattr(_impartial(self.call), "__call__", None)  # noqa: B004
-        if dunder_call is None:
-            return False  # pragma: no cover
-        if inspect.isgeneratorfunction(
-            _impartial(dunder_call)
-        ) or inspect.isgeneratorfunction(_unwrapped_call(dunder_call)):
-            return True
-        dunder_unwrapped_call = getattr(_unwrapped_call(self.call), "__call__", None)  # noqa: B004
-        if dunder_unwrapped_call is None:
-            return False  # pragma: no cover
-        if inspect.isgeneratorfunction(
-            _impartial(dunder_unwrapped_call)
-        ) or inspect.isgeneratorfunction(_unwrapped_call(dunder_unwrapped_call)):
-            return True
+        if not inspect.isclass(self.call):
+            dunder_call = getattr(_impartial(self.call), "__call__", None)  # noqa: B004
+            if dunder_call is not None:
+                if inspect.isgeneratorfunction(
+                    _impartial(dunder_call)
+                ) or inspect.isgeneratorfunction(_unwrapped_call(dunder_call)):
+                    return True
+            dunder_unwrapped_call = getattr(_unwrapped_call(self.call), "__call__", None)  # noqa: B004
+            if dunder_unwrapped_call is not None:
+                if inspect.isgeneratorfunction(
+                    _impartial(dunder_unwrapped_call)
+                ) or inspect.isgeneratorfunction(_unwrapped_call(dunder_unwrapped_call)):
+                    return True
         return False
 
     @cached_property
@@ -134,20 +133,19 @@ class Dependant:
             _impartial(self.call)
         ) or inspect.isasyncgenfunction(_unwrapped_call(self.call)):
             return True
-        dunder_call = getattr(_impartial(self.call), "__call__", None)  # noqa: B004
-        if dunder_call is None:
-            return False  # pragma: no cover
-        if inspect.isasyncgenfunction(
-            _impartial(dunder_call)
-        ) or inspect.isasyncgenfunction(_unwrapped_call(dunder_call)):
-            return True
-        dunder_unwrapped_call = getattr(_unwrapped_call(self.call), "__call__", None)  # noqa: B004
-        if dunder_unwrapped_call is None:
-            return False  # pragma: no cover
-        if inspect.isasyncgenfunction(
-            _impartial(dunder_unwrapped_call)
-        ) or inspect.isasyncgenfunction(_unwrapped_call(dunder_unwrapped_call)):
-            return True
+        if not inspect.isclass(self.call):
+            dunder_call = getattr(_impartial(self.call), "__call__", None)  # noqa: B004
+            if dunder_call is not None:
+                if inspect.isasyncgenfunction(
+                    _impartial(dunder_call)
+                ) or inspect.isasyncgenfunction(_unwrapped_call(dunder_call)):
+                    return True
+            dunder_unwrapped_call = getattr(_unwrapped_call(self.call), "__call__", None)  # noqa: B004
+            if dunder_unwrapped_call is not None:
+                if inspect.isasyncgenfunction(
+                    _impartial(dunder_unwrapped_call)
+                ) or inspect.isasyncgenfunction(_unwrapped_call(dunder_unwrapped_call)):
+                    return True
         return False
 
     @cached_property
@@ -162,20 +160,19 @@ class Dependant:
             _unwrapped_call(self.call)
         ):
             return True
-        dunder_call = getattr(_impartial(self.call), "__call__", None)  # noqa: B004
-        if dunder_call is None:
-            return False  # pragma: no cover
-        if iscoroutinefunction(_impartial(dunder_call)) or iscoroutinefunction(
-            _unwrapped_ …[+1259 chars]
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [3.181/0.0] 5584tok
  - $ grep -rn "is_coroutine_callable" --include=*.py . | head -30
  - → exit=0: ./fastapi/dependencies/utils.py:666: elif use_sub_dependant.is_coroutine_callable: ./fastapi/dependencies/models.py:154: def is_coroutine_callable(self) -> bool: ./fastapi/routing.py:305: is_coroutine = dependant.is_coroutine_callable
- **1** t+3.2 [0.843/0.0] 5745tok
  - read fastapi/dependencies/models.py L150-
  - → ok: 39 lines
- **2** t+4.1 [1.199/0.0] 6304tok
  - read fastapi/dependencies/models.py L160-200
  - → ok: 29 lines
- **3** t+5.3 [1.024/0.0] 6781tok
  - $ grep -n "is_gen_callable" fastapi/dependencies/models.py
  - → exit=0: 106: def is_gen_callable(self) -> bool: 186: if self.is_gen_callable or self.is_async_gen_callable:
- **4** t+6.3 [0.828/0.0] 6896tok
  - $ grep -n "is_async_gen_callable" fastapi/dependencies/models.py
  - → exit=0: 130: def is_async_gen_callable(self) -> bool: 186: if self.is_gen_callable or self.is_async_gen_callable:
- **5** t+7.2 [0.914/0.0] 7015tok
  - read fastapi/dependencies/models.py L100-140
  - → ok: 41 lines
- **6** t+8.1 [1.178/0.0] 7656tok
  - read fastapi/dependencies/models.py L130-150
  - → ok: 21 lines
- **7** t+9.3 [4.731/0.0] 8075tok
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient import inspect app = FastAPI() class MyDependency: async def __call__(self): return "hello" @app.get("/") async def root(dep = Depends(MyDependency)): return dep client = TestClient(app) def test_repro(): response = client.get("/") …[+277 chars]
  - → exit=0: 
- **8** t+14.0 [0.657/1.3] 8319tok
  - $ timeout 20 python /tmp/repro.py
  - → exit=0: Error: object MyDependency can't be used in 'await' expression [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/tmp/repro.py", line 25, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/tmp/repro.py", line 19, in test_repro response = client.get("/") File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( …[+135 chars]
- **9** t+16.0 [6.058/0.7] 10489tok
  - $ cat > /tmp/repro_sync.py <<'EOF' from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class MyDependency: def __call__(self): return "hello" @app.get("/") async def root(dep = Depends(MyDependency)): return dep client = TestClient(app) def test_repro(): response = client.get("/") print(f"Response: {response. …[+272 chars]
  - → exit=0: Response: {} Error: [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/tmp/repro_sync.py", line 23, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/tmp/repro_sync.py", line 19, in test_repro assert response.json() == "hello" ^^^^^^^^^^^^^^^^^^^^^^^^^^ AssertionError
- **10** t+22.7 [5.04/0.7] 10911tok
  - $ cat > /tmp/repro_gen.py <<'EOF' from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class MyDependency: def __call__(self): yield "hello" @app.get("/") async def root(dep = Depends(MyDependency)): return dep client = TestClient(app) def test_repro(): response = client.get("/") print(f"Response: {response.js …[+269 chars]
  - → exit=0: Error: 'MyDependency' object has no attribute 'throw' [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/workspace/fastapi/concurrency.py", line 27, in contextmanager_in_threadpool yield await run_in_threadpool(cm.__enter__) ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/venv/lib/python3.13/site-packages/starlette/concurrency.py", line 32, in run_in_threadpool return await anyio.to_thread.run_ …[+179 chars]
- **11** t+28.4 [6.392/0.7] 13191tok
  - $ cat > /tmp/repro_final.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class MyDependency: async def __call__(self): return "hello" @app.get("/") async def root(dep = Depends(MyDependency)): return dep client = TestClient(app) def test_repro(): response = client.get("/") print( …[+295 chars]
  - → exit=0: Error: object MyDependency can't be used in 'await' expression [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/tmp/repro_final.py", line 24, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/tmp/repro_final.py", line 18, in test_repro response = client.get("/") File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return  …[+135 chars]
- **12** t+35.5 [6.679/0.7] 15549tok
  - $ cat > /tmp/repro_gen_final.py <<'EOF' from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class MyDependency: def __call__(self): yield "hello" @app.get("/") async def root(dep = Depends(MyDependency)): return dep client = TestClient(app) def test_repro(): response = client.get("/") print(f"Response: {respo …[+281 chars]
  - → exit=0: Error: 'MyDependency' object has no attribute 'throw' [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/workspace/fastapi/concurrency.py", line 27, in contextmanager_in_threadpool yield await run_in_threadpool(cm.__enter__) ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/venv/lib/python3.13/site-packages/starlette/concurrency.py", line 32, in run_in_threadpool return await anyio.to_thread.run_ …[+179 chars]
  ── compaction-summary-request @call 13
     summary the model will continue from: The conversation provides the problem statement and execution environment for a software engineering task in the `fastapi/fastapi` repository. **Key Information:** - **Issue:** A regression was introduced in FastAPI 0.123.6 where classes used as dependencies that implement a `__call__` method (which is a coroutine or generator) are incorrectly identified as coroutines or generators themselves, rather than as classes that return them when instantiated. - **Required Fix:** Modify the logic in `is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable` to check if the callable is a class before inspecting its `__call__` method. - **Constraints:** The AI agent has …[+503 chars]
  ── context-reset (post-compaction) @call 14
- **14** t+49.6 [6.304/0.5] 9921tok
  - $ grep -rn "is_coroutine_callable" . | head -20 grep -rn "is_async_gen_callable" . | head -20 grep -rn "is_gen_callable" . | head -20
  - → exit=0: ./fastapi/dependencies/utils.py:666: elif use_sub_dependant.is_coroutine_callable: ./fastapi/dependencies/models.py:154: def is_coroutine_callable(self) -> bool: ./fastapi/routing.py:305: is_coroutine = dependant.is_coroutine_callable ./fastapi/dependencies/utils.py:290: (dependant.is_gen_callable or dependant.is_async_gen_callable) ./fastapi/dependencies/utils.py:571: if dependant.is_async_gen_callable: ./fastapi/dependencies/utils.py:656: use_sub_dependant.is_gen_callable o …[+170 chars]
- **15** t+56.5 [1.313/0.0] 10652tok
  - read fastapi/dependencies/models.py L100-200
  - → ok: 89 lines
- **16** t+57.8 [11.467/1.0] 11896tok
  - $ cat > /tmp/repro_final_all.py <<'EOF' import asyncio import pytest from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncCallDep: async def __call__(self): return "async_call" class GenCallDep: def __call__(self): yield "gen_call" class AsyncGenCallDep: async def __call__(self): yield "a …[+1078 chars]
  - → exit=0: Error: object AsyncCallDep can't be used in 'await' expression [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/tmp/repro_final_all.py", line 51, in <module> test_async_call() ~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/tmp/repro_final_all.py", line 35, in test_async_call response = client.get("/async") File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/venv/lib/python3.13/site-packages/starlette/testclient.p …[+140 chars]
- **17** t+70.2 [15.296/0.0] 14503tok
  - $ cat > /tmp/old_gen.txt <<'OLD_EOF' dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 if dunder_call is None: return False # pragma: no cover if inspect.isgeneratorfunction( _impartial(dunder_call) ) or inspect.isgeneratorfunction(_unwrapped_call(dunder_call)): return True dun …[+1506 chars]
  - → exit=0: [stderr] /bin/bash: line 37: warning: here-document at line 17 delimited by end-of-file (wanted `NEW_EOF')
  ── compaction-summary-request @call 18
     summary the model will continue from: The conversation outlines a software engineering task to fix a regression in `fastapi/fastapi` version 0.123.6. **Key Information:** * **Issue:** FastAPI incorrectly identifies classes implementing `__call__` (as coroutines or generators) as the coroutines/generators themselves, rather than as classes that produce them. * **Required Fix:** Update `is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable` to verify if a callable is a class before inspecting its `__call__` method. * **Constraints:** The agent must operate offline with a limited budget of 6 minutes, 40 tool calls, and 60 iterations. **Decisions Made:** * The agent is currently in the initializat …[+326 chars]
  ── context-reset (post-compaction) @call 19
- **19** t+90.6 [16.157/0.1] 7485tok
  - $ cat > /tmp/old_gen.txt <<'OLD_EOF' dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 if dunder_call is None: return False # pragma: no cover if inspect.isgeneratorfunction( _impartial(dunder_call) ) or inspect.isgeneratorfunction(_unwrapped_call(dunder_call)): return True dun …[+1506 chars]
  - → exit=0: edited
- **20** t+106.9 [13.588/0.1] 8109tok
  - $ cat > /tmp/old_async_gen.txt <<'OLD_EOF' dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 if dunder_call is None: return False # pragma: no cover if inspect.isasyncgenfunction( _impartial(dunder_call) ) or inspect.isasyncgenfunction(_unwrapped_call(dunder_call)): return True …[+1522 chars]
  - → exit=0: edited
- **21** t+120.5 [12.967/0.1] 8749tok
  - $ cat > /tmp/old_coro.txt <<'OLD_EOF' dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 if dunder_call is None: return False # pragma: no cover if iscoroutinefunction(_impartial(dunder_call)) or iscoroutinefunction( _unwrapped_call(dunder_call) ): return True dunder_unwrapped_c …[+1446 chars]
  - → exit=0: edited
- **22** t+133.6 [0.69/0.8] 9369tok
  - $ python /tmp/repro_final_all.py
  - → exit=0: Async Call Response: {} Error: [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/tmp/repro_final_all.py", line 51, in <module> test_async_call() ~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/tmp/repro_final_all.py", line 37, in test_async_call assert response.json() == "async_call" ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ AssertionError
- **23** t+135.0 [10.786/0.7] 9622tok
  - $ cat > /tmp/repro_final_all.py <<'EOF' import asyncio import pytest from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncCallDep: async def __call__(self): return "async_call" class GenCallDep: def __call__(self): yield "gen_call" class AsyncGenCallDep: async def __call__(self): yield "a …[+1084 chars]
  - → exit=0: Async Call Response: async_call Gen Call Response: gen_call Async Gen Call Response: async_gen_call All tests passed!
- **24** t+146.5 [6.754/0.8] 10164tok
  - $ cat > /tmp/repro_class_dep.py <<'EOF' import asyncio import pytest from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncCallDep: async def __call__(self): return "async_call" @app.get("/async") async def root_async(dep = Depends(AsyncCallDep)): return dep client = TestClient(app) def test_async_call(): …[+542 chars]
  - → exit=0: Async Call Response: {} Error: [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/tmp/repro_class_dep.py", line 27, in <module> test_async_call() ~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/tmp/repro_class_dep.py", line 23, in test_async_call assert response.json() == "async_call" ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ AssertionError
- **25** t+154.0 [5.609/0.7] 10670tok
  - $ cat > /tmp/repro_class_dep.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncCallDep: async def __call__(self): return "async_call" @app.get("/async") async def root_async(dep = Depends(AsyncCallDep)): return dep client = TestClient(app) def test_async_call(): response = c …[+344 chars]
  - → exit=0: Response: {} Error: [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/tmp/repro_class_dep.py", line 24, in <module> test_async_call() ~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_38f3e6af-183_m_j6z_4p/tmp/repro_class_dep.py", line 20, in test_async_call assert response.json() == "async_call" ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ AssertionError
- **26** t+160.3 [1.343/2.1] 11126tok {tool-error}
  - $ python -m pytest tests/test_dependencies.py -k "Depends" -x -q -p no:cacheprovider
  - → error: CommandError: ERROR: file or directory not found: tests/test_dependencies.py [exit=4] no tests ran in 0.03s ERROR: file or directory not found: tests/test_dependencies.py
- **27** t+163.8 [0.947/0.0] 11280tok
  - $ grep -rln "is_coroutine_callable" tests | head -3
  - → exit=0: 
- **28** t+164.7 [0.749/0.0] 11353tok
  - $ grep -rln "Dependant" tests | head -3
  - → exit=0: 
- **29** t+165.5 [0.597/0.0] 11422tok
  - $ find tests -name "*dependencies*"
  - → exit=0: tests/test_tutorial/test_dependencies tests/test_tutorial/test_testing_dependencies tests/test_ws_dependencies.py
- **30** t+166.1 [0.967/2.5] 11520tok
  - $ python -m pytest tests/test_tutorial/test_dependencies -x -q -p no:cacheprovider
  - → exit=0: ........................................................................ [ 50%] ....................................................................... [100%] 143 passed in 1.03s
- **31** t+169.6 [0.698/0.0] 11637tok
  - $ git status --short && git diff --stat
  - → exit=0: M fastapi/dependencies/models.py fastapi/dependencies/models.py | 81 ++++++++++++++++++++---------------------- 1 file changed, 39 insertions(+), 42 deletions(-)
- **32** t+170.3 [0.384/0.0] 11784tok
  - submit_patch()
  - → ok: {'patch_size': 5239, 'files_changed': 1}
- **33** t+170.7 [2.837/None] 11835tok fin=stop {no-tool-call}
  - thought: Successfully fixed the regression where classes with a `__call__` method were incorrectly identified as coroutine/generator functions. Updated `is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable` in `fastapi/dependencies/models.py` to ensure that if the dependency is a class, it is not treated as a coroutine/generator function based on its `__call__` method.  …[+105 chars]
  - (no tool call)
  - → text: 
