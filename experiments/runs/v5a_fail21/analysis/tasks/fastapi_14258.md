# fastapi_14258 — FAILED · wrong-fix (target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix (target tests fail), edit-failures x5, no-tests-after-last-edit, compacted x1
- budget: tool calls counted 36 / emitted 37 (malformed 0) · LLM calls 39 · wall 127.1s (LLM 104.7s, tools 5.0s)
- context: max prompt 14490 tok · max completion 324 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 13 · edits 5/10 ok · tests run 0 (0 after last edit) · max identical streak 1
- near-duplicate consecutive calls 5 · scratch scripts written before the first edit 4
- compaction summaries built from agent history: 0/1
- visible reasoning in 0/38 responses · agent tool results with env errors: 0
- command mix: read_file=11, edit=10, write-scratch=6, search=5, compile=3, run-script=1, submit_patch=1
- files: gold ['fastapi/routing.py'] (+4/-0) · agent ['fastapi/routing.py'] (+2/-0)
  - `fastapi/routing.py`: first seen call 1, read 1, edited 13, in patch True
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
- **0** t+0.0 [3.122/0.0] 5423tok
  - $ grep -rn "include_router" --include=*.py . | head -20
  - → exit=0: ./docs_src/graphql_/tutorial001_py39.py:25:app.include_router(graphql_app, prefix="/graphql") ./docs_src/bigger_applications/app_an_py39/main.py:10:app.include_router(users.router) ./docs_src/bigger_applications/app_an_py39/main.py:11:app.include_router(items.router) ./docs_src/bigger_applications/app_an_py39/main.py:12:app.include_router( ./docs_src/bigger_applications/app_py39/main.py:10:app.include_router(users.router) ./docs_src/bigger_applications/app_py39/main.py:11:app …[+214 chars]
- **1** t+3.2 [1.026/0.0] 6046tok
  - read fastapi/routing.py L1261-
  - → ok: 150 lines TRUNCATED
- **2** t+4.2 [4.021/0.8] 7704tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import APIRouter, FastAPI from fastapi.exceptions import FastAPIError app = FastAPI() router = APIRouter() try: router.include_router(router) print("Failed: Router included itself without error") except FastAPIError as e: print(f"Caught expected error: {e}") except Exception as e: print(f"Caught unexpected error: {type( …[+44 chars]
  - → exit=0: Failed: Router included itself without error
- **3** t+9.1 [1.072/0.0] 7893tok
  - read fastapi/routing.py L1411-1460
  - → ok: 50 lines
- **4** t+10.1 [1.326/0.0] 8546tok
  - read fastapi/routing.py L1461-1480
  - → ok: 20 lines
- **5** t+11.5 [0.921/0.0] 8861tok
  - $ grep -n "class APIRouter" fastapi/routing.py
  - → exit=0: 713:class APIRouter(routing.Router):
- **6** t+12.4 [0.922/0.0] 8945tok
  - read fastapi/routing.py L713-750
  - → ok: 38 lines
- **7** t+13.3 [3.517/0.5] 9413tok {repeat#2}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import APIRouter, FastAPI from fastapi.exceptions import FastAPIError app = FastAPI() router = APIRouter() try: router.include_router(router) print("Failed: Router included itself without error") except FastAPIError as e: print(f"Caught expected error: {e}") except Exception as e: print(f"Caught unexpected error: {type( …[+44 chars]
  - → exit=0: Failed: Router included itself without error
- **8** t+17.3 [0.782/0.0] 9602tok
  - $ grep -n "def include_router" fastapi/routing.py
  - → exit=0: 1261: def include_router(
- **9** t+18.1 [3.816/0.5] 9683tok
  - $ cat > /tmp/repro_circular.py <<'EOF' from fastapi import APIRouter, FastAPI from fastapi.exceptions import FastAPIError app = FastAPI() router1 = APIRouter() router2 = APIRouter() router1.include_router(router2) try: router2.include_router(router1) print("Failed: Circular reference not detected") except FastAPIError as e: print(f"Caught expected error: {e}") excep …[+114 chars]
  - → exit=0: Failed: Circular reference not detected
- **10** t+22.4 [3.342/0.5] 9896tok {repeat#3}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import APIRouter, FastAPI from fastapi.exceptions import FastAPIError app = FastAPI() router = APIRouter() try: router.include_router(router) print("Failed: Router included itself without error") except FastAPIError as e: print(f"Caught expected error: {e}") except Exception as e: print(f"Caught unexpected error: {type( …[+44 chars]
  - → exit=0: Failed: Router included itself without error
- **11** t+26.2 [0.966/0.0] 10085tok
  - $ grep -n "FastAPIError" fastapi/routing.py | head -20
  - → exit=0: 53: FastAPIError, 112: raise FastAPIError( 1406: raise FastAPIError(
- **12** t+27.2 [0.973/0.0] 10188tok
  - read fastapi/routing.py L1261-1265
  - → ok: 5 lines
- **13** t+28.2 [5.791/0.1] 10373tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' def include_router( self, router: Annotated["APIRouter", Doc("The `APIRouter` to include.")], *, OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' def include_router( self, router: Annotated["APIRouter", Doc("The `APIRouter` to include.")], *, # Add circular reference check here NEW_EOF python3 …[+305 chars]
  - → exit=0: edited
- **14** t+34.1 [0.672/0.1] 10666tok
  - $ python -m py_compile fastapi/routing.py
  - → exit=0: 
- **15** t+34.8 [5.079/0.1] 10732tok {tool-error}
  - $ cat > /tmp/old.txt <<'OLD_EOF' prefix: Annotated[str, Doc("An optional path prefix for the router.")] = "", OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' prefix: Annotated[str, Doc("An optional path prefix for the router.")] = "", # Add circular reference check here NEW_EOF python3 - <<'PY_EOF' import pathlib; p = pathlib.Path("fastapi/routing.py"); s = p.read_ …[+225 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 2 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 2 times: re-read the lines and copy them exactly
- **16** t+40.0 [1.018/0.0] 11108tok
  - read fastapi/routing.py L1261-1270
  - → ok: 10 lines
- **17** t+41.0 [5.138/0.0] 11336tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' # Add circular reference check here prefix: Annotated[str, Doc("An optional path prefix for the router.")] = "", OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' prefix: Annotated[str, Doc("An optional path prefix for the router.")] = "", OLD_EOF python3 - <<'PY_EOF' import pathlib; p = pathlib.Path("fastapi/routing.py"); s = p.read_ …[+225 chars]
  - → exit=0: [stderr] /bin/bash: line 13: warning: here-document at line 5 delimited by end-of-file (wanted `NEW_EOF')
- **18** t+46.2 [5.129/0.1] 11629tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' # Add circular reference check here prefix: Annotated[str, Doc("An optional path prefix for the router.")] = "", OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' prefix: Annotated[str, Doc("An optional path prefix for the router.")] = "", NEW_EOF python3 - <<'PY_EOF' import pathlib; p = pathlib.Path("fastapi/routing.py"); s = p.read_ …[+225 chars]
  - → exit=0: edited
- **19** t+51.4 [0.962/0.0] 11890tok
  - read fastapi/routing.py L1261-1300
  - → ok: 40 lines
- **20** t+52.4 [7.463/0.1] 12455tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' """ Include another `APIRouter` in the same current `APIRouter`. Read more about it in the [FastAPI docs for Bigger Applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/). ## Example OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' """ Include another `APIRouter` in the same curren …[+601 chars]
  - → exit=0: edited
- **21** t+59.9 [0.702/0.1] 12807tok {repeat#2}
  - $ python -m py_compile fastapi/routing.py
  - → exit=0: 
- **22** t+60.7 [0.628/0.5] 12873tok
  - $ python /tmp/repro.py
  - → exit=0: Failed: Router included itself without error
- **23** t+61.8 [0.988/0.0] 12945tok
  - read fastapi/routing.py L1330-1350
  - → ok: 21 lines
- **24** t+62.8 [1.146/0.0] 13248tok
  - read fastapi/routing.py L1400-1410
  - → ok: 11 lines
- **25** t+64.0 [7.433/0.1] 13518tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' """ Include another `APIRouter` in the same current `APIRouter`. Read more about it in the [FastAPI docs for Bigger Applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/). if router is self: raise FastAPIError("You cannot include a router into itself") ## Example OLD …[+601 chars]
  - → exit=0: edited
- **26** t+71.5 [5.466/0.1] 13870tok {tool-error}
  - $ cat > /tmp/old.txt <<'OLD_EOF' if prefix: assert prefix.startswith("/"), "A path prefix must start with '/'" OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if router is self: raise FastAPIError("You cannot include a router into itself") if prefix: assert prefix.startswith("/"), "A path prefix must start with '/'" NEW_EOF pytho …[+308 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 2 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 2 times: re-read the lines and copy them exactly
- **27** t+77.0 [1.107/0.0] 14263tok {repeat#2}
  - read fastapi/routing.py L1400-1410
  - → ok: 11 lines
- **28** t+78.2 [1.101/0.0] 14490tok
  - read fastapi/routing.py L1390-1405
  - → ok: 16 lines
  ── compaction-summary-request @call 29
     summary the model will continue from: The conversation provides a software engineering task for the `fastapi/fastapi` repository. **Problem Statement:** The goal is to implement a clear error message when a user attempts to include an `APIRouter` into itself, preventing circular references. This issue was previously discussed in GitHub discussions (#11424, #14251) and a previous PR (#11425) was closed. **Key Constraints & Environment:** - **Budget:** 6 minutes, 40 tool calls, and 60 loop iterations. - **Environment:** Offline; all dependencies are pre-installed. - **Rules:** Source code is located in `/workspace`. File reads are limited to 150 lines/10,000 characters. - **Required Action:** Analyze the codeba …[+503 chars]
  ── context-reset (post-compaction) @call 30
- **30** t+86.1 [7.818/0.1] 3679tok {tool-error}
  - $ cat > /tmp/old.txt <<'OLD_EOF' if prefix: assert prefix.startswith("/"), "A path prefix must start with '/'" OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if router is self: raise FastAPIError("You cannot include a router into itself") if prefix: assert prefix.startswith("/"), "A path prefix must start with '/'" NEW_EOF pytho …[+580 chars]
  - → error: CommandError: File "<stdin>", line 8 if 'if prefix:' in line and 'assert prefix.startswith("/"), "A path prefix must start with '/'" in s: ^ SyntaxError: unterminated string literal (detected at line 8) [exit=1] File "<stdin>", line 8 if 'if prefix:' in line and 'assert prefix.startswith("/"), "A path prefix must start with '/'" in s: ^ SyntaxError: unterminated string literal (detected at line 8)
- **31** t+94.0 [6.527/0.1] 4223tok {tool-error}
  - $ cat > /tmp/old.txt <<'OLD_EOF' if prefix: assert prefix.startswith("/"), "A path prefix must start with '/'" assert not prefix.endswith("/"), ( "A path prefix must not end with '/', as the routes will start with '/'" ) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if router is self: raise FastAPIError("You …[+608 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 2 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 2 times: re-read the lines and copy them exactly
- **32** t+100.6 [7.034/0.1] 4715tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' if prefix: assert prefix.startswith("/"), "A path prefix must start with '/'" assert not prefix.endswith("/"), ( "A path prefix must not end with '/', as the routes will start with '/'" ) else: for r in router.routes: OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if r …[+708 chars]
  - → exit=0: edited
- **33** t+107.7 [0.605/0.1] 5118tok {repeat#3}
  - $ python -m py_compile fastapi/routing.py
  - → exit=0: 
- **34** t+108.4 [2.928/0.5] 5219tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, APIRouter, FastAPIError def test_circular_router(): router = APIRouter() try: router.include_router(router) except FastAPIError as e: print(f"Caught expected error: {e}") return print("Error not caught!") exit(1) if __name__ == "__main__": test_circular_router() EOF python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_dd7b4ea1-cb9_g2xu_vl1/tmp/repro.py", line 1, in <module> from fastapi import FastAPI, APIRouter, FastAPIError ImportError: cannot import name 'FastAPIError' from 'fastapi' (/tmp/swegemma_sandbox_dd7b4ea1-cb9_g2xu_vl1/workspace/fastapi/__init__.py) [exit=1] Traceback (most recent call last): File "/tmp/swegemma_sandbox_dd7b4ea1-cb9_g2xu_vl1/tmp/repro.py", line 1, in <module> from fastapi import FastAP …[+27 chars]
- **35** t+111.8 [0.716/0.0] 5698tok
  - $ grep -r "class FastAPIError" fastapi/
  - → exit=0: fastapi/exceptions.py:class FastAPIError(RuntimeError):
- **36** t+112.6 [3.081/0.5] 5814tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, APIRouter from fastapi.exceptions import FastAPIError def test_circular_router(): router = APIRouter() try: router.include_router(router) except FastAPIError as e: print(f"Caught expected error: {e}") return print("Error not caught!") exit(1) if __name__ == "__main__": tes …[+44 chars]
  - → exit=0: Caught expected error: You cannot include a router into itself
- **37** t+116.1 [0.302/0.0] 6043tok
  - submit_patch()
  - → ok: {'patch_size': 512, 'files_changed': 1}
- **38** t+116.5 [0.096/None] 6093tok fin=stop {no-tool-call}
  - (no tool call)
  - → empty: 
