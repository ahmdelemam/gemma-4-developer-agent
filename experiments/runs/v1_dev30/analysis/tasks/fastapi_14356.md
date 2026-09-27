# fastapi_14356 — FAILED · eval-env-broken (missing test dependency; starlette>=1 in sandbox (fastapi tests need <1))

- repo `fastapi/fastapi` · end `submitted`
- labels: eval-env-broken (missing test dependency; starlette>=1 in sandbox (fastapi tests need <1)), malformed-calls x4, agent-hit-env-error x4, late-first-edit (call 34), no-tests-after-last-edit, compacted x1
- budget: tool calls counted 35 / emitted 36 (malformed 4) · LLM calls 38 · wall 98.4s (LLM 75.3s, tools 5.8s)
- context: max prompt 14931 tok · max completion 367 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 34 · edits 1/1 ok · tests run 2 (0 after last edit) · max identical streak 1
- malformed calls: 4 from call 10 · recovered afterwards: True (edit_file: 0 malformed, valid edit landed later: None) · shapes {'next-arg-glued-into-filepath': 4}
- visible reasoning in 1/37 responses · agent tool results with env errors: 4
- command mix: search=16, read_file=7, write-scratch=4, view=3, test=2, other=1, edit_file=1, compile=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+9/-2) · agent ['fastapi/dependencies/utils.py'] (+4/-1)
  - `fastapi/dependencies/utils.py`: first seen call 9, read 14, edited 34, in patch True
- hidden tests: {'error': 2} · target tests (added by test_patch): 6 · failed target 2 · failed other 0 · signals ['import-error', 'collection-error']
- ⚠ eval-environment errors in hidden tests: ['missing test dependency', 'starlette>=1 in sandbox (fastapi tests need <1)'] missing modules ['dirty_equals'] — the verdict may not reflect the patch
  - FAILED `tests/test_query_cookie_header_model_extra_params.py` (target)
  - FAILED `tests/test_tutorial/test_header_param_models/test_tutorial003.py` (target)

## Issue
```text
🐛 Fix parsing extra non-body parameter list

Currently if we declare Query or Header parameters as model with `extra="allow"` and then pass extra parameter with multiple values, only last value of such parameter will be passed to model validator:

```py
from fastapi import FastAPI, Query
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()


class Model(BaseModel):
    param: str

    model_config = {"extra": "allow"}


@app.get("/")
async def model_with_extra(data: Model = Query()):
    return data


def test_pass_extra_list():
    client = TestClient(app)
    resp = client.get(
        "/",
        params={
            "param": "123",
            "param2": ["456", "789"],  # Pass a list of values as extra parameter
        },
    )
    assert resp.status_code == 200
    assert resp.json() == {
        "param": "123",
        "param2": ["456", "789"],
    }

