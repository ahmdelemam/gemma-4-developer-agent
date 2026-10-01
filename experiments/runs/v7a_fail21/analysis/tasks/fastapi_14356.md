# fastapi_14356 — FAILED · wrong-fix + regression

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix + regression, late-first-edit (call 30), no-tests-after-last-edit, compacted x1
- budget: tool calls counted 36 / emitted 38 (malformed 0) · LLM calls 40 · wall 114.7s (LLM 90.5s, tools 4.6s)
- context: max prompt 14613 tok · max completion 357 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 30 · edits 1/1 ok · tests run 0 (0 after last edit) · max identical streak 1
- near-duplicate consecutive calls 9 · scratch scripts written before the first edit 9
- compaction summaries built from agent history: 0/1
- visible reasoning in 1/39 responses · agent tool results with env errors: 0
- command mix: read_file=14, write-scratch=9, search=9, edit=1, run-script=1, compile=1, other=1, get_status=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+9/-2) · agent ['fastapi/dependencies/utils.py'] (+4/-1)
  - `fastapi/dependencies/utils.py`: first seen call 2, read 3, edited 30, in patch True
- hidden tests: {'failed': 14, 'passed': 27, 'error': 12} · target tests (added by test_patch): 6 · failed target 8 · failed other 6
  - FAILED `tests/test_query_cookie_header_model_extra_params.py::test_header_pass_extra_single` (target)
  - FAILED `tests/test_query_cookie_header_model_extra_params.py::test_query_pass_extra_single` (target)
  - FAILED `tests/test_tutorial/test_header_param_models/test_tutorial003.py::test_header_param_model_invalid[tutorial003]`
  - FAILED `tests/test_tutorial/test_header_param_models/test_tutorial003.py::test_header_param_model_invalid[tutorial003_an]`
  - FAILED `tests/test_tutorial/test_header_param_models/test_tutorial003.py::test_header_param_model_invalid[tutorial003_an_py310]`
  - FAILED `tests/test_tutorial/test_header_param_models/test_tutorial003.py::test_header_param_model_invalid[tutorial003_an_py39]`
  - FAILED `tests/test_tutorial/test_header_param_models/test_tutorial003.py::test_header_param_model_invalid[tutorial003_py310]`
  - FAILED `tests/test_tutorial/test_header_param_models/test_tutorial003.py::test_header_param_model_invalid[tutorial003_py39]`
  - FAILED `tests/test_tutorial/test_header_param_models/test_tutorial003.py::test_header_param_model_no_underscore[tutorial003]` (target)
  - FAILED `tests/test_tutorial/test_header_param_models/test_tutorial003.py::test_header_param_model_no_underscore[tutorial003_an]` (target)
  - FAILED `tests/test_tutorial/test_header_param_models/test_tutorial003.py::test_header_param_model_no_underscore[tutorial003_an_py310]` (target)
  - FAILED `tests/test_tutorial/test_header_param_models/test_tutorial003.py::test_header_param_model_no_underscore[tutorial003_an_py39]` (target)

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
tests/test_tutorial/test_header_param_models/test_tutorial003.py:62: AssertionError
        assert response.status_code == 422
