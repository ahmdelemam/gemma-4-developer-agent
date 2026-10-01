# fastapi_14258 — FAILED · wrong-fix (target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix (target tests fail), undeclared-tool-call
- budget: tool calls counted 17 / emitted 19 (malformed 0) · LLM calls 20 · wall 60.9s (LLM 44.1s, tools 5.7s)
- context: max prompt 12292 tok · max completion 536 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 12 · edits 1/1 ok · tests run 2 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 4 · scratch scripts written before the first edit 1
- visible reasoning in 1/20 responses · agent tool results with env errors: 0
- command mix: read_file=8, test=2, search=2, run_skill_script=1, write-scratch=1, edit=1, run-script=1, compile=1, get_status=1, submit_patch=1
- files: gold ['fastapi/routing.py'] (+4/-0) · agent ['fastapi/routing.py'] (+2/-0)
  - `fastapi/routing.py`: first seen call 1, read 1, edited 12, in patch True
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
index 16a89ef3..a6193b40 100644
--- a/fastapi/routing.py
+++ b/fastapi/routing.py
@@ -1393,6 +1393,8 @@ class APIRouter(routing.Router):
         app.include_router(internal_router)
         ```
         """
+        if router is self:
+            raise FastAPIError("You cannot include a router into itself")
         if prefix:
             assert prefix.startswith("/"), "A path prefix must start with '/'"
             assert not prefix.endswith("/"), (

```
## Hidden-test failure excerpt
```text
_________________________ test_router_circular_import __________________________
>           router.include_router(router)
tests/test_router_circular_import.py:12: 
>           raise FastAPIError("You cannot include a router into itself")
E           fastapi.exceptions.FastAPIError: You cannot include a router into itself
fastapi/routing.py:1397: FastAPIError
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [3.922/0.7] 6421tok {undeclared-tool}
  - run_skill_script({"args": ["router", "include_router", "circular reference"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': 'Your edits so far: none\nfind_code: 48 source files, 552 test files (paths relative to the repo root); terms: circular, include, include_router, reference, router\nSource files (best first):\n1. fastapi/rou …[+2038 chars]
- **1** t+4.6 [1.418/0.0] 7356tok
  - read fastapi/routing.py L1261-1280
  - → ok: 20 lines
- **2** t+6.1 [1.138/0.0] 7666tok
  - read fastapi/routing.py L1281-1310
  - → ok: 30 lines
- **3** t+7.2 [1.091/0.0] 8073tok
  - read fastapi/routing.py L1311-1350
  - → ok: 40 lines
- **4** t+8.3 [1.134/0.0] 8570tok
  - read fastapi/routing.py L1351-1400
  - → ok: 50 lines
- **5** t+9.5 [1.188/0.0] 9127tok
  - read fastapi/routing.py L1401-1450
  - → ok: 50 lines
- **6** t+10.7 [3.784/1.2] 9718tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import APIRouter, FastAPI import pytest def test_circular_router(): app = FastAPI() router = APIRouter() try: router.include_router(router) except Exception as e: print(f"Caught expected error: {e}") return print("Failed to raise error when including router into itself") exit(1) if __name …[+70 chars]
  - → error: CommandError: Failed to raise error when including router into itself [exit=1] Failed to raise error when including router into itself
- **7** t+15.7 [1.141/0.0] 9941tok
  - read fastapi/routing.py L1390-1410
  - → ok: 21 lines
- **8** t+16.8 [1.118/0.0] 10265tok
  - $ grep -n "FastAPIError" fastapi/routing.py | head -n 20
  - → exit=0: 53: FastAPIError, 112: raise FastAPIError( 1406: raise FastAPIError(
- **9** t+18.0 [0.907/0.0] 10364tok
  - read fastapi/routing.py L40-60
  - → ok: 21 lines
- **10** t+18.9 [3.572/0.5] 10625tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import APIRouter, FastAPI def test_circular_router(): router = APIRouter() print("Attempting to include router into itself...") try: router.include_router(router) print("Failed: No error raised") except Exception as e: print(f"Caught error: {type(e).__name__}: {e}") if __name__ == "__main__": …[+49 chars]
  - → exit=0: Attempting to include router into itself... Failed: No error raised
- **11** t+23.0 [1.139/0.0] 10820tok {repeat#2}
  - read fastapi/routing.py L1390-1410
  - → ok: 21 lines
- **12** t+24.1 [12.515/0.1] 11144tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' """ Include another `APIRouter` in the same current `APIRouter`. Read more about it in the [FastAPI docs for Bigger Applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/). ## Example ```python from fastapi import APIRouter, FastAPI app = FastAPI() intern …[+1452 chars]
  - → exit=0: edited
- **13** t+36.7 [0.928/0.5] 11714tok
  - $ python3 /tmp/repro.py
  - → exit=0: Attempting to include router into itself... Caught error: FastAPIError: You cannot include a router into itself
- **14** t+38.1 [0.7/0.1] 11796tok
  - $ python -m py_compile fastapi/routing.py
  - → exit=0: 
- **15** t+38.9 [0.74/0.0] 11855tok
  - $ grep -rln "include_router" tests | head -3
  - → exit=0: tests/test_empty_router.py tests/test_dependency_overrides.py tests/test_router_prefix_with_template.py
- **16** t+39.7 [1.387/2.6] 11956tok
  - $ timeout 100 sh -c 'python /tmp/repro.py; python -m pytest tests/test_empty_router.py -x -q -p no:cacheprovider'
  - → exit=0: Attempting to include router into itself... Caught error: FastAPIError: You cannot include a router into itself .. [100%] 2 passed in 0.39s
- **17** t+43.7 [0.356/0.0] 12093tok
  - get_status()
  - → ok: {'tool_calls_used': 17, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 23, 'max_tool_calls': 40, 'time_seconds_remaining': 315.917291813, 'max_time_minutes': 6, 'agent_elapsed_seconds': 44.08270898600017, 'max_turns': 60, 'command_timeout_seconds': 120}
- **18** t+44.1 [0.368/0.0] 12247tok
  - submit_patch()
  - → ok: {'patch_size': 512, 'files_changed': 1}
- **19** t+44.5 [5.535/None] 12292tok fin=stop {no-tool-call}
  - thought: The issue was that `APIRouter.include_router` did not check if a router was being included into itself, which could lead to infinite loops or unexpected behavior. I have added a check to raise a `FastAPIError` when this occurs. 1. **Reproduced the issue**: Created a script `repro.py` that attempted to call `router.include_router(router)`, confirming that no error was raised. 2. …[+506 chars]
  - (no tool call)
  - → text: 