# AssertionError: assert
# {'param': '123', 'param2': '789'} == {'param': '123', 'param2': ['456', '789']}
```

The reason is the same as with Form parameters. See #14303
There is also a note about implementation described in #14303. It's also relevant to this PR.

**As for Cookies:**
As far as I understand the spec, you can't pass multiple Cookie parameters with the same name (only last value will be used). The only way to pass a list of values is to pass them comma-separated, but it's not currently supported by Starlette
```
## Gold patch
```diff
--- a/fastapi/dependencies/utils.py
+++ b/fastapi/dependencies/utils.py
@@ -791,9 +791,16 @@ def request_params_to_args(
         processed_keys.add(alias or field.alias)
         processed_keys.add(field.name)
 
-    for key, value in received_params.items():
+    for key in received_params.keys():
         if key not in processed_keys:
-            params_to_process[key] = value
+            if hasattr(received_params, "getlist"):
+                value = received_params.getlist(key)
+                if isinstance(value, list) and (len(value) == 1):
+                    params_to_process[key] = value[0]
+                else:
+                    params_to_process[key] = value
+            else:
+                params_to_process[key] = received_params.get(key)
 
     if single_not_embedded_field:
         field_info = first_field.field_info
```
## Hidden-test expectations (added test_patch lines that pin exact behavior)
```text
assert resp.status_code == 200
assert resp.json() == {
assert resp.status_code == 200
assert resp.json() == {
assert resp.status_code == 200
assert resp_json["param2"] == ["456", "789"]
assert resp.status_code == 200
assert resp_json["param2"] == "456"
assert resp.status_code == 200
assert resp_json["param2"] == "789"  # Cookies only keep the last value
```
## Agent patch
```diff
diff --git a/fastapi/dependencies/utils.py b/fastapi/dependencies/utils.py
index 2b2e6c5a..1bce81d5 100644
--- a/fastapi/dependencies/utils.py
+++ b/fastapi/dependencies/utils.py
@@ -793,7 +793,10 @@ def request_params_to_args(
 
     for key, value in received_params.items():
         if key not in processed_keys:
-            params_to_process[key] = value
+            if hasattr(received_params, "getlist"):
+                params_to_process[key] = received_params.getlist(key)
+            else:
+                params_to_process[key] = value
 
     if single_not_embedded_field:
         field_info = first_field.field_info

```
## Hidden-test failure excerpt
```text
E   TypeError: Router.__init__() got an unexpected keyword argument 'on_startup'
ImportError while importing test module '/tmp/swegemma_sandbox_a3a82a37-71e_fytbg7_r/workspace/tests/test_tutorial/test_header_param_models/test_tutorial003.py'.
E   ModuleNotFoundError: No module named 'dirty_equals'
ERROR tests/test_query_cookie_header_model_extra_params.py - TypeError: Route...
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [8.749/0.6] 5641tok {env-error, tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) r …[+509 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/tmp/repro.py", line 5, in <module> app = FastAPI() File "/tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace/fastapi/applications.py", line 927, in __init__ ] = webhooks or routing.APIRouter() ~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace/fastapi/routing.py", line 921, in __init__ super().__init__( ~~~~~~~~~~~~~~~~^ routes=routes, ^^^^^^^^^^^^ …[+28 chars]
- **1** t+9.4 [1.231/0.9] 6522tok
  - $ pip list | grep -E "fastapi|starlette|pydantic"
  - → exit=0: fastapi 0.141.1 fastapi-cli 0.0.32 fastapi-cloud-cli 0.26.0 prometheus-fastapi-instrumentator 8.1.0 pydantic 2.13.5 pydantic_core 2.46.5 pydantic-extra-types 2.11.2 pydantic-settings 2.15.0 sse-starlette 3.4.11 starlette 1.7.0
- **2** t+11.5 [0.823/0.5] 6729tok {env-error, tool-error}
  - $ PYTHONPATH=. python3 /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/tmp/repro.py", line 5, in <module> app = FastAPI() File "/tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace/fastapi/applications.py", line 927, in __init__ ] = webhooks or routing.APIRouter() ~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace/fastapi/routing.py", line 921, in __init__ super().__init__( ~~~~~~~~~~~~~~~~^ routes=routes, ^^^^^^^^^^^^ …[+28 chars]
- **3** t+12.9 [1.125/0.0] 7343tok
  - $ grep -rn "on_startup" /workspace/fastapi/routing.py
  - → exit=0: 839: on_startup: Annotated[ 925: on_startup=on_startup, 1441: for handler in router.on_startup:
- **4** t+14.0 [0.901/0.0] 7459tok
  - $ grep -rn "on_startup" /workspace/fastapi/applications.py
  - → exit=0: 508: on_startup: Annotated[ 967: on_startup=on_startup,
- **5** t+14.9 [7.067/0.5] 7559tok {env-error, tool-error}
  - $ cat > /tmp/repro_simple.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) …[+556 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/tmp/repro_simple.py", line 5, in <module> app = FastAPI() File "/tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace/fastapi/applications.py", line 927, in __init__ ] = webhooks or routing.APIRouter() ~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace/fastapi/routing.py", line 921, in __init__ super().__init__( ~~~~~~~~~~~~~~~~^ routes=routes, ^^^^^ …[+28 chars]
- **6** t+22.5 [1.462/0.0] 8464tok
  - $ grep -rn "on_startup" /workspace/fastapi/routing.py | head -n 20
  - → exit=0: 839: on_startup: Annotated[ 925: on_startup=on_startup, 1441: for handler in router.on_startup:
- **7** t+24.0 [1.01/0.0] 8587tok
  - $ grep -rn "on_startup" /workspace/fastapi/routing.py -C 5
  - → exit=0: 834- Read more about it in the 835- [FastAPI docs for Custom Request and APIRoute class](https://fastapi.tiangolo.com/how-to/custom-request-and-route/#custom-apiroute-class-in-a-router). 836- """ 837- ), 838- ] = APIRoute, 839: on_startup: Annotated[ 840- Optional[Sequence[Callable[[], Any]]], 841- Doc( 842- """ 843- A list of startup event handler functions. 844- -- 920- ) -> None: 921- super().__init__( 922- routes=routes, 923- redirect_slashes=redirect_slashes, 924- defaul …[+38 chars]
- **8** t+25.0 [1.315/0.0] 9167tok
  - $ grep -rn "on_startup" /workspace/fastapi/routing.py | head -n 10
  - → exit=0: 839: on_startup: Annotated[ 925: on_startup=on_startup, 1441: for handler in router.on_startup:
- **9** t+26.3 [0.85/0.0] 9290tok
  - $ grep -rn "solve_dependencies" /workspace/fastapi
  - → exit=0: /tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace/fastapi/dependencies/utils.py:565:async def solve_dependencies( /tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace/fastapi/dependencies/utils.py:616: solved_result = await solve_dependencies( /tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace/fastapi/routing.py:46: solve_dependencies, /tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace/fastapi/routing.py:381: solved_result = await solve_dependencies( /tmp/swegemma_ …[+189 chars]
- **10** t+27.2 [0.926/0.0] 9704tok {malformed-args, tool-error}
  - read fastapi/dependencies/utils.py`,start_line:565
  - raw args (missing [], unexpected []): `{"filepath": "fastapi/dependencies/utils.py`,start_line:565"}`
  - → error: FileReadError: Source path /workspace/fastapi/dependencies/utils.py`,start_line:565 not found in sandbox b8efc2cf-ccb
- **11** t+28.1 [0.737/0.0] 9809tok
  - $ find /workspace/fastapi -name "utils.py"
  - → exit=0: /tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace/fastapi/utils.py /tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace/fastapi/openapi/utils.py /tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace/fastapi/security/utils.py /tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace/fastapi/dependencies/utils.py
- **12** t+28.9 [0.929/0.0] 10024tok
  - $ grep -n "solve_dependencies" /workspace/fastapi/dependencies/utils.py
  - → exit=0: 565:async def solve_dependencies( 616: solved_result = await solve_dependencies(
- **13** t+29.8 [0.752/0.0] 10125tok {malformed-args, tool-error, repeat#2}
  - read fastapi/dependencies/utils.py`,start_line:565
  - raw args (missing [], unexpected []): `{"filepath": "fastapi/dependencies/utils.py`,start_line:565"}`
  - → error: FileReadError: Source path /workspace/fastapi/dependencies/utils.py`,start_line:565 not found in sandbox b8efc2cf-ccb
- **14** t+30.6 [0.769/0.0] 10230tok
  - $ wc -l /workspace/fastapi/dependencies/utils.py
  - → exit=0: 1029 /tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace/fastapi/dependencies/utils.py
- **15** t+31.4 [0.772/0.0] 10341tok {malformed-args, tool-error, repeat#3}
  - read fastapi/dependencies/utils.py`,start_line:565
  - raw args (missing [], unexpected []): `{"filepath": "fastapi/dependencies/utils.py`,start_line:565"}`
  - → error: FileReadError: Source path /workspace/fastapi/dependencies/utils.py`,start_line:565 not found in sandbox b8efc2cf-ccb
- **16** t+32.2 [0.629/0.0] 10446tok
  - read fastapi/dependencies/utils.py
  - → ok: 150 lines TRUNCATED
- **17** t+32.8 [1.737/0.0] 11889tok {malformed-args, tool-error}
  - read fastapi/dependencies/utils.py`,start_line:565,end_line:650
  - raw args (missing [], unexpected []): `{"filepath": "fastapi/dependencies/utils.py`,start_line:565,end_line:650"}`
  - → error: FileReadError: Source path /workspace/fastapi/dependencies/utils.py`,start_line:565,end_line:650 not found in sandbox b8efc2cf-ccb
- **18** t+34.6 [0.893/0.0] 12010tok {repeat#2}
  - $ grep -n "solve_dependencies" /workspace/fastapi/dependencies/utils.py
  - → exit=0: 565:async def solve_dependencies( 616: solved_result = await solve_dependencies(
- **19** t+35.5 [1.053/0.0] 12111tok
  - $ head -n 600 /workspace/fastapi/dependencies/utils.py | tail -n 100
  - → exit=0: field_info.alias = alias field = create_model_field( name=param_name, type_=use_annotation_from_field_info, default=field_info.default, alias=alias, required=field_info.default in (RequiredParam, may_v1.RequiredParam, Undefined), field_info=field_info, ) if is_path_param: assert is_scalar_field(field=field), ( "Path params must be of one of the supported types" ) elif isinstance(field_info, (params.Query, temp_pydantic_v1_params.Query)): assert ( is_scalar_field(field) or is_ …[+3180 chars]
- **20** t+36.5 [1.733/0.0] 13345tok
  - $ grep -n "solve_dependencies" /workspace/fastapi/dependencies/utils.py | head -n 1
  - → exit=0: 565:async def solve_dependencies(
- **21** t+38.3 [0.995/0.0] 13437tok
  - $ sed -n '565,750p' /workspace/fastapi/dependencies/utils.py
  - → exit=0: async def solve_dependencies( *, request: Union[Request, WebSocket], dependant: Dependant, body: Optional[Union[Dict[str, Any], FormData]] = None, background_tasks: Optional[StarletteBackgroundTasks] = None, response: Optional[Response] = None, dependency_overrides_provider: Optional[Any] = None, dependency_cache: Optional[Dict[DependencyCacheKey, Any]] = None, # TODO: remove this parameter later, no longer used, not removing it yet as some # people might be monkey patching t …[+163 chars]
- **22** t+39.3 [1.881/0.0] 14931tok
  - $ grep -n "request_params_to_args" /workspace/fastapi/dependencies/utils.py
  - → exit=0: 652: path_values, path_errors = request_params_to_args( 655: query_values, query_errors = request_params_to_args( 658: header_values, header_errors = request_params_to_args( 661: cookie_values, cookie_errors = request_params_to_args( 747:def request_params_to_args(
  ── compaction-summary-request @call 23
     summary the model will continue from: The user has provided a software engineering task for the `fastapi/fastapi` repository. **Problem Summary:** There is a bug where `Query` or `Header` parameters declared as Pydantic models with `extra="allow"` do not correctly handle extra parameters that contain multiple values. Currently, only the last value of the multi-value parameter is passed to the model validator, instead of the full list. **Key Details:** - **Affected Components:** `Query` and `Header` parameters. - **Root Cause:** The issue is identified as being similar to a previous bug with `Form` parameters (referenced as #14303). - **Expected Behavior:** If an extra parameter is passed with multiple values  …[+690 chars]
  ── context-reset (post-compaction) @call 24
- **24** t+48.9 [2.52/0.0] 4555tok
  - read fastapi/dependencies/utils.py L747-
  - → ok: 150 lines TRUNCATED
- **25** t+51.4 [7.557/0.5] 6392tok {env-error, tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) r …[+532 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/tmp/repro.py", line 5, in <module> app = FastAPI() File "/tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace/fastapi/applications.py", line 927, in __init__ ] = webhooks or routing.APIRouter() ~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace/fastapi/routing.py", line 921, in __init__ super().__init__( ~~~~~~~~~~~~~~~~^ routes=routes, ^^^^^^^^^^^^ …[+28 chars]
- **26** t+59.5 [1.535/1.3] 7285tok {tool-error}
  - $ python3 -m pytest tests/test_dependencies/test_dependencies_utils.py -k "request_params_to_args"
  - → error: CommandError: [2026-09-27 11:23:27,050] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json. ERROR: file or directory not found: tests/test_dependencies/test_dependencies_utils.py [exit=4] ============================= test session starts ============================== platform linux -- Python 3.13.15, pytest-8.4.2, pluggy-1.6.0 rootdir: /tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace configfile: py …[+28 chars]
- **27** t+62.3 [0.822/0.0] 7687tok
  - $ find tests -name "*dependencies*"
  - → exit=0: tests/test_tutorial/test_dependencies tests/test_tutorial/test_testing_dependencies tests/test_ws_dependencies.py
- **28** t+63.1 [0.961/0.0] 7785tok
  - $ grep -r "request_params_to_args" tests | head -n 20
  - → exit=0: 
- **29** t+64.1 [8.179/0.0] 7861tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) r …[+754 chars]
  - → error: CommandError: Error processing line 4 of /usr/local/lib/python3.13/dist-packages/_cuda_bindings_redirector.pth: Fatal Python error: init_import_site: Failed to import the site module Python runtime state: initialized Traceback (most recent call last): File "<frozen site>", line 213, in addpackage File "<string>", line 1, in <module> File "/usr/local/lib/python3.13/dist-packages/_cuda_bindings_redirector.py", line 5, in <module> from types import ModuleType File "/tmp/swegemma …[+29 chars]
- **30** t+72.4 [1.94/1.3] 9695tok {tool-error}
  - $ python3 -m pytest tests/test_tutorial/test_dependencies/test_dependencies.py -k "Query"
  - → error: CommandError: [2026-09-27 11:23:40,310] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json. ERROR: file or directory not found: tests/test_tutorial/test_dependencies/test_dependencies.py [exit=4] ============================= test session starts ============================== platform linux -- Python 3.13.15, pytest-8.4.2, pluggy-1.6.0 rootdir: /tmp/swegemma_sandbox_b8efc2cf-ccb_o6zhgdv_/workspace config …[+28 chars]
- **31** t+75.6 [0.881/0.0] 10133tok
  - $ ls -R tests/test_tutorial/test_dependencies
  - → exit=0: tests/test_tutorial/test_dependencies: __init__.py test_tutorial001.py test_tutorial004.py test_tutorial006.py test_tutorial008b.py test_tutorial008c.py test_tutorial008d.py test_tutorial008e.py test_tutorial012.py
- **32** t+76.5 [1.081/0.1] 10337tok
  - $ grep -r "request_params_to_args" . | grep ".py" | head -n 20
  - → exit=0: ./fastapi/dependencies/utils.py: path_values, path_errors = request_params_to_args( ./fastapi/dependencies/utils.py: query_values, query_errors = request_params_to_args( ./fastapi/dependencies/utils.py: header_values, header_errors = request_params_to_args( ./fastapi/dependencies/utils.py: cookie_values, cookie_errors = request_params_to_args( ./fastapi/dependencies/utils.py:def request_params_to_args( [stderr] grep: ./fastapi/dependencies/__pycache__/utils.cpython-313.pyc: binary file matches
- **33** t+77.7 [1.049/0.0] 10613tok
  - read fastapi/dependencies/utils.py L747-800
  - → ok: 54 lines
- **34** t+78.8 [3.725/0.0] 11405tok
  - edit fastapi/dependencies/utils.py old=3L/127c new=6L/271c
  - → ok: occurrences=1 strategy=exact
- **35** t+82.5 [0.906/0.1] 11809tok
  - $ python3 -m py_compile fastapi/dependencies/utils.py
  - → exit=0: 
- **36** t+83.5 [0.353/0.0] 11914tok
  - submit_patch()
  - → ok: {'patch_size': 634, 'files_changed': 1}
- **37** t+83.9 [5.426/None] 11964tok fin=stop {no-tool-call}
  - thought: The issue was that when `Query` or `Header` parameters were declared as a Pydantic model with `extra="allow"`, extra parameters with multiple values were only being passed as the last value. This is because `received_params.items()` in `request_params_to_args` only provides the last value for multi-value parameters in Starlette's `QueryParams` and `Headers` (which are `MultiDic …[+480 chars]
  - (no tool call)
  - → text: 
