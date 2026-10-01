# fastapi_14986 — FAILED · wrong-fix (target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix (target tests fail), compacted x1, undeclared-tool-call
- budget: tool calls counted 16 / emitted 18 (malformed 0) · LLM calls 20 · wall 67.7s (LLM 45.7s, tools 4.3s)
- context: max prompt 14374 tok · max completion 529 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 9 · edits 2/2 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 1 · scratch scripts written before the first edit 0
- compaction summaries built from agent history: 0/1
- visible reasoning in 1/19 responses · agent tool results with env errors: 0
- command mix: read_file=7, search=3, edit=2, compile=2, run_skill_script=1, test=1, get_status=1, submit_patch=1
- files: gold ['fastapi/applications.py', 'fastapi/openapi/docs.py'] (+25/-9) · agent ['fastapi/applications.py', 'fastapi/openapi/docs.py'] (+4/-6)
  - `fastapi/applications.py`: first seen call 2, read 2, edited 9, in patch True
  - `fastapi/openapi/docs.py`: first seen call 3, read 3, edited 12, in patch True
- hidden tests: {'failed': 2, 'passed': 5} · target tests (added by test_patch): 7 · failed target 2 · failed other 0
  - FAILED `tests/test_openapi_cache_root_path.py::test_legitimate_root_path_still_appears` (target)
  - FAILED `tests/test_openapi_cache_root_path.py::test_root_path_does_not_persist_across_requests` (target)

