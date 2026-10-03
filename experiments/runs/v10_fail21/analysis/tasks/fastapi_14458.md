# fastapi_14458 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, compacted x3, undeclared-tool-call
- budget: tool calls counted 17 / emitted 18 (malformed 0) · LLM calls 22 · wall 249.6s (LLM 163.0s, tools 22.5s)
- context: max prompt 17043 tok · max completion 2085 · compactions 3 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 10 · edits 3/3 ok · tests run 3 (3 after last edit) · max identical streak 1
- near-duplicate consecutive calls 2 · scratch scripts written before the first edit 1
- compaction summaries built from agent history: 2/3
- thinking: 17/22 model calls carried thoughts · 5645 completion tokens on those calls
- visible reasoning in 17/19 responses · agent tool results with env errors: 0
- command mix: read_file=5, run-script=3, edit=3, test=3, run_skill_script=2, write-scratch=1, submit_patch=1
- files: gold ['fastapi/dependencies/models.py'] (+6/-1) · agent ['fastapi/dependencies/models.py'] (+6/-0)
  - `fastapi/dependencies/models.py`: first seen call 1, read 1, edited 10, in patch True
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
- **0** t+0.0 [4.188/0.7] 6360tok {undeclared-tool}
  - run_skill_script({"args": ["`is_coroutine_callable`", "`is_async_gen_callable`", "`is_gen_callable`"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 53 source files, 433 test files (paths relative to the repo root); terms: callable, coroutine, gen, is_async_gen_callable, is_coroutine_callable, is_gen_callable\nSource …[+1942 chars]
- **1** t+4.9 [1.4/0.0] 7247tok
  - read fastapi/dependencies/models.py L100-170
  - → ok: 71 lines
- **2** t+6.3 [16.467/1.4] 8253tok {tool-error}
  - thought: The issue is that when a class is used as a dependency and it has a `__call__` method that is a coroutine or generator, the class itself is mistakenly treated as a coroutine or generator. Looking at `is_gen_callable`, `is_async_gen_callable`, and `is_coroutine_callable` in `fastapi/dependencies/models.py`, they all check for `__call__` on the callable. If `self.call` is a class …[+1390 chars]
  - $ cat > /tmp/repro.py <<'EOF' import asyncio from fastapi import FastAPI, Depends from fastapi.testclient import TestClient import inspect app = FastAPI() class AsyncCallDep: async def __call__(self): return "hello" @app.get("/") async def root(dep: AsyncCallDep = Depends(AsyncCallDep)): return dep client = TestClient(app) def test_repro(): # This should …[+347 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_2b9c52d9-4a6_4k4cekuc/tmp/repro.py", line 26, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_2b9c52d9-4a6_4k4cekuc/tmp/repro.py", line 21, in test_repro response = client.get("/") File "/tmp/swegemma_sandbox_2b9c52d9-4a6_4k4cekuc/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensi …[+29 chars]
- **3** t+24.2 [3.643/0.7] 12981tok {tool-error}
  - thought: The traceback is truncated, but it's failing. Let's see the full traceback.
  - $ timeout 20 python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_2b9c52d9-4a6_4k4cekuc/tmp/repro.py", line 26, in <module> test_repro() ~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_2b9c52d9-4a6_4k4cekuc/tmp/repro.py", line 21, in test_repro response = client.get("/") File "/tmp/swegemma_sandbox_2b9c52d9-4a6_4k4cekuc/venv/lib/python3.13/site-packages/starlette/testclient.py", line 473, in get return super().get( ~~~~~~~~~~~^ url, ^^^^ ...<6 lines>... extensions=extensi …[+29 chars]
- **4** t+28.5 [6.341/0.7] 17043tok
  - thought: The traceback is still truncated at the end. Let me try to run it and pipe to a file, or just use a simpler repro that doesn't use TestClient if possible, or just look at the end of the traceback. Actually, I can just use `pytest` or run the script and let it fail, but the output is being truncated by the environment. Let's try to use `run_command` with `python3 /tmp/repro.py 2>&1 | tail -n 20`.
  - $ python3 /tmp/repro.py 2>&1 | tail -n 20
  - → exit=0: await self.app(scope, receive, send) File "/tmp/swegemma_sandbox_2b9c52d9-4a6_4k4cekuc/workspace/fastapi/routing.py", line 119, in app await wrap_app_handling_exceptions(app, request)(scope, receive, send) File "/tmp/swegemma_sandbox_2b9c52d9-4a6_4k4cekuc/venv/lib/python3.13/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app raise exc File "/tmp/swegemma_sandbox_2b9c52d9-4a6_4k4cekuc/venv/lib/python3.13/site-packages/starlette/_exception_handler.py", line …[+190 chars]
  ── compaction-summary-request @call 5
     summary the model will continue from: The provided text is not a conversation history but rather the initial prompt for a software engineering task. Therefore, no decisions have been made, and no interaction has occurred yet. **Summary of the Task:** * **Issue:** A regression was introduced in FastAPI 0.123.6 where classes used as dependencies that implement a `__call__` method (which is a coroutine or generator) are incorrectly identified as coroutines/generators themselves, rather than the instances of those classes. * **Required Fix:** Update the functions `is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable` to verify if the callable is a class before inspecting its `__call__` method. *  …[+111 chars]
  ── context-reset (post-compaction) @call 6
- **6** t+53.0 [11.649/0.7] 13140tok {undeclared-tool}
  - thought: Aha! `TypeError: object AsyncCallDep can't be used in 'await' expression`. This confirms the issue. `AsyncCallDep` is a class. FastAPI thinks it's a coroutine because `AsyncCallDep.__call__` is a coroutine function. So it does `await AsyncCallDep()`. But `AsyncCallDep()` returns an instance of `AsyncCallDep`, and the instance itself is not awaitable (even though it has an `__ca …[+174 chars]
  - run_skill_script({"args": ["\"is_coroutine_callable\"", "\"is_async_gen_callable\"", "\"is_gen_callable\""], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nEarlier searches in this task: is_coroutine_callable is_async_gen_callable is_gen_callable\nfind_code: 53 source files, 433 test files (paths relative to the repo root); terms: call …[+2034 chars]
- **7** t+65.4 [2.114/0.0] 14210tok {repeat#2}
  - thought: The functions are in `fastapi/dependencies/models.py`. Let's examine them.
  - read fastapi/dependencies/models.py L100-170
  - → ok: 71 lines
- **8** t+67.5 [50.73/0.0] 15241tok
  - thought: The logic in `is_gen_callable`, `is_async_gen_callable`, and `is_coroutine_callable` all follow a similar pattern: 1. Check if `self.call` itself is a generator/async-gen/coroutine function. 2. Check if `self.call.__call__` is a generator/async-gen/coroutine function. If `self.call` is a class, `self.call` is not a generator/async-gen/coroutine function. But `self.call.__call__ …[+5932 chars]
  - read fastapi/dependencies/models.py L1-50
  - → ok: 50 lines
  ── compaction-summary-request @call 9
     summary the model will continue from: The conversation involves an AI agent tasked with fixing a regression in FastAPI 0.123.6. **Key Information:** * **The Issue:** Classes used as dependencies that implement a `__call__` method (as a coroutine or generator) are being incorrectly identified as coroutine/generator callables themselves. This happens because FastAPI's check logic inspects the `__call__` method of the class, whereas only an *instance* of that class would actually return a coroutine/generator when called. * **Affected Components:** The functions `is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable` in `fastapi/dependencies/models.py`. * **Proposed Solution:** Modify these functi …[+569 chars]
  ── context-reset (post-compaction) @call 10
- **10** t+135.2 [12.792/0.1] 8600tok
  - thought: Yes, `import inspect` is there. Now I will apply the fixes. I'll do them one by one or in a few blocks. First, `is_gen_callable`.
  - $ cat > /tmp/old.txt <<'OLD_EOF' if inspect.isgeneratorfunction( _impartial(self.call) ) or inspect.isgeneratorfunction(_unwrapped_call(self.call)): return True dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if inspect.isgeneratorfunction( _impa …[+657 chars]
  - → exit=0: edited, compiles
- **11** t+148.1 [8.581/0.1] 9038tok
  - thought: Now `is_async_gen_callable`.
  - $ cat > /tmp/old.txt <<'OLD_EOF' if inspect.isasyncgenfunction( _impartial(self.call) ) or inspect.isasyncgenfunction(_unwrapped_call(self.call)): return True dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if inspect.isasyncgenfunction( _imparti …[+653 chars]
  - → exit=0: edited, compiles
- **12** t+156.7 [8.51/0.1] 9449tok
  - thought: Now `is_coroutine_callable`.
  - $ cat > /tmp/old.txt <<'OLD_EOF' if inspect.isroutine(_unwrapped_call(self.call)) and iscoroutinefunction( _unwrapped_call(self.call) ): return True dunder_call = getattr(_impartial(self.call), "__call__", None) # noqa: B004 OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if inspect.isroutine(_unwrapped_call(self.call)) and iscorout …[+633 chars]
  - → exit=0: edited, compiles
- **13** t+165.3 [1.386/0.7] 9855tok {repeat#2}
  - thought: Now that I've applied the fixes, let's verify with the reproduction script.
  - $ timeout 20 python /tmp/repro.py
  - → exit=0: Response: {}
- **14** t+167.4 [3.941/0.0] 9943tok {repeat#3}
  - thought: The reproduction script now passes! Let's double check if I missed anything. The issue mentioned: "So, to fix this we need to check if the callable is class before inspecting its `dunder_call` in `is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable`." I have added `if inspect.isclass(self.call): return False` before the `dunder_call` check in all three functio …[+79 chars]
  - read fastapi/dependencies/models.py L100-170
  - → ok: 71 lines
- **15** t+171.4 [2.297/0.0] 11039tok
  - thought: Wait, I see that `is_coroutine_callable` was truncated in the `read_file` output. Let me check the end of it.
  - read fastapi/dependencies/models.py L160-188
  - → ok: 29 lines
- **16** t+173.7 [1.77/10.7] 11539tok {undeclared-tool}
  - thought: Everything looks correct. Now I'll run the verification script.
  - run_skill_script({"args": ["/tmp/repro.py"], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: fastapi/dependencies/models.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nResponse: {}\nTests: tests/test_jsonable_encoder.py, tests/test_application.py, tests/test_tutor …[+2324 chars]
- **17** t+186.1 [12.529/2.1] 12528tok
  - thought: Wait, the verify script says there are PROBLEMS. `PROBLEMS: 84 test(s) pass on the original code but FAIL with your change: tests/test_tutorial/test_security/test_tutorial005.py::test_login_incorrect_password[tutorial005], ...` But the error is `ModuleNotFoundError: No module named 'pwdlib'`. This looks like an environment issue, not a regression caused by my change. Let's look …[+1149 chars]
  - $ pytest tests/test_dependency_wrapped.py tests/test_dependency_overrides.py
  - → exit=0: ============================= test session starts ============================== platform linux -- Python 3.13.15, pytest-9.0.1, pluggy-1.6.0 rootdir: /tmp/swegemma_sandbox_2b9c52d9-4a6_4k4cekuc/workspace configfile: pytest.ini (WARNING: ignoring pytest config in pyproject.toml!) plugins: inline-snapshot-0.31.1, httpbin-2.1.0, typeguard-4.6.0, langsmith-0.12.1 collected 60 items tests/test_dependency_wrapped.py ............................ [ 46%] tests/test_dependency_overrid …[+126 chars]
- **18** t+200.7 [1.865/4.5] 13285tok {tool-error}
  - thought: These passed. Now let's run `tests/test_tutorial/test_security/test_tutorial005.py`.
  - $ pytest tests/test_tutorial/test_security/test_tutorial005.py
  - → error: CommandError: ============================= test session starts ============================== platform linux -- Python 3.13.15, pytest-9.0.1, pluggy-1.6.0 rootdir: /tmp/swegemma_sandbox_2b9c52d9-4a6_4k4cekuc/workspace configfile: pytest.ini (WARNING: ignoring pytest config in pyproject.toml!) plugins: inline-snapshot-0.31.1, httpbin-2.1.0, typeguard-4.6.0, langsmith-0.12.1 collected 114 items tests/test_tutorial/test_security/test_tutorial005.py EEEEEEEEEEEEEEEEEE [ 15%] EEE …[+29 chars]
- **19** t+207.0 [4.832/0.0] 16824tok
  - thought: The errors in `tests/test_tutorial/test_security/test_tutorial005.py` are definitely not caused by my change. They are `ModuleNotFoundError: No module named 'pwdlib'`, which means a dependency is missing in the test environment. Since the reproduction script passes and the other relevant tests pass, I'm confident in the fix. I'll call submit_patch now.
  - submit_patch()
  - → ok: {'patch_size': 1325, 'files_changed': 1}
  ── compaction-summary-request @call 20
     summary the model will continue from: The conversation follows an AI agent resolving a regression in FastAPI 0.123.6 regarding how classes used as dependencies are handled. **Key Information:** * **The Problem:** Classes that implement a `__call__` method (acting as a coroutine or generator) were being incorrectly identified as coroutine/generator callables themselves. This led to a `TypeError` because FastAPI would attempt to `await` the result of the class call (which is an instance of the class) rather than treating it as a standard callable. * **Root Cause:** The properties `is_coroutine_callable`, `is_async_gen_callable`, and `is_gen_callable` in `fastapi/dependencies/models.py` were inspecting the `__ca …[+760 chars]
  ── context-reset (post-compaction) @call 21
- **21** t+230.4 [7.985/None] 8278tok fin=stop {no-tool-call}
  - thought: The patch has been submitted. <|channel>thought The issue was that FastAPI was incorrectly treating classes with a `__call__` method as coroutine or generator callables if they were used as dependencies. This happened because the code was inspecting the `__call__` attribute without checking if the object was a class. I fixed this by adding a check `if inspect.isclass(self.call) …[+439 chars]
  - (no tool call)
  - → text: 
