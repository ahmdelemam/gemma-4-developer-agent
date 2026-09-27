# fastapi_14986 — FAILED · wrong-fix (target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix (target tests fail)
- budget: tool calls counted 19 / emitted 21 (malformed 0) · LLM calls 22 · wall 47.5s (LLM 36.0s, tools 1.9s)
- context: max prompt 13182 tok · max completion 282 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 5 · edits 4/5 ok · tests run 1 (1 after last edit) · max identical streak 1
- visible reasoning in 1/22 responses · agent tool results with env errors: 0
- command mix: read_file=7, edit_file=5, search=3, compile=3, get_status=1, test=1, submit_patch=1
- files: gold ['fastapi/applications.py', 'fastapi/openapi/docs.py'] (+25/-9) · agent ['fastapi/applications.py', 'fastapi/openapi/docs.py'] (+2/-4)
  - `fastapi/applications.py`: first seen call 0, read 1, edited 5, in patch True
  - `fastapi/openapi/docs.py`: first seen call 3, read 3, edited 12, in patch True
- hidden tests: {'failed': 4, 'passed': 3} · target tests (added by test_patch): 7 · failed target 4 · failed other 0
  - FAILED `tests/test_openapi_cache_root_path.py::test_legitimate_root_path_still_appears` (target)
  - FAILED `tests/test_openapi_cache_root_path.py::test_root_path_does_not_persist_across_requests` (target)
  - FAILED `tests/test_swagger_ui_escape.py::test_init_oauth_html_chars_are_escaped` (target)
  - FAILED `tests/test_swagger_ui_escape.py::test_swagger_ui_parameters_html_chars_are_escaped` (target)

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
index b845f87c..01eb415e 100644
--- a/fastapi/openapi/docs.py
+++ b/fastapi/openapi/docs.py
@@ -151,7 +151,7 @@ def get_swagger_ui_html(
     <!-- `SwaggerUIBundle` is now available on the page -->
     <script>
     const ui = SwaggerUIBundle({{
-        url: '{openapi_url}',
+        url: {json.dumps(openapi_url)},
     """
 
     for key, value in current_swagger_ui_parameters.items():

```
## Hidden-test failure excerpt
```text
_______________ test_root_path_does_not_persist_across_requests ________________
>       assert any(s.get("url") == "/evil-api" for s in data1.get("servers", []))
E       assert False
E        +  where False = any(<generator object test_root_path_does_not_persist_across_requests.<locals>.<genexpr> at 0x7c5f31b31ff0>)
tests/test_openapi_cache_root_path.py:16: AssertionError
___________________ test_legitimate_root_path_still_appears ____________________
>       assert "/api/v1" in servers
E       AssertionError: assert '/api/v1' in []
tests/test_openapi_cache_root_path.py:59: AssertionError
____________________ test_init_oauth_html_chars_are_escaped ____________________
>       assert "</script><script>" not in body
E       assert '</script><script>' not in '\n    <!DOC.../html>\n    '
E         
E         '</script><script>' is contained here:
E           me": "Evil</script><script>alert(1)</script>"})
E         ?           +++++++++++++++++
E                   
E               </script>
E               </body>
E               </html>
tests/test_swagger_ui_escape.py:13: AssertionError
______________ test_swagger_ui_parameters_html_chars_are_escaped _______________
>       assert "<img src=x onerror=alert(1)>" not in body
E       assert '<img src=x ...or=alert(1)>' not in '\n    <!DOC.../html>\n    '
E         
E         '<img src=x onerror=alert(1)>' is contained here:
E           tomKey": "<img src=x onerror=alert(1)>",
E           
E               presets: [
E                   SwaggerUIBundle.presets.apis,
E                   SwaggerUIBundle.SwaggerUIStandalonePreset...
E         
E         ...Full output truncated (6 lines hidden), use '-vv' to show
tests/test_swagger_ui_escape.py:24: AssertionError
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [3.015/0.0] 5218tok
  - $ grep -rn "root_path" --include=*.py . | grep "servers" | head -20
  - → exit=0: ./docs_src/behind_a_proxy/tutorial004_py310.py:9: root_path_in_servers=False, ./fastapi/applications.py:663: root_path_in_servers: Annotated[ ./fastapi/applications.py:678: app = FastAPI(root_path_in_servers=False) ./fastapi/applications.py:886: self.root_path_in_servers = root_path_in_servers ./fastapi/applications.py:1110: if root_path and self.root_path_in_servers: ./fastapi/applications.py:1111: self.servers.insert(0, {"url": root_path})
- **1** t+3.0 [1.054/0.0] 5479tok
  - read fastapi/applications.py L1100-1120
  - → ok: 21 lines
- **2** t+4.1 [1.058/0.0] 5889tok
  - $ grep -rn "swagger_ui_html" --include=*.py . | head -20
  - → exit=0: ./docs_src/custom_docs_ui/tutorial001_py310.py:4: get_swagger_ui_html, ./docs_src/custom_docs_ui/tutorial001_py310.py:12:async def custom_swagger_ui_html(): ./docs_src/custom_docs_ui/tutorial001_py310.py:13: return get_swagger_ui_html( ./docs_src/custom_docs_ui/tutorial002_py310.py:4: get_swagger_ui_html, ./docs_src/custom_docs_ui/tutorial002_py310.py:15:async def custom_swagger_ui_html(): ./docs_src/custom_docs_ui/tutorial002_py310.py:16: return get_swagger_ui_html( ./fastap …[+177 chars]
- **3** t+5.2 [0.829/0.0] 6544tok
  - read fastapi/openapi/docs.py
  - → ok: 150 lines TRUNCATED
- **4** t+6.0 [1.542/0.0] 8211tok
  - read fastapi/openapi/docs.py L151-
  - → ok: 150 lines TRUNCATED
- **5** t+7.6 [3.624/0.0] 9854tok
  - edit fastapi/applications.py old=4L/230c new=3L/125c
  - → ok: occurrences=1 strategy=exact
- **6** t+11.2 [1.231/0.0] 10232tok
  - read fastapi/applications.py L1100-1115
  - → ok: 16 lines
- **7** t+12.5 [2.305/0.0] 10543tok
  - edit fastapi/applications.py old=4L/177c new=3L/125c
  - → ok: occurrences=1 strategy=exact
- **8** t+14.8 [0.834/0.1] 10829tok
  - $ python -m py_compile fastapi/applications.py
  - → exit=0: 
- **9** t+15.7 [1.068/0.0] 10895tok
  - read fastapi/openapi/docs.py L150-170
  - → ok: 21 lines
- **10** t+16.8 [2.207/0.0] 11237tok {tool-error}
  - edit fastapi/openapi/docs.py old=3L/75c new=3L/85c
  - → error: FileEditError: Failed to replace: old_string not found. Ensure you're not escaping content incorrectly and check whitespace, indentation, and context.
- **11** t+19.0 [0.981/0.0] 11388tok
  - read fastapi/openapi/docs.py L150-160
  - → ok: 11 lines
- **12** t+20.0 [2.101/0.0] 11638tok
  - edit fastapi/openapi/docs.py old=3L/76c new=3L/85c
  - → ok: occurrences=1 strategy=exact
- **13** t+22.1 [0.813/0.1] 11944tok {tool-error}
  - $ python -m py_compile fastapi/openapi/docs.py
  - → error: CommandError: File "fastapi/openapi/docs.py", line 153 const ui = SwaggerUIBundle({ ^ SyntaxError: '{' was never closed [exit=1] File "fastapi/openapi/docs.py", line 153 const ui = SwaggerUIBundle({ ^ SyntaxError: '{' was never closed
- **14** t+23.0 [1.018/0.0] 12122tok {repeat#2}
  - read fastapi/openapi/docs.py L150-160
  - → ok: 11 lines
- **15** t+24.1 [2.221/0.0] 12375tok
  - edit fastapi/openapi/docs.py old=3L/85c new=3L/86c
  - → ok: occurrences=1 strategy=exact
- **16** t+26.3 [0.808/0.1] 12655tok {repeat#2}
  - $ python -m py_compile fastapi/openapi/docs.py
  - → exit=0: 
- **17** t+27.2 [0.303/0.0] 12723tok
  - get_status()
  - → ok: {'tool_calls_used': 17, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 23, 'max_tool_calls': 40, 'time_seconds_remaining': 332.5001690459999, 'max_time_minutes': 6, 'agent_elapsed_seconds': 27.499832098999832, 'max_turns': 60, 'command_timeout_seconds': 120}
- **18** t+27.5 [0.912/0.0] 12887tok
  - $ grep -rln "get_swagger_ui_html" tests | head -5
  - → exit=0: tests/test_local_docs.py
- **19** t+28.4 [1.07/1.6] 12971tok
  - $ timeout 100 python -m pytest tests/test_local_docs.py -x -q -p no:cacheprovider
  - → exit=0: ..... [100%] 5 passed in 0.29s [stderr] [2026-09-27 10:51:19,902] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json.
- **20** t+31.1 [0.366/0.0] 13131tok
  - submit_patch()
  - → ok: {'patch_size': 1188, 'files_changed': 2}
- **21** t+31.6 [6.675/None] 13182tok fin=stop {no-tool-call}
  - thought: The issue requested two refactors to improve security and avoid automated scanning tool flags: 1. **OpenAPI**: Stop storing `root_path` in the `servers` list of the OpenAPI schema. 2. **Swagger UI**: Escape the `openapi_url` in the generated HTML to prevent potential XSS (though unlikely given the source of the data). I have implemented the following changes: - In `fastapi/appl …[+705 chars]
  - (no tool call)
  - → text: 
