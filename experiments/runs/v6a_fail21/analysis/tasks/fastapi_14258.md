# fastapi_14258 — FAILED · wrong-fix (target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix (target tests fail)
- budget: tool calls counted 15 / emitted 17 (malformed 0) · LLM calls 18 · wall 53.5s (LLM 37.6s, tools 5.0s)
- context: max prompt 11112 tok · max completion 535 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 10 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 3 · scratch scripts written before the first edit 2
- visible reasoning in 1/18 responses · agent tool results with env errors: 0
- command mix: read_file=6, search=3, write-scratch=2, edit=1, compile=1, run-script=1, test=1, get_status=1, submit_patch=1
- files: gold ['fastapi/routing.py'] (+4/-0) · agent ['fastapi/routing.py'] (+2/-0)
  - `fastapi/routing.py`: first seen call 1, read 1, edited 10, in patch True
- hidden tests: {'failed': 1} · target tests (added by test_patch): 1 · failed target 1 · failed other 0
  - FAILED `tests/test_router_circular_import.py::test_router_circular_import` (target)

## Issue
```text
✨ Show a clear error on attempt to include router into itself

Previously discussed in https://github.com/fastapi/fastapi/discussions/11424 with the PR at https://github.com/fastapi/fastapi/pull/11425

Since I made modifications in the fork of the repo, the PR was automatically closed. This PR serves to add the circular reference check again. Discussed again in https://github.com/fastapi/fastapi/discussions/14251
```
## Gold patch
```diff
--- a/fastapi/routing.py
+++ b/fastapi/routing.py
@@ -1393,6 +1393,10 @@ def read_users():
         app.include_router(internal_router)
         ```
         """
+        assert self is not router, (
+            "Cannot include the same APIRouter instance into itself. "
+            "Did you mean to include a different router?"
+        )
         if prefix:
             assert prefix.startswith("/"), "A path prefix must start with '/'"
             assert not prefix.endswith("/"), (
```
## Hidden-test expectations (added test_patch lines that pin exact behavior)
```text
with pytest.raises(
match="Cannot include the same APIRouter instance into itself. Did you mean to include a different router?",
```
## Agent patch
```diff
diff --git a/fastapi/routing.py b/fastapi/routing.py
index 16a89ef3..4e6d3280 100644
--- a/fastapi/routing.py
+++ b/fastapi/routing.py
@@ -1393,6 +1393,8 @@ class APIRouter(routing.Router):
         app.include_router(internal_router)
         ```
         """