>       assert response.json() == snapshot(
E       AssertionError: assert {'detail': [{...: 'missing'}]} == {'detail': [I...d required')]}
tests/test_tutorial/test_header_param_models/test_tutorial003.py:112: AssertionError
        assert response.status_code == 422
>       assert response.json() == snapshot(
E       AssertionError: assert {'detail': [{...: 'missing'}]} == {'detail': [I...d required')]}
tests/test_tutorial/test_header_param_models/test_tutorial003.py:112: AssertionError
        assert response.status_code == 422
>       assert response.json() == snapshot(
E       AssertionError: assert {'detail': [{...: 'missing'}]} == {'detail': [I...d required')]}
tests/test_tutorial/test_header_param_models/test_tutorial003.py:112: AssertionError
        assert response.status_code == 422
>       assert response.json() == snapshot(
E       AssertionError: assert {'detail': [{...: 'missing'}]} == {'detail': [I...d required')]}
tests/test_tutorial/test_header_param_models/test_tutorial003.py:112: AssertionError
        assert response.status_code == 422
>       assert response.json() == snapshot(
E       AssertionError: assert {'detail': [{...: 'missing'}]} == {'detail': [I...d required')]}
tests/test_tutorial/test_header_param_models/test_tutorial003.py:112: AssertionError
        assert response.status_code == 422
>       assert response.json() == snapshot(
E       AssertionError: assert {'detail': [{...: 'missing'}]} == {'detail': [I...d required')]}
tests/test_tutorial/test_header_param_models/test_tutorial003.py:112: AssertionError
FAILED tests/test_query_cookie_header_model_extra_params.py::test_query_pass_extra_single
FAILED tests/test_query_cookie_header_model_extra_params.py::test_header_pass_extra_single
FAILED tests/test_tutorial/test_header_param_models/test_tutorial003.py::test_header_param_model_no_underscore[tutorial003]
FAILED tests/test_tutorial/test_header_param_models/test_tutorial003.py::test_header_param_model_no_underscore[tutorial003_py39]
FAILED tests/test_tutorial/test_header_param_models/test_tutorial003.py::test_header_param_model_no_underscore[tutorial003_py310]
FAILED tests/test_tutorial/test_header_param_models/test_tutorial003.py::test_header_param_model_no_underscore[tutorial003_an]
FAILED tests/test_tutorial/test_header_param_models/test_tutorial003.py::test_header_param_model_ …[+947 chars]
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [9.082/1.3] 6147tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) r …[+509 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_148fa878-888_fhk7yk87/tmp/repro.py", line 40, in <module> raise e File "/tmp/swegemma_sandbox_148fa878-888_fhk7yk87/tmp/repro.py", line 36, in <module> test_pass_extra_list() ~~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_148fa878-888_fhk7yk87/tmp/repro.py", line 29, in test_pass_extra_list assert resp.json() == { ^^^^^^^^^^^^^^^^ ...<2 lines>... } ^ AssertionError [exit=1] Test failed: Traceback …[+27 chars]
- **1** t+10.3 [1.831/0.0] 6959tok
  - $ grep -rn "Query" --include=*.py . | grep "params" | head -20 grep -rn "Header" --include=*.py . | grep "params" | head -20
  - → exit=0: ./docs_src/path_params_numeric_validations/tutorial001_py310.py:1:from fastapi import FastAPI, Path, Query ./docs_src/path_params_numeric_validations/tutorial001_py310.py:9: q: str | None = Query(default=None, alias="item-query"), ./docs_src/path_params_numeric_validations/tutorial006.py:1:from fastapi import FastAPI, Path, Query ./docs_src/path_params_numeric_validations/tutorial006.py:11: size: float = Query(gt=0, lt=10.5), ./docs_src/path_params_numeric_validations/tutoria …[+206 chars]
- **2** t+12.2 [2.434/0.1] 8680tok {tool-error}
  - $ grep -rn "solve_dependencies" --include=*.py . grep -rn "extract_query_params" --include=*.py . grep -rn "get_query_params" --include=*.py .
  - → error: CommandError: ./fastapi/dependencies/utils.py:565:async def solve_dependencies( ./fastapi/dependencies/utils.py:616: solved_result = await solve_dependencies( ./fastapi/routing.py:46: solve_dependencies, ./fastapi/routing.py:381: solved_result = await solve_dependencies( ./fastapi/routing.py:451: solved_result = await solve_dependencies( [exit=1] ./fastapi/dependencies/utils.py:565:async def solve_dependencies( ./fastapi/dependencies/utils.py:616: solved_result = await solve_ …[+27 chars]
- **3** t+14.7 [0.988/0.0] 9022tok
  - read fastapi/dependencies/utils.py L565-
  - → ok: 150 lines TRUNCATED
- **4** t+15.7 [1.871/0.0] 10907tok
  - $ grep -rn "request_params_to_args" --include=*.py .
  - → exit=0: ./fastapi/dependencies/utils.py:652: path_values, path_errors = request_params_to_args( ./fastapi/dependencies/utils.py:655: query_values, query_errors = request_params_to_args( ./fastapi/dependencies/utils.py:658: header_values, header_errors = request_params_to_args( ./fastapi/dependencies/utils.py:661: cookie_values, cookie_errors = request_params_to_args( ./fastapi/dependencies/utils.py:747:def request_params_to_args(
- **5** t+17.6 [0.861/0.0] 11133tok
  - read fastapi/dependencies/utils.py L747-
  - → ok: 150 lines TRUNCATED
- **6** t+18.5 [2.006/0.0] 12970tok
  - read fastapi/dependencies/utils.py L770-800
  - → ok: 31 lines
- **7** t+20.5 [1.184/0.0] 13441tok
  - $ grep -rn "_get_multidict_value" --include=*.py .
  - → exit=0: ./fastapi/dependencies/utils.py:723:def _get_multidict_value( ./fastapi/dependencies/utils.py:788: value = _get_multidict_value(field, received_params, alias=alias) ./fastapi/dependencies/utils.py:810: value = _get_multidict_value(field, received_params) ./fastapi/dependencies/utils.py:876: value = _get_multidict_value(field, received_body)
- **8** t+21.7 [1.07/0.0] 13643tok
  - read fastapi/dependencies/utils.py L723-735
  - → ok: 13 lines
- **9** t+22.8 [1.175/0.0] 13922tok
  - read fastapi/dependencies/utils.py L780-795
  - → ok: 16 lines
- **10** t+24.0 [8.563/0.6] 14215tok
  - $ cat > /tmp/repro_debug.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel from fastapi.dependencies.utils import request_params_to_args from fastapi.params import Query as QueryParam from starlette.datastructures import QueryParams class Model(BaseModel): param: str model_config = {"extra": "allow"} # …[+868 chars]
  - → exit=0: Debug script
- **11** t+33.2 [1.307/0.0] 14613tok
  - read fastapi/dependencies/utils.py L788-798
  - → ok: 11 lines
  ── compaction-summary-request @call 12
     summary the model will continue from: The user has provided a problem statement for a bug in the `fastapi` repository. **Summary:** The user is reporting an issue where `Query` or `Header` parameters defined as Pydantic models with `extra="allow"` fail to correctly parse extra parameters that contain multiple values. Currently, only the last value of such an extra parameter is passed to the model validator, whereas it should pass the full list of values. **Key Information:** - **Issue:** Extra non-body parameters (Query/Header) with multiple values are truncated to the last value when using Pydantic models with `extra="allow"`. - **Example:** A query parameter `param2=["456", "789"]` results in `{"param2": "7 …[+714 chars]
  ── context-reset (post-compaction) @call 13
- **13** t+42.6 [8.48/0.6] 4247tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) resp …[+571 chars]
  - → error: CommandError: Response JSON: {'param': '123', 'param2': '789'} Test failed: [exit=1] Response JSON: {'param': '123', 'param2': '789'} Test failed:
- **14** t+51.7 [1.117/0.0] 4682tok
  - read fastapi/dependencies/utils.py L770-810
  - → ok: 41 lines
- **15** t+52.9 [1.112/0.0] 5279tok
  - read fastapi/dependencies/utils.py L740-770
  - → ok: 31 lines
- **16** t+54.0 [1.038/0.0] 5730tok
  - read fastapi/dependencies/utils.py L730-760
  - → ok: 31 lines
- **17** t+55.0 [1.028/0.0] 6133tok
  - read fastapi/dependencies/utils.py L720-750
  - → ok: 31 lines
- **18** t+56.1 [0.857/0.0] 6549tok
  - $ grep -rn "ImmutableMultiDict" fastapi/dependencies/utils.py
  - → exit=0: 71: ImmutableMultiDict, 727: if is_sequence_field(field) and isinstance(values, (ImmutableMultiDict, Headers)):
- **19** t+56.9 [0.671/0.0] 6656tok
  - $ grep -rn "QueryParams" fastapi/dependencies/utils.py
  - → exit=0: 72: QueryParams, 749: received_params: Union[Mapping[str, Any], QueryParams, Headers],
- **20** t+57.6 [0.912/0.0] 6755tok
  - read fastapi/dependencies/utils.py L710-720
  - → ok: 11 lines
- **21** t+58.6 [0.985/0.0] 7016tok
  - read fastapi/dependencies/utils.py L700-710
  - → ok: 11 lines
- **22** t+59.5 [4.727/0.1] 7239tok {tool-error}
  - $ cat > /tmp/repro_debug_2.py <<'EOF' from starlette.datastructures import QueryParams from starlette.datastructures import Headers qp = QueryParams({"param": "123", "param2": ["456", "789"]}) print(f"QueryParams.get('param2'): {qp.get('param2')}") print(f"QueryParams.getlist('param2'): {qp.getlist('param2')}") h = Headers({"param": "123", "param2": ["456", "789"]}) print(f"Hea …[+133 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_148fa878-888_fhk7yk87/tmp/repro_debug_2.py", line 8, in <module> h = Headers({"param": "123", "param2": ["456", "789"]}) File "/tmp/swegemma_sandbox_148fa878-888_fhk7yk87/venv/lib/python3.13/site-packages/starlette/datastructures.py", line 517, in __init__ self._list = [(key.lower().encode("latin-1"), value.encode("latin-1")) for key, value in headers.items()] ^^^^^^^^^^^^ AttributeError: 'list' obje …[+28 chars]
- **23** t+64.4 [3.318/0.1] 8018tok
  - $ cat > /tmp/repro_debug_3.py <<'EOF' from starlette.datastructures import QueryParams qp = QueryParams([("param", "123"), ("param2", "456"), ("param2", "789")]) print(f"QueryParams.get('param2'): {qp.get('param2')}") print(f"QueryParams.getlist('param2'): {qp.getlist('param2')}") EOF python3 /tmp/repro_debug_3.py
  - → exit=0: QueryParams.get('param2'): 789 QueryParams.getlist('param2'): ['456', '789']
- **24** t+67.8 [0.945/0.0] 8227tok {repeat#2}
  - read fastapi/dependencies/utils.py L788-798
  - → ok: 11 lines
- **25** t+68.8 [2.512/0.1] 8467tok
  - $ cat > /tmp/repro_debug_4.py <<'EOF' from starlette.datastructures import QueryParams qp = QueryParams([("param", "123"), ("param2", "456"), ("param2", "789")]) print(f"Items: {list(qp.items())}") EOF python3 /tmp/repro_debug_4.py
  - → exit=0: Items: [('param', '123'), ('param2', '789')]
- **26** t+71.4 [2.528/0.1] 8636tok
  - $ cat > /tmp/repro_debug_5.py <<'EOF' from starlette.datastructures import QueryParams qp = QueryParams([("param", "123"), ("param2", "456"), ("param2", "789")]) print(f"Getlist: {qp.getlist('param2')}") EOF python3 /tmp/repro_debug_5.py
  - → exit=0: Getlist: ['456', '789']
- **27** t+74.1 [3.925/0.1] 8801tok
  - $ cat > /tmp/repro_debug_6.py <<'EOF' from starlette.datastructures import QueryParams qp = QueryParams([("param", "123"), ("param2", "456"), ("param2", "789")]) # Simulate what happens in request_params_to_args processed_keys = {"param"} params_to_process = {} for key, value in qp.items(): if key not in processed_keys: params_to_process[key] = value print(f"params_to …[+66 chars]
  - → exit=0: params_to_process: {'param2': '789'}
- **28** t+78.2 [5.042/0.1] 9030tok
  - $ cat > /tmp/repro_debug_7.py <<'EOF' from starlette.datastructures import QueryParams qp = QueryParams([("param", "123"), ("param2", "456"), ("param2", "789")]) # Simulate what happens in request_params_to_args processed_keys = {"param"} params_to_process = {} for key, value in qp.items(): if key not in processed_keys: # Use getlist if it's a QueryParams/Headers obje …[+231 chars]
  - → exit=0: params_to_process: {'param2': ['456', '789']}
- **29** t+83.3 [0.962/0.0] 9314tok {repeat#3}
  - read fastapi/dependencies/utils.py L788-798
  - → ok: 11 lines
- **30** t+84.3 [6.426/0.1] 9554tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' for key, value in received_params.items(): if key not in processed_keys: params_to_process[key] = value OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' for key, value in received_params.items(): if key not in processed_keys: if hasattr(received_params, "getlist"): params_to_process[key] = rece …[+422 chars]
  - → exit=0: edited
- **31** t+90.8 [0.658/0.6] 9912tok
  - $ python3 /tmp/repro.py
  - → exit=0: Response JSON: {'param': '123', 'param2': ['456', '789']} Test passed!
- **32** t+92.1 [0.767/0.1] 10044tok
  - $ python -m py_compile fastapi/dependencies/utils.py
  - → exit=0: 
- **33** t+93.0 [0.861/0.0] 10148tok
  - $ grep -rln "request_params_to_args" tests | head -3
  - → exit=0: 
- **34** t+93.8 [0.78/0.0] 10257tok
  - $ grep -rln "Model = Query()" tests | head -3
  - → exit=0: 
- **35** t+94.6 [0.735/0.0] 10362tok
  - $ grep -rln "Query" tests | head -3
  - → exit=0: tests/test_ambiguous_params.py tests/test_required_noneable.py tests/test_allow_inf_nan_in_enforcing.py
- **36** t+95.4 [0.896/0.6] 10507tok
  - $ timeout 100 sh -c 'python /tmp/repro.py'
  - → exit=0: Response JSON: {'param': '123', 'param2': ['456', '789']} Test passed!
- **37** t+96.9 [0.349/0.0] 10648tok
  - get_status()
  - → ok: {'tool_calls_used': 36, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 4, 'max_tool_calls': 40, 'time_seconds_remaining': 262.71550268600004, 'max_time_minutes': 6, 'agent_elapsed_seconds': 97.28449825100006, 'max_turns': 60, 'command_timeout_seconds': 120}
- **38** t+97.3 [0.363/0.0] 10811tok
  - submit_patch()
  - → ok: {'patch_size': 634, 'files_changed': 1}
- **39** t+97.7 [6.138/None] 10861tok fin=stop {no-tool-call}
  - thought: The issue was that when parsing extra parameters for a Pydantic model (where `extra="allow"`), FastAPI was iterating over `received_params.items()`. For `QueryParams` or `Headers` objects, `.items()` only returns the last value for any given key. I modified `fastapi/dependencies/utils.py` in the `request_params_to_args` function to check if `received_params` has a `getlist` met …[+568 chars]
  - (no tool call)
  - → text: 