## Issue
```text
♻️ Refactor logic to handle OpenAPI and Swagger UI escaping data

♻️ Refactor logic to handle OpenAPI and Swagger UI escaping data

OpenAPI, do not store `root_path` in servers: the only way this could be a problem is if there was a misconfigured proxy that somehow allowed an attacker client to set `x-forwarded-*` headers and passed them along. For a proxy (or server) to do this, it normally has to be intentionally/explicitly misconfigured. But again, doesn't hurt to have it there.

Escape Swagger UI configs: I wouldn't consider this really important, the Swagger UI logic takes only data from the same developer building the app, I don't see a feasible scenario where this could be a problem, but probably also doesn't hurt much to have it there.

---

I received several "security reports" with this, I suspect some automated scanning tool that checks any JSON inside of HTML or similar. I don't consider these security issues, but also think it's probably fine to have these changes.
```
## Gold patch
```diff
--- a/fastapi/applications.py
+++ b/fastapi/applications.py
@@ -1101,16 +1101,18 @@ def openapi(self) -> dict[str, Any]:
 
     def setup(self) -> None:
         if self.openapi_url:
-            urls = (server_data.get("url") for server_data in self.servers)
-            server_urls = {url for url in urls if url}
 
             async def openapi(req: Request) -> JSONResponse:
                 root_path = req.scope.get("root_path", "").rstrip("/")
-                if root_path not in server_urls:
-                    if root_path and self.root_path_in_servers:
-                        self.servers.insert(0, {"url": root_path})
-                        server_urls.add(root_path)
-                return JSONResponse(self.openapi())
+                schema = self.openapi()
+                if root_path and self.root_path_in_servers:
+                    server_urls = {s.get("url") for s in schema.get("servers", [])}
+                    if root_path not in server_urls:
+                        schema = dict(schema)
+                        schema["servers"] = [{"url": root_path}] + schema.get(
+                            "servers", []
+                        )
+                return JSONResponse(schema)
 
             self.add_route(self.openapi_url, openapi, include_in_schema=False)
         if self.openapi_url and self.docs_url:
--- a/fastapi/openapi/docs.py
+++ b/fastapi/openapi/docs.py
@@ -5,6 +5,20 @@
 from fastapi.encoders import jsonable_encoder
 from starlette.responses import HTMLResponse
 
+
+def _html_safe_json(value: Any) -> str:
+    """Serialize a value to JSON with HTML special characters escaped.
+
+    This prevents injection when the JSON is embedded inside a <script> tag.
+    """
+    return (
+        json.dumps(value)
+        .replace("<", "\\u003c")
+        .replace(">", "\\u003e")
+        .replace("&", "\\u0026")
+    )
+
+
 swagger_ui_default_parameters: Annotated[
     dict[str, Any],
     Doc(
@@ -155,7 +169,7 @@ def get_swagger_ui_html(
     """
 
     for key, value in current_swagger_ui_parameters.items():
-        html += f"{json.dumps(key)}: {json.dumps(jsonable_encoder(value))},\n"
+        html += f"{_html_safe_json(key)}: {_html_safe_json(jsonable_encoder(value))},\n"
 
     if oauth2_redirect_url:
         html += f"oauth2RedirectUrl: window.location.origin + '{oauth2_redirect_url}',"
@@ -169,7 +183,7 @@ def get_swagger_ui_html(
 
     if init_oauth:
         html += f"""
-        ui.initOAuth({json.dumps(jsonable_encoder(init_oauth))})
+        ui.initOAuth({_html_safe_json(jsonable_encoder(init_oauth))})
         """
 
     html += """
```
## Hidden-test expectations (added test_patch lines that pin exact behavior)
```text
assert any(s.get("url") == "/evil-api" for s in data1.get("servers", []))
assert configured_servers == [{"url": "https://prod.example.com"}]
```
## Agent patch
```diff
diff --git a/fastapi/applications.py b/fastapi/applications.py
index ed05a1ff..1c6b432d 100644
--- a/fastapi/applications.py
+++ b/fastapi/applications.py
@@ -1107,9 +1107,7 @@ class FastAPI(Starlette):
             async def openapi(req: Request) -> JSONResponse:
                 root_path = req.scope.get("root_path", "").rstrip("/")
                 if root_path not in server_urls:
-                    if root_path and self.root_path_in_servers:
-                        self.servers.insert(0, {"url": root_path})
-                        server_urls.add(root_path)
+                    pass
                 return JSONResponse(self.openapi())
 
             self.add_route(self.openapi_url, openapi, include_in_schema=False)
diff --git a/fastapi/openapi/docs.py b/fastapi/openapi/docs.py
index b845f87c..082cde83 100644
--- a/fastapi/openapi/docs.py
+++ b/fastapi/openapi/docs.py
@@ -155,10 +155,10 @@ def get_swagger_ui_html(
     """
 
     for key, value in current_swagger_ui_parameters.items():
-        html += f"{json.dumps(key)}: {json.dumps(jsonable_encoder(value))},\n"
+        html += f"{json.dumps(key)}: {json.dumps(jsonable_encoder(value)).replace('<', '\\u003c').replace('>', '\\u003e')},\n"
 
     if oauth2_redirect_url:
-        html += f"oauth2RedirectUrl: window.location.origin + '{oauth2_redirect_url}',"
+        html += f"oauth2RedirectUrl: window.location.origin + {json.dumps(oauth2_redirect_url)},"
 
     html += """
     presets: [
@@ -169,7 +169,7 @@ def get_swagger_ui_html(
 
     if init_oauth:
         html += f"""
-        ui.initOAuth({json.dumps(jsonable_encoder(init_oauth))})
+        ui.initOAuth({json.dumps(jsonable_encoder(init_oauth)).replace('<', '\\u003c').replace('>', '\\u003e')})
         """
 
     html += """

```
## Hidden-test failure excerpt
```text
_______________ test_root_path_does_not_persist_across_requests ________________
>       assert any(s.get("url") == "/evil-api" for s in data1.get("servers", []))
E       assert False
E        +  where False = any(<generator object test_root_path_does_not_persist_across_requests.<locals>.<genexpr> at 0x7cce08d66a80>)
tests/test_openapi_cache_root_path.py:16: AssertionError
___________________ test_legitimate_root_path_still_appears ____________________
>       assert "/api/v1" in servers
E       AssertionError: assert '/api/v1' in []
tests/test_openapi_cache_root_path.py:59: AssertionError
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [4.05/0.7] 6558tok {undeclared-tool}
  - run_skill_script({"args": ["root_path", "servers", "Swagger UI", "escaping"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': 'Your edits so far: none\nfind_code: 47 source files, 563 test files (paths relative to the repo root); terms: escaping, path, root, root_path, servers, swagger, ui\nSource files (best first):\n1. fastapi/ap …[+2615 chars]
- **1** t+4.8 [1.383/0.0] 7717tok
  - read fastapi/openapi/utils.py L479-
  - → ok: 93 lines
- **2** t+6.2 [1.592/0.0] 8883tok
  - read fastapi/applications.py L1102-1150
  - → ok: 49 lines
- **3** t+7.8 [1.206/0.0] 9645tok
  - read fastapi/openapi/docs.py L26-
  - → ok: 150 lines TRUNCATED
- **4** t+9.0 [1.914/0.0] 11230tok
  - read fastapi/applications.py L1102-1120
  - → ok: 19 lines
- **5** t+10.9 [1.244/0.0] 11614tok
  - read fastapi/applications.py L1102-1115
  - → ok: 14 lines
- **6** t+12.2 [1.013/0.0] 11921tok
  - $ grep -r "json.dumps" fastapi/openapi/docs.py
  - → exit=0: html += f"{json.dumps(key)}: {json.dumps(jsonable_encoder(value))},\n" ui.initOAuth({json.dumps(jsonable_encoder(init_oauth))})
- **7** t+13.2 [1.093/0.0] 12034tok
  - read fastapi/openapi/docs.py L140-175
  - → ok: 36 lines
- **8** t+14.3 [1.081/0.0] 12498tok {repeat#2}
  - $ grep -r "json.dumps" fastapi/openapi/docs.py
  - → exit=0: html += f"{json.dumps(key)}: {json.dumps(jsonable_encoder(value))},\n" ui.initOAuth({json.dumps(jsonable_encoder(init_oauth))})
- **9** t+15.4 [5.878/0.1] 12611tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' if root_path not in server_urls: if root_path and self.root_path_in_servers: self.servers.insert(0, {"url": root_path}) server_urls.add(root_path) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if root_path not in server_urls: pass NEW_E …[+321 chars]
  - → exit=0: edited
- **10** t+21.4 [0.807/0.1] 12891tok
  - $ python -m py_compile fastapi/applications.py
  - → exit=0: 
- **11** t+22.3 [1.046/0.0] 12950tok {repeat#2}
  - read fastapi/openapi/docs.py L140-175
  - → ok: 36 lines
- **12** t+23.3 [12.617/0.1] 13414tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' for key, value in current_swagger_ui_parameters.items(): html += f"{json.dumps(key)}: {json.dumps(jsonable_encoder(value))},\n" if oauth2_redirect_url: html += f"oauth2RedirectUrl: window.location.origin + '{oauth2_redirect_url}'," html += """ presets: [ SwaggerUIBundle.presets.apis, SwaggerUIBundl …[+1154 chars]
  - → exit=0: edited
- **13** t+36.0 [1.033/0.1] 13977tok
  - $ python -m py_compile fastapi/openapi/docs.py
  - → exit=0: 
- **14** t+37.1 [0.833/0.0] 14038tok
  - $ grep -rln "get_swagger_ui_html" tests | head -3
  - → exit=0: tests/test_local_docs.py
- **15** t+38.0 [1.225/3.2] 14116tok
  - $ timeout 100 sh -c 'python -m pytest tests/test_local_docs.py -x -q -p no:cacheprovider'
  - → exit=0: ..... [100%] 5 passed in 0.36s
- **16** t+42.4 [0.373/0.0] 14220tok
  - get_status()
  - → ok: {'tool_calls_used': 16, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 24, 'max_tool_calls': 40, 'time_seconds_remaining': 317.186006032, 'max_time_minutes': 6, 'agent_elapsed_seconds': 42.81399508599998, 'max_turns': 60, 'command_timeout_seconds': 120}
- **17** t+42.8 [0.39/0.0] 14374tok
  - submit_patch()
  - → ok: {'patch_size': 1771, 'files_changed': 2}
  ── compaction-summary-request @call 18
     summary the model will continue from: The user has provided a software engineering task for the `fastapi/fastapi` repository. **Problem Statement:** The goal is to refactor logic related to data escaping for OpenAPI and Swagger UI to address several security reports (likely from automated scanners). Although the maintainer does not consider these high-risk security issues, they have decided to implement the changes for robustness. **Key Objectives:** 1. **OpenAPI:** Ensure `root_path` is not stored within the `servers` list to prevent potential issues with misconfigured proxies and `x-forwarded-*` headers. 2. **Swagger UI:** Implement escaping for Swagger UI configurations to prevent potential injection/XSS,  …[+498 chars]
  ── context-reset (post-compaction) @call 19
- **19** t+49.5 [6.875/None] 4137tok fin=stop {no-tool-call}
  - thought: The issue was to refactor the logic for OpenAPI and Swagger UI to prevent potential security concerns: 1. **OpenAPI:** Prevent `root_path` from being stored in the `servers` list of the OpenAPI schema to avoid potential issues with misconfigured proxies. 2. **Swagger UI:** Ensure that Swagger UI configuration data is properly escaped to prevent potential XSS, even though the da …[+737 chars]
  - (no tool call)
  - → text: 
