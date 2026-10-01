# fastapi_14258 — FAILED · wrong-fix (target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix (target tests fail)
- budget: tool calls counted 20 / emitted 22 (malformed 0) · LLM calls 23 · wall 76.5s (LLM 59.0s, tools 6.4s)
- context: max prompt 12479 tok · max completion 407 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 8 · edits 2/4 ok · tests run 2 (2 after last edit) · max identical streak 1
- near-duplicate consecutive calls 3 · scratch scripts written before the first edit 2
- visible reasoning in 1/23 responses · agent tool results with env errors: 0
- command mix: read_file=6, edit=4, search=3, write-scratch=2, test=2, run-script=1, compile=1, get_status=1, git-status=1, submit_patch=1
- files: gold ['fastapi/routing.py'] (+4/-0) · agent ['fastapi/routing.py'] (+6/-0)
  - `fastapi/routing.py`: first seen call 1, read 1, edited 8, in patch True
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
index 16a89ef3..8764afb4 100644
--- a/fastapi/routing.py
+++ b/fastapi/routing.py
@@ -1263,6 +1263,10 @@ class APIRouter(routing.Router):
         router: Annotated["APIRouter", Doc("The `APIRouter` to include.")],
         *,
         prefix: Annotated[str, Doc("An optional path prefix for the router.")] = "",
