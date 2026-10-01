# fastapi_14458 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, compacted x5, undeclared-tool-call
- budget: tool calls counted 24 / emitted 25 (malformed 0) · LLM calls 31 · wall 221.4s (LLM 178.0s, tools 13.3s)
- context: max prompt 17953 tok · max completion 634 · compactions 5 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 18 · edits 3/3 ok · tests run 2 (2 after last edit) · max identical streak 1
- near-duplicate consecutive calls 5 · scratch scripts written before the first edit 8
- compaction summaries built from agent history: 0/5
- visible reasoning in 1/26 responses · agent tool results with env errors: 0
- command mix: write-scratch=9, read_file=4, search=3, edit=3, run-script=2, test=2, run_skill_script=1, submit_patch=1
- files: gold ['fastapi/dependencies/models.py'] (+6/-1) · agent ['fastapi/dependencies/models.py'] (+6/-6)
  - `fastapi/dependencies/models.py`: first seen call 1, read 1, edited 18, in patch True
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
- **0** t+0.0 [4.291/0.7] 6383tok {undeclared-tool}
  - run_skill_script({"args": ["`is_coroutine_callable`", "`is_async_gen_callable`", "`is_gen_callable`"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 53 source files, 433 test files (paths relative to the repo root); terms: callable, coroutine, gen, is_async_gen_callable, is_coroutine_callable, is_gen_callable\nSource …[+1942 chars]
- **1** t+5.0 [1.406/0.0] 7266tok
  - read fastapi/dependencies/models.py L100-170
  - → ok: 71 lines
- **2** t+6.4 [8.284/1.3] 8272tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient import inspect app = FastAPI() class AsyncCallDependency: async def __call__(self): return "success" @app.get("/") async def root(dep=Depends(AsyncCallDependency)): return dep client = TestClient(app) def test_repro(): # If the bug e …[+825 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/tmp/repro.py", line 36, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/tmp/repro.py", line 30, in test_repro response = client.get("/") File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensi …[+29 chars]
- **3** t+16.0 [3.596/0.7] 12592tok
  - $ timeout 120 python3 /tmp/repro.py 2>&1 | tail -n 50
  - → exit=0: ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^ File "/usr/lib/python3.13/concurrent/futures/_base.py", line 453, in result return self.__get_result() ~~~~~~~~~~~~~~~~~^^ File "/usr/lib/python3.13/concurrent/futures/_base.py", line 402, in __get_result raise self._exception File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/venv/lib/python3.13/site-packages/anyio/from_thread.py", line 257, in _call_func retval = await retval_or_awaitable ^^^^^^^^^^^^^^^^^^^^^^^^^ File "/tmp/swegemm …[+165 chars]
- **4** t+20.3 [2.028/0.0] 14127tok
  - read fastapi/dependencies/models.py L100-188
  - → ok: 89 lines
- **5** t+22.3 [4.994/0.7] 15346tok {tool-error}
  - $ cat > /tmp/repro_gen.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class GenDependency: def __call__(self): yield "success" @app.get("/") async def root(dep=Depends(GenDependency)): return dep client = TestClient(app) def test_repro(): response = client.get("/") print(f"Respo …[+139 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/workspace/fastapi/concurrency.py", line 27, in contextmanager_in_threadpool yield await run_in_threadpool(cm.__enter__) ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/venv/lib/python3.13/site-packages/starlette/concurrency.py", line 32, in run_in_threadpool return await anyio.to_thread.run_sync(func) ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ F …[+29 chars]
  ── compaction-summary-request @call 6
     summary the model will continue from: The user has provided a detailed problem statement regarding a regression in `fastapi` (version 0.123.6). **Summary of the Issue:** FastAPI incorrectly identifies a **class** as a coroutine or generator if that class defines a `__call__` method that is a coroutine or generator. In these cases, the class itself is being treated as the async/generator callable, whereas only an **instance** of that class would behave as such. **Required Fix:** The logic needs to be updated to verify that a callable is not a class before inspecting its `__call__` (dunder_call) attribute. This change is specifically required in the following functions: - `is_coroutine_callable` - `is_async_gen …[+523 chars]
  ── context-reset (post-compaction) @call 7
- **7** t+35.2 [9.43/0.7] 10609tok {tool-error}
  - $ cat > /tmp/repro_async_gen.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncGenDependency: async def __call__(self): yield "success" @app.get("/") async def root(dep=Depends(AsyncGenDependency)): return dep client = TestClient(app) def test_repro(): response = client.get( …[+167 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/tmp/repro_async_gen.py", line 23, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/tmp/repro_async_gen.py", line 18, in test_repro response = client.get("/") File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>.. …[+29 chars]
- **8** t+45.3 [6.899/0.7] 14774tok {tool-error}
  - $ cat > /tmp/repro_coro.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class CoroDependency: async def __call__(self): return "success" @app.get("/") async def root(dep=Depends(CoroDependency)): return dep client = TestClient(app) def test_repro(): response = client.get("/") pri …[+150 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/tmp/repro_coro.py", line 23, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/tmp/repro_coro.py", line 18, in test_repro response = client.get("/") File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensio …[+29 chars]
  ── compaction-summary-request @call 9
     summary the model will continue from: The AI agent is addressing a regression in `fastapi` (v0.123.6) where classes with a `__call__` method are incorrectly identified as coroutines or generators. **Key Information:** * **The Bug:** FastAPI erroneously treats a **class** as an async/generator callable if its `__call__` method is async/generator, rather than restricting this behavior to **instances** of that class. * **The Solution:** Modify `is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable` to ensure the callable is not a class before inspecting the `__call__` attribute. **Unresolved Tasks:** * Locate the three target functions within the `/workspace` directory. * Implement the class-chec …[+95 chars]
  ── context-reset (post-compaction) @call 10
- **10** t+56.8 [10.04/0.0] 16085tok
  - $ grep -rnE "is_coroutine_callable|is_async_gen_callable|is_gen_callable" fastapi/ || echo "NO MATCH"
  - → exit=0: fastapi/dependencies/utils.py:290: (dependant.is_gen_callable or dependant.is_async_gen_callable) fastapi/dependencies/utils.py:571: if dependant.is_async_gen_callable: fastapi/dependencies/utils.py:573: elif dependant.is_gen_callable: fastapi/dependencies/utils.py:656: use_sub_dependant.is_gen_callable or use_sub_dependant.is_async_gen_callable fastapi/dependencies/utils.py:666: elif use_sub_dependant.is_coroutine_callable: fastapi/dependencies/models.py:106: def is_gen_call …[+166 chars]
  ── compaction-summary-request @call 11
     summary the model will continue from: The AI agent is working to fix a regression in `fastapi` (v0.123.6) where classes containing a `__call__` method are being incorrectly identified as coroutines or generators. **Key Decisions:** The agent will resolve this by modifying the `is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable` functions to ensure the callable is not a class before inspecting its `__call__` attribute. **Unresolved Tasks:** * Locate the target functions within the workspace. * Implement the class-check logic. * Create and run a regression test to verify the fix. * Submit the final patch.
  ── context-reset (post-compaction) @call 12
- **12** t+69.8 [7.336/0.0] 12462tok
  - read fastapi/dependencies/models.py L106-186
  - → ok: 81 lines
- **13** t+77.2 [9.487/0.7] 13606tok {tool-error}
  - $ cat > /tmp/repro_full.py <<'EOF' import asyncio import inspect from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncGenDependency: async def __call__(self): yield "success" class GenDependency: def __call__(self): yield "success" class CoroDependency: async def __call__(self): return "s …[+786 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/tmp/repro_full.py", line 50, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/tmp/repro_full.py", line 45, in test_repro response = client.get(path) File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensi …[+29 chars]
- **14** t+87.3 [12.319/0.7] 17953tok
  - $ cat > /tmp/repro_full.py <<'EOF' import asyncio import inspect from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncGenDependency: async def __call__(self): yield "success" class GenDependency: def __call__(self): yield "success" class CoroDependency: async def __call__(self): return "s …[+794 chars]
  - → exit=0: Path /async-gen response: 200 - success Path /gen response: 200 - success Path /coro response: 200 - success Path /sync response: 200 - success
  ── compaction-summary-request @call 15
     summary the model will continue from: The AI agent is addressing a regression in `fastapi` (v0.123.6) where classes with a `__call__` method are misidentified as coroutines or generators. **Key Decisions:** The agent will update `is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable` to explicitly verify that a callable is not a class before inspecting its `__call__` attribute. **Unresolved Tasks:** * Locate the target functions in the codebase. * Implement the class-check logic. * Create and execute a regression test. * Submit the final patch.
  ── context-reset (post-compaction) @call 16
- **16** t+103.0 [13.791/0.6] 9613tok {tool-error}
  - $ cat > /tmp/repro_full.py <<'EOF' import asyncio import inspect from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncGenDependency: async def __call__(self): yield "success" class GenDependency: def __call__(self): yield "success" class CoroDependency: async def __call__(self): return "s …[+913 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/tmp/repro_full.py", line 54, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/tmp/repro_full.py", line 51, in test_repro raise e File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/tmp/repro_full.py", line 46, in test_repro response = client.get(path) File "/tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/venv/lib/python3.13/site-packages/starlett …[+29 chars]
- **17** t+117.5 [12.792/0.7] 14037tok
  - $ cat > /tmp/repro_full.py <<'EOF' import asyncio import inspect from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncGenDependency: async def __call__(self): yield "success" class GenDependency: def __call__(self): yield "success" class CoroDependency: async def __call__(self): return "s …[+1024 chars]
  - → exit=0: Path /async-gen failed with: 'AsyncGenDependency' object is not an async iterator Path /gen failed with: 'GenDependency' object has no attribute 'throw' Path /coro failed with: object CoroDependency can't be used in 'await' expression Path /sync response: 200 - {}
- **18** t+130.9 [15.234/0.1] 14569tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 if dunder_call is None: return False # pragma: no cover if inspect.isgeneratorfunction( _impartial(dunder_call) ) or inspect.isgeneratorfunction(_unwrapped_call(dunder_call)): return True dunder_ …[+1602 chars]
  - → exit=0: edited, compiles
  ── compaction-summary-request @call 19
     summary the model will continue from: The AI agent is addressing a regression in `fastapi` (v0.123.6) where classes implementing a `__call__` method are being incorrectly identified as coroutines or generators. **Key Decision:** The agent will modify `is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable` to ensure a callable is not a class before inspecting its `__call__` attribute. **Unresolved Tasks:** * Locate the target functions within the codebase. * Implement the class-check logic. * Develop and run a regression test. * Submit the final patch.
  ── context-reset (post-compaction) @call 20
- **20** t+148.9 [6.151/0.0] 9280tok
  - $ grep -rn "is_coroutine_callable" fastapi/dependencies/models.py grep -rn "is_async_gen_callable" fastapi/dependencies/models.py grep -rn "is_gen_callable" fastapi/dependencies/models.py
  - → exit=0: 154: def is_coroutine_callable(self) -> bool: 130: def is_async_gen_callable(self) -> bool: 186: if self.is_gen_callable or self.is_async_gen_callable: 106: def is_gen_callable(self) -> bool: 186: if self.is_gen_callable or self.is_async_gen_callable:
- **21** t+155.1 [1.106/0.0] 9493tok
  - read fastapi/dependencies/models.py L100-200
  - → ok: 89 lines
- **22** t+156.2 [15.297/0.1] 10740tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 if dunder_call is None: return False # pragma: no cover if inspect.isasyncgenfunction( _impartial(dunder_call) ) or inspect.isasyncgenfunction(_unwrapped_call(dunder_call)): return True dunder_un …[+1594 chars]
  - → exit=0: edited, compiles
- **23** t+171.6 [14.214/0.1] 11414tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 if dunder_call is None: return False # pragma: no cover if iscoroutinefunction(_impartial(dunder_call)) or iscoroutinefunction( _unwrapped_call(dunder_call) ): return True dunder_unwrapped_call = …[+1538 chars]
  - → exit=0: edited, compiles
- **24** t+185.9 [0.697/0.6] 12072tok
  - $ python3 /tmp/repro_full.py
  - → exit=0: Path /async-gen response: 200 - {} Path /gen response: 200 - {} Path /coro response: 200 - {} Path /sync response: 200 - {}
- **25** t+187.2 [9.398/0.7] 12184tok
  - $ cat > /tmp/repro_full.py <<'EOF' import asyncio import inspect from fastapi import FastAPI, Depends from fastapi.testclient import TestClient app = FastAPI() class AsyncGenDependency: async def __call__(self): yield "success" class GenDependency: def __call__(self): yield "success" class CoroDependency: async def __call__(self): return "s …[+921 chars]
  - → exit=0: Path /async-gen response: 200 - success Path /gen response: 200 - success Path /coro response: 200 - success Path /sync response: 200 - success
- **26** t+197.3 [1.094/1.8] 12678tok
  - $ python3 -m pytest tests/test_dependencies/test_dependencies_utils.py || echo "No tests found or failed"
  - → exit=0: ============================= test session starts ============================== platform linux -- Python 3.13.15, pytest-9.0.1, pluggy-1.6.0 rootdir: /tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/workspace configfile: pytest.ini (WARNING: ignoring pytest config in pyproject.toml!) plugins: inline-snapshot-0.31.1, httpbin-2.1.0, typeguard-4.6.0, langsmith-0.12.1 collected 0 items ============================ no tests ran in 0.03s ============================= No tests found or  …[+102 chars]
- **27** t+200.2 [0.737/0.0] 12949tok
  - $ find tests -name "*dependencies*"
  - → exit=0: tests/test_tutorial/test_dependencies tests/test_tutorial/test_testing_dependencies tests/test_ws_dependencies.py
- **28** t+201.0 [0.779/2.4] 13041tok
  - $ python3 -m pytest tests/test_tutorial/test_dependencies
  - → exit=0: ============================= test session starts ============================== platform linux -- Python 3.13.15, pytest-9.0.1, pluggy-1.6.0 rootdir: /tmp/swegemma_sandbox_b00371a9-ee5_walwls5d/workspace configfile: pytest.ini (WARNING: ignoring pytest config in pyproject.toml!) plugins: inline-snapshot-0.31.1, httpbin-2.1.0, typeguard-4.6.0, langsmith-0.12.1 collected 143 items tests/test_tutorial/test_dependencies/test_tutorial001.py .............. [ 9%] ................ [ …[+121 chars]
- **29** t+204.2 [0.621/0.0] 13531tok
  - submit_patch()
  - → ok: {'patch_size': 2853, 'files_changed': 1}
- **30** t+204.9 [5.977/None] 13577tok fin=stop {no-tool-call}
  - thought: The issue was a regression in FastAPI where classes used as dependencies that implemented a `__call__` method were being incorrectly identified as coroutines or generators. This happened because the code was inspecting the `__call__` attribute of the class itself, rather than ensuring that the callable was not a class before doing so. I fixed this by updating `is_gen_callable`, …[+709 chars]
  - (no tool call)
  - → text: 