+        if router is self:
+            raise FastAPIError("Cannot include a router into itself")
         if prefix:
             assert prefix.startswith("/"), "A path prefix must start with '/'"
             assert not prefix.endswith("/"), (

```
## Hidden-test failure excerpt
```text
_________________________ test_router_circular_import __________________________
>           router.include_router(router)
tests/test_router_circular_import.py:12: 
>           raise FastAPIError("Cannot include a router into itself")
E           fastapi.exceptions.FastAPIError: Cannot include a router into itself
fastapi/routing.py:1397: FastAPIError
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [3.138/0.0] 5634tok
  - $ grep -rn "include_router" --include=*.py . | head -30
  - → exit=0: ./docs_src/graphql_/tutorial001_py39.py:25:app.include_router(graphql_app, prefix="/graphql") ./docs_src/bigger_applications/app_an_py39/main.py:10:app.include_router(users.router) ./docs_src/bigger_applications/app_an_py39/main.py:11:app.include_router(items.router) ./docs_src/bigger_applications/app_an_py39/main.py:12:app.include_router( ./docs_src/bigger_applications/app_py39/main.py:10:app.include_router(users.router) ./docs_src/bigger_applications/app_py39/main.py:11:app …[+215 chars]
- **1** t+3.2 [1.373/0.0] 6497tok
  - read fastapi/routing.py L1261-1310
  - → ok: 50 lines
- **2** t+4.6 [1.278/0.0] 7149tok
  - read fastapi/routing.py L1311-1350
  - → ok: 40 lines
- **3** t+5.8 [1.238/0.0] 7679tok
  - read fastapi/routing.py L1351-1400
  - → ok: 50 lines
- **4** t+7.1 [1.204/0.0] 8286tok
  - read fastapi/routing.py L1401-1450
  - → ok: 50 lines
- **5** t+8.3 [2.803/0.9] 8894tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import APIRouter, FastAPI app = FastAPI() router = APIRouter() try: router.include_router(router) print("Successfully included router into itself (this should have failed)") except Exception as e: print(f"Caught expected error: {e}") EOF python /tmp/repro.py
  - → exit=0: Successfully included router into itself (this should have failed)
- **6** t+12.0 [1.087/0.0] 9053tok
  - read fastapi/routing.py L1390-1410
  - → ok: 21 lines
- **7** t+13.1 [1.078/0.0] 9413tok
  - $ grep -n "FastAPIError" fastapi/routing.py | head -20
  - → exit=0: 53: FastAPIError, 112: raise FastAPIError( 1406: raise FastAPIError(
- **8** t+14.2 [0.875/0.0] 9516tok
  - read fastapi/routing.py L40-60
  - → ok: 21 lines
- **9** t+15.0 [2.597/0.5] 9786tok {repeat#2}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import APIRouter, FastAPI app = FastAPI() router = APIRouter() try: router.include_router(router) print("Successfully included router into itself (this should have failed)") except Exception as e: print(f"Caught expected error: {e}") EOF python /tmp/repro.py
  - → exit=0: Successfully included router into itself (this should have failed)
- **10** t+18.1 [12.232/0.1] 9945tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' """ Include another `APIRouter` in the same current `APIRouter`. Read more about it in the [FastAPI docs for Bigger Applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/). ## Example ```python from fastapi import APIRouter, FastAPI app = FastAPI() intern …[+1448 chars]
  - → exit=0: edited
- **11** t+30.4 [0.952/0.1] 10520tok
  - $ python -m py_compile fastapi/routing.py
  - → exit=0: 
- **12** t+31.5 [0.584/0.5] 10586tok
  - $ python /tmp/repro.py
  - → exit=0: Caught expected error: Cannot include a router into itself
- **13** t+32.5 [0.74/0.0] 10661tok
  - $ grep -rln "include_router" tests | head -3
  - → exit=0: tests/test_empty_router.py tests/test_dependency_overrides.py tests/test_router_prefix_with_template.py
- **14** t+33.3 [1.401/2.9] 10768tok
  - $ timeout 100 sh -c 'python /tmp/repro.py; python -m pytest tests/test_empty_router.py -x -q -p no:cacheprovider'
  - → exit=0: Caught expected error: Cannot include a router into itself .. [100%] 2 passed in 0.39s
- **15** t+37.6 [0.351/0.0] 10899tok
  - get_status()
  - → ok: {'tool_calls_used': 15, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 25, 'max_tool_calls': 40, 'time_seconds_remaining': 321.9934043779999, 'max_time_minutes': 6, 'agent_elapsed_seconds': 38.00659678200009, 'max_turns': 60, 'command_timeout_seconds': 120}
- **16** t+38.0 [0.392/0.0] 11062tok
  - submit_patch()
  - → ok: {'patch_size': 508, 'files_changed': 1}
- **17** t+38.4 [4.234/None] 11112tok fin=stop {no-tool-call}
  - thought: The issue was that an `APIRouter` could be included within itself without any error, which could lead to infinite recursion or other unexpected behaviors. I have added a check at the beginning of the `include_router` method in `fastapi/routing.py` to raise a `FastAPIError` if a router attempt to include itself. Verified the fix with a reproduction script and existing tests. ``` …[+348 chars]
  - (no tool call)
  - → text: 