+        # We need to check for circular references here.
+        # If router is self, it's a direct circular reference.
+        # For indirect circular references, we might need a more complex check.
+        # But the issue says "include router into itself", which usually means direct.
         tags: Annotated[
             Optional[list[Union[str, Enum]]],
             Doc(
@@ -1393,6 +1397,8 @@ class APIRouter(routing.Router):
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
fastapi/routing.py:1401: FastAPIError
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [2.982/0.0] 5350tok
  - $ grep -rn "include_router" --include=*.py . | head -20
  - → exit=0: ./docs_src/graphql_/tutorial001_py39.py:25:app.include_router(graphql_app, prefix="/graphql") ./docs_src/bigger_applications/app_an_py39/main.py:10:app.include_router(users.router) ./docs_src/bigger_applications/app_an_py39/main.py:11:app.include_router(items.router) ./docs_src/bigger_applications/app_an_py39/main.py:12:app.include_router( ./docs_src/bigger_applications/app_py39/main.py:10:app.include_router(users.router) ./docs_src/bigger_applications/app_py39/main.py:11:app …[+214 chars]
- **1** t+3.0 [1.026/0.0] 5973tok
  - read fastapi/routing.py L1261-
  - → ok: 150 lines TRUNCATED
- **2** t+4.0 [3.241/0.8] 7631tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, APIRouter app = FastAPI() router = APIRouter() try: router.include_router(router) print("Failed to raise error") except Exception as e: print(f"Caught expected error: {e}") EOF timeout 20 python /tmp/repro.py
  - → exit=0: Failed to raise error
- **3** t+8.1 [1.052/0.0] 7782tok
  - read fastapi/routing.py L1411-1460
  - → ok: 50 lines
- **4** t+9.2 [1.322/0.0] 8435tok
  - read fastapi/routing.py L1461-1480
  - → ok: 20 lines
- **5** t+10.5 [1.034/0.0] 8750tok
  - $ grep -rn "FastAPIError" fastapi/routing.py | head -20
  - → exit=0: 53: FastAPIError, 112: raise FastAPIError( 1406: raise FastAPIError(
- **6** t+11.6 [4.23/0.5] 8853tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, APIRouter app = FastAPI() router = APIRouter() try: router.include_router(router) print("Failed to raise error") except Exception as e: print(f"Caught expected error: {e}") router2 = APIRouter() router3 = APIRouter() router2.include_router(router3) try: router3.include_router(router2) print("Failed …[+160 chars]
  - → exit=0: Failed to raise error Failed to raise error on circular reference
- **7** t+16.3 [1.036/0.0] 9089tok
  - read fastapi/routing.py L1261-1270
  - → ok: 10 lines
- **8** t+17.3 [7.862/0.1] 9327tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' def include_router( self, router: Annotated["APIRouter", Doc("The `APIRouter` to include.")], *, prefix: Annotated[str, Doc("An optional path prefix for the router.")] = "", OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' def include_router( self, router: Annotated["APIRouter", Doc("The `APIRouter` to …[+718 chars]
  - → exit=0: edited
- **9** t+25.2 [0.939/0.0] 9714tok
  - read fastapi/routing.py L1271-1280
  - → ok: 10 lines
- **10** t+26.2 [6.88/0.1] 9943tok {tool-error}
  - $ cat > /tmp/old.txt <<'OLD_EOF' if prefix: assert prefix.startswith("/"), "A path prefix must start with '/'" assert not prefix.endswith("/"), ( "A path prefix must not end with '/', as the routes will start with '/'" ) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if router is self: raise FastAPIError("You …[+608 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 2 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 2 times: re-read the lines and copy them exactly
- **11** t+33.2 [1.098/0.0] 10400tok
  - read fastapi/routing.py L1390-1410
  - → ok: 21 lines
- **12** t+34.3 [9.529/0.1] 10760tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' if prefix: assert prefix.startswith("/"), "A path prefix must start with '/'" assert not prefix.endswith("/"), ( "A path prefix must not end with '/', as the routes will start with '/'" ) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if router is self: raise FastAPIError("You …[+1058 chars]
  - → exit=0: Matches found at: [37386, 53759]
- **13** t+43.9 [7.761/0.1] 11223tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' if prefix: assert prefix.startswith("/"), "A path prefix must start with '/'" assert not prefix.endswith("/"), ( "A path prefix must not end with '/', as the routes will start with '/'" ) else: for r in router.routes: OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if r …[+708 chars]
  - → exit=0: edited
- **14** t+51.7 [0.699/0.5] 11591tok
  - $ timeout 20 python /tmp/repro.py
  - → exit=0: Caught expected error: You cannot include a router into itself Failed to raise error on circular reference
- **15** t+52.9 [0.673/0.1] 11680tok
  - $ python -m py_compile fastapi/routing.py
  - → exit=0: 
- **16** t+53.7 [0.879/0.0] 11746tok
  - $ grep -rln "include_router" tests | head -10
  - → exit=0: tests/test_empty_router.py tests/test_dependency_overrides.py tests/test_router_prefix_with_template.py tests/test_default_response_class.py tests/test_security_oauth2_authorization_code_bearer_scopes_openapi.py tests/test_router_redirect_slashes.py tests/test_additional_response_extra.py tests/test_custom_route_class.py tests/test_generate_unique_id_function.py tests/test_include_route.py
- **17** t+54.6 [1.134/2.3] 11955tok
  - $ timeout 100 python -m pytest tests/test_empty_router.py -x -q -p no:cacheprovider
  - → exit=0: .. [100%] 2 passed in 0.37s
- **18** t+58.0 [1.2/1.8] 12060tok
  - $ timeout 100 python -m pytest tests/test_router_prefix_with_template.py -x -q -p no:cacheprovider
  - → exit=0: . [100%] 1 passed in 0.40s
- **19** t+61.0 [0.35/0.0] 12169tok
  - get_status()
  - → ok: {'tool_calls_used': 19, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 21, 'max_tool_calls': 40, 'time_seconds_remaining': 298.66138902600005, 'max_time_minutes': 6, 'agent_elapsed_seconds': 61.3386120629998, 'max_turns': 60, 'command_timeout_seconds': 120}
- **20** t+61.3 [0.705/0.0] 12332tok
  - $ git status --short && git diff --stat
  - → exit=0: M fastapi/routing.py fastapi/routing.py | 6 ++++++ 1 file changed, 6 insertions(+)
- **21** t+62.1 [0.325/0.0] 12428tok
  - submit_patch()
  - → ok: {'patch_size': 1125, 'files_changed': 1}
- **22** t+62.4 [3.01/None] 12479tok fin=stop {no-tool-call}
  - thought: I have fixed the issue where including a router into itself did not raise a clear error. I added a check at the beginning of the `include_router` method in `fastapi/routing.py` to detect if the router being included is the same as the current router, and if so, raise a `FastAPIError` with the message `"You cannot include a router into itself"`. I verified the fix with a reprodu …[+170 chars]
  - (no tool call)
  - → text: 
