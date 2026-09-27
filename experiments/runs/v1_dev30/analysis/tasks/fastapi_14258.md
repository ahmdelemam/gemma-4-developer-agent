# fastapi_14258 — FAILED · budget-exhausted-before-edit (time-limit)

- repo `fastapi/fastapi` · end `time-limit` · error: Agent exceeded session timeout (6 min)
- labels: budget-exhausted-before-edit (time-limit), command-timeout
- budget: tool calls counted 5 / emitted 5 (malformed 0) · LLM calls 5 · wall 363.6s (LLM 12.5s, tools 240.8s)
- context: max prompt 7574 tok · max completion 131 · compactions 0 · nudges 0 · no-tool turns 0 · length stops 0
- work: first edit at call None · edits 0/0 ok · tests run 0 (0 after last edit) · max identical streak 1
- visible reasoning in 0/5 responses · agent tool results with env errors: 0
- command mix: write-scratch=3, search=1, read_file=1
- files: gold ['fastapi/routing.py'] (+4/-0) · agent [] (+0/-0)
  - `fastapi/routing.py`: first seen call 0, read 1, edited None, in patch False
- hidden tests: no summary · target tests (added by test_patch): 1 · failed target 0 · failed other 0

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
(empty)
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [2.746/0.0] 5081tok
  - $ grep -rn "include_router" fastapi/ | head -20
  - → exit=0: fastapi/applications.py:1339: def include_router( fastapi/applications.py:1378: app.include_router( fastapi/applications.py:1419: app.include_router( fastapi/applications.py:1445: app.include_router( fastapi/applications.py:1473: app.include_router( fastapi/applications.py:1528: app.include_router(users_router) fastapi/applications.py:1531: self.router.include_router( fastapi/routing.py:736: app.include_router(router) fastapi/routing.py:1240: app.include_router(router) fastap …[+117 chars]
- **1** t+2.8 [0.97/0.0] 5580tok
  - read fastapi/routing.py L1261-
  - → ok: 150 lines TRUNCATED
- **2** t+3.7 [3.71/120.4] 7238tok {tool-error, timeout}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import APIRouter, FastAPI app = FastAPI() router = APIRouter() @router.get("/test") def test(): return {"hello": "world"} try: router.include_router(router) print("Successfully included router into itself (this should not happen)") except Exception as e: print(f"Caught expected error: {e}") EOF python /tmp/repro.py
  - → error: TimeoutExceeded: Command timed out after 120 seconds
- **3** t+127.9 [2.627/120.4] 7415tok {tool-error, timeout}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import APIRouter, FastAPI app = FastAPI() router = APIRouter() @router.get("/test") def test(): return {"hello": "world"} print("Attempting to include router into itself...") router.include_router(router) print("Successfully included router into itself!") EOF python /tmp/repro.py
  - → error: TimeoutExceeded: Command timed out after 120 seconds
- **4** t+250.9 [2.451/None] 7574tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import APIRouter, FastAPI router = APIRouter() @router.get("/test") def test(): return {"hello": "world"} print("Attempting to include router into itself...") router.include_router(router) print("Done!") EOF python /tmp/repro.py
  - → no-result: (no tool result recorded: budget/time ended the task)
