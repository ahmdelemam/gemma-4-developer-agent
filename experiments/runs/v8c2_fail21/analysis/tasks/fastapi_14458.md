# fastapi_14458 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, compacted x1, undeclared-tool-call
- budget: tool calls counted 17 / emitted 18 (malformed 0) · LLM calls 20 · wall 102.3s (LLM 77.7s, tools 8.4s)
- context: max prompt 14640 tok · max completion 617 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 5 · edits 3/3 ok · tests run 2 (2 after last edit) · max identical streak 1
- near-duplicate consecutive calls 3 · scratch scripts written before the first edit 1
- compaction summaries built from agent history: 0/1
- visible reasoning in 1/19 responses · agent tool results with env errors: 0
- command mix: search=4, edit=3, read_file=2, write-scratch=2, test=2, run_skill_script=1, run-script=1, compile=1, git-status=1, submit_patch=1
- files: gold ['fastapi/dependencies/models.py'] (+6/-1) · agent ['fastapi/dependencies/models.py'] (+6/-6)
  - `fastapi/dependencies/models.py`: first seen call 1, read 1, edited 5, in patch True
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
- **0** t+0.0 [4.131/0.7] 6371tok {undeclared-tool}
  - run_skill_script({"args": ["is_coroutine_callable", "is_async_gen_callable", "is_gen_callable"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': 'Your edits so far: none\nfind_code: 53 source files, 433 test files (paths relative to the repo root); terms: callable, coroutine, gen, is_async_gen_callable, is_coroutine_callable, is_gen_callable\nSource …[+2153 chars]
- **1** t+4.8 [1.443/0.0] 7337tok
  - read fastapi/dependencies/models.py L100-170
  - → ok: 71 lines
- **2** t+6.2 [8.166/1.3] 8343tok
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient import inspect app = FastAPI() class MyDependency: async def __call__(self): return "hello" @app.get("/") async def root(dep: MyDependency = Depends(MyDependency)): return dep client = TestClient(app) def test_repro(): # If MyDepende …[+787 chars]
  - → exit=0: Repro failed with error: object MyDependency can't be used in 'await' expression [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_58e539f4-d6e_zhwt74g_/tmp/repro.py", line 34, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_58e539f4-d6e_zhwt74g_/tmp/repro.py", line 27, in test_repro response = client.get("/") File "/tmp/swegemma_sandbox_58e539f4-d6e_zhwt74g_/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get r …[+135 chars]
- **3** t+15.7 [2.004/0.7] 10718tok
  - $ python3 /tmp/repro.py
  - → exit=0: Repro failed with error: object MyDependency can't be used in 'await' expression [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_58e539f4-d6e_zhwt74g_/tmp/repro.py", line 34, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_58e539f4-d6e_zhwt74g_/tmp/repro.py", line 27, in test_repro response = client.get("/") File "/tmp/swegemma_sandbox_58e539f4-d6e_zhwt74g_/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get r …[+135 chars]
- **4** t+18.4 [2.271/0.0] 12778tok
  - read fastapi/dependencies/models.py L100-188
  - → ok: 89 lines
- **5** t+20.6 [15.015/0.1] 13997tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 if dunder_call is None: return False # pragma: no cover if inspect.isgeneratorfunction( _impartial(dunder_call) ) or inspect.isgeneratorfunction(_unwrapped_call(dunder_call)): return True dunder_ …[+1538 chars]
  - → exit=0: edited
- **6** t+35.7 [15.043/0.1] 14640tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 if dunder_call is None: return False # pragma: no cover if inspect.isasyncgenfunction( _impartial(dunder_call) ) or inspect.isasyncgenfunction(_unwrapped_call(dunder_call)): return True dunder_un …[+1530 chars]
  - → exit=0: edited
  ── compaction-summary-request @call 7
     summary the model will continue from: The user has provided a software engineering task for the `fastapi/fastapi` repository. **Problem Statement:** A regression was introduced in FastAPI 0.123.6 where classes used as dependencies that implement a `__call__` method (which is a coroutine or generator) are incorrectly identified as coroutines or generators themselves, rather than being treated as classes that return such types when instantiated. **Required Fix:** The logic in `is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable` needs to be updated to check if the callable is a class before inspecting its `__call__` method. **Constraints & Environment:** - **Budget:** 6 minutes, 40 tool calls, …[+193 chars]
  ── context-reset (post-compaction) @call 8
- **8** t+56.2 [15.524/0.1] 6231tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 if dunder_call is None: return False # pragma: no cover if iscoroutinefunction(_impartial(dunder_call)) or iscoroutinefunction( _unwrapped_call(dunder_call) ): return True dunder_unwrapped_call = …[+1474 chars]
  - → exit=0: edited
- **9** t+71.8 [5.857/0.5] 6866tok
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.dependencies.models import Dependant app = FastAPI() class MyDep: async def __call__(self): return "hello" async def test_dep(): # This should be treated as a class dependency, not a coroutine dependency # because it is the class itself being passed, not an instan …[+438 chars]
  - → exit=0: is_coroutine_callable: False is_gen_callable: False is_async_gen_callable: False
- **10** t+78.2 [1.18/0.1] 7196tok
  - $ python -m py_compile fastapi/dependencies/models.py grep -rln "is_coroutine_callable" tests | head -3
  - → exit=0: 
- **11** t+79.5 [1.301/2.3] 7276tok {tool-error}
  - $ timeout 100 sh -c 'python /tmp/repro.py; python -m pytest tests/test_dependencies.py -x -q -p no:cacheprovider'
  - → error: CommandError: ERROR: file or directory not found: tests/test_dependencies.py [exit=4] is_coroutine_callable: False is_gen_callable: False is_async_gen_callable: False no tests ran in 0.03s ERROR: file or directory not found: tests/test_dependencies.py
- **12** t+83.1 [0.94/0.0] 7466tok
  - $ grep -rln "is_coroutine_callable" tests | head -3
  - → exit=0: 
- **13** t+84.1 [0.79/0.2] 7532tok
  - $ grep -rln "is_coroutine_callable" . | head -3
  - → exit=0: ./fastapi/dependencies/utils.py ./fastapi/dependencies/models.py ./fastapi/dependencies/__pycache__/utils.cpython-313.pyc
- **14** t+85.1 [0.793/0.0] 7642tok {repeat#2}
  - $ grep -rln "is_coroutine_callable" tests | head -3
  - → exit=0: 
- **15** t+85.9 [0.65/0.0] 7708tok
  - $ find tests -name "*dependencies*"
  - → exit=0: tests/test_tutorial/test_dependencies tests/test_tutorial/test_testing_dependencies tests/test_ws_dependencies.py
- **16** t+86.5 [1.372/2.3] 7800tok
  - $ timeout 100 sh -c 'python /tmp/repro.py; python -m pytest tests/test_ws_dependencies.py -x -q -p no:cacheprovider'
  - → exit=0: is_coroutine_callable: False is_gen_callable: False is_async_gen_callable: False ... [100%] 3 passed in 0.39s
- **17** t+90.2 [0.66/0.0] 7942tok
  - $ git status --short && git diff --stat
  - → exit=0: M fastapi/dependencies/models.py fastapi/dependencies/models.py | 12 ++++++------ 1 file changed, 6 insertions(+), 6 deletions(-)
- **18** t+90.9 [0.308/0.0] 8044tok
  - submit_patch()
  - → ok: {'patch_size': 2853, 'files_changed': 1}
- **19** t+91.2 [0.283/None] 8090tok fin=stop {no-tool-call}
  - thought: <|channel>thought <channel|>
  - (no tool call)
  - → text: 
