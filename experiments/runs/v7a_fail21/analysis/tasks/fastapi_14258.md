# fastapi_14258 — FAILED · wrong-fix (target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix (target tests fail)
- budget: tool calls counted 18 / emitted 19 (malformed 0) · LLM calls 20 · wall 64.4s (LLM 48.9s, tools 4.9s)
- context: max prompt 13199 tok · max completion 326 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 9 · edits 1/3 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 3 · scratch scripts written before the first edit 2
- visible reasoning in 1/20 responses · agent tool results with env errors: 0
- command mix: read_file=5, search=4, edit=3, write-scratch=2, compile=1, run-script=1, test=1, git-status=1, submit_patch=1
- files: gold ['fastapi/routing.py'] (+4/-0) · agent ['fastapi/routing.py'] (+3/-1)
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
index 16a89ef3..1fae9d10 100644
--- a/fastapi/routing.py
+++ b/fastapi/routing.py
@@ -1398,7 +1398,9 @@ class APIRouter(routing.Router):
             assert not prefix.endswith("/"), (
                 "A path prefix must not end with '/', as the routes will start with '/'"
             )
-        else:
+        if router is self:
+            raise FastAPIError("You cannot include a router into itself")
+        if not prefix:
             for r in router.routes:
                 path = getattr(r, "path")  # noqa: B009
                 name = getattr(r, "name", "unknown")

```
## Hidden-test failure excerpt
```text
_________________________ test_router_circular_import __________________________
>           router.include_router(router)
tests/test_router_circular_import.py:12: 
>           raise FastAPIError("You cannot include a router into itself")
E           fastapi.exceptions.FastAPIError: You cannot include a router into itself
fastapi/routing.py:1402: FastAPIError
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [3.132/0.0] 5587tok
  - $ grep -rn "include_router" --include=*.py . | head -20
  - → exit=0: ./docs_src/graphql_/tutorial001_py39.py:25:app.include_router(graphql_app, prefix="/graphql") ./docs_src/bigger_applications/app_an_py39/main.py:10:app.include_router(users.router) ./docs_src/bigger_applications/app_an_py39/main.py:11:app.include_router(items.router) ./docs_src/bigger_applications/app_an_py39/main.py:12:app.include_router( ./docs_src/bigger_applications/app_py39/main.py:10:app.include_router(users.router) ./docs_src/bigger_applications/app_py39/main.py:11:app …[+214 chars]
- **1** t+3.2 [1.05/0.0] 6210tok
  - read fastapi/routing.py L1261-
  - → ok: 150 lines TRUNCATED
- **2** t+4.2 [3.287/0.8] 7868tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, APIRouter app = FastAPI() router = APIRouter() try: router.include_router(router) print("Failed: Router included into itself without error") except Exception as e: print(f"Caught expected error: {e}") EOF python3 /tmp/repro.py
  - → exit=0: Failed: Router included into itself without error
- **3** t+8.3 [1.06/0.0] 8025tok
  - read fastapi/routing.py L1411-1450
  - → ok: 40 lines
- **4** t+9.4 [1.156/0.0] 8524tok
  - read fastapi/routing.py L1451-1470
  - → ok: 20 lines
- **5** t+10.6 [1.171/0.0] 8903tok
  - read fastapi/routing.py L1261-1420
  - → ok: 150 lines TRUNCATED
- **6** t+11.7 [2.319/0.0] 10570tok
  - $ grep -n "class FastAPIError" fastapi/exceptions.py || grep -n "class FastAPIError" fastapi/routing.py || grep -rn "FastAPIError" . | head -10
  - → exit=0: 161:class FastAPIError(RuntimeError):
- **7** t+14.1 [0.74/0.0] 10680tok
  - $ grep -n "class FastAPIError" fastapi/exceptions.py
  - → exit=0: 161:class FastAPIError(RuntimeError):
- **8** t+14.8 [2.545/0.5] 10761tok {repeat#2}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, APIRouter app = FastAPI() router = APIRouter() try: router.include_router(router) print("Failed: Router included into itself without error") except Exception as e: print(f"Caught expected error: {e}") EOF python3 /tmp/repro.py
  - → exit=0: Failed: Router included into itself without error
- **9** t+17.8 [6.947/0.1] 10918tok {tool-error}
  - $ cat > /tmp/old.txt <<'OLD_EOF' if prefix: assert prefix.startswith("/"), "A path prefix must start with '/'" assert not prefix.endswith("/"), ( "A path prefix must not end with '/', as the routes will start with '/'" ) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if prefix: assert prefix.startswith("/"), …[+608 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 2 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 2 times: re-read the lines and copy them exactly
- **10** t+24.9 [1.194/0.0] 11375tok
  - read fastapi/routing.py L1261-1300
  - → ok: 40 lines
- **11** t+26.1 [7.688/0.1] 11940tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' if prefix: assert prefix.startswith("/"), "A path prefix must start with '/'" assert not prefix.endswith("/"), ( "A path prefix must not end with '/', as the routes will start with '/'" ) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if prefix: assert prefix.startswith("/"), …[+718 chars]
  - → exit=0: 
- **12** t+33.8 [7.721/0.1] 12297tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' if prefix: assert prefix.startswith("/"), "A path prefix must start with '/'" assert not prefix.endswith("/"), ( "A path prefix must not end with '/', as the routes will start with '/'" ) else: for r in router.routes: OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if p …[+717 chars]
  - → exit=0: edited
- **13** t+41.6 [0.681/0.1] 12667tok
  - $ python -m py_compile fastapi/routing.py
  - → exit=0: 
- **14** t+42.4 [0.641/0.5] 12733tok
  - $ python3 /tmp/repro.py
  - → exit=0: Caught expected error: You cannot include a router into itself
- **15** t+43.5 [0.767/0.0] 12810tok
  - $ grep -rln "include_router" tests | head -3
  - → exit=0: tests/test_empty_router.py tests/test_dependency_overrides.py tests/test_router_prefix_with_template.py
- **16** t+44.3 [1.392/2.7] 12917tok
  - $ timeout 100 sh -c 'python /tmp/repro.py; python -m pytest tests/test_empty_router.py -x -q -p no:cacheprovider'
  - → exit=0: Caught expected error: You cannot include a router into itself .. [100%] 2 passed in 0.37s
- **17** t+48.5 [0.684/0.0] 13049tok
  - $ git status --short && git diff --stat
  - → exit=0: M fastapi/routing.py fastapi/routing.py | 4 +++- 1 file changed, 3 insertions(+), 1 deletion(-)
- **18** t+49.2 [0.355/0.0] 13149tok
  - submit_patch()
  - → ok: {'patch_size': 633, 'files_changed': 1}
- **19** t+49.6 [4.383/None] 13199tok fin=stop {no-tool-call}
  - thought: The issue was that `APIRouter.include_router` allowed a router to be included into itself, which could lead to infinite loops or other unexpected behavior. I added a check to ensure that if a router is being included into itself, a `FastAPIError` is raised with a clear error message: `"You cannot include a router into itself"`. I verified the fix with a reproduction script and  …[+364 chars]
  - (no tool call)
  - → text: 
