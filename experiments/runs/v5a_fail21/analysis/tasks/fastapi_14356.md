# fastapi_14356 — FAILED · wrong-fix + regression

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix + regression, late-first-edit (call 33), no-tests-after-last-edit, compacted x1
- budget: tool calls counted 38 / emitted 39 (malformed 0) · LLM calls 41 · wall 100.4s (LLM 76.5s, tools 3.9s)
- context: max prompt 15089 tok · max completion 312 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 33 · edits 2/2 ok · tests run 0 (0 after last edit) · max identical streak 1
- near-duplicate consecutive calls 7 · scratch scripts written before the first edit 5
- compaction summaries built from agent history: 0/1
- visible reasoning in 1/40 responses · agent tool results with env errors: 0
- command mix: read_file=14, search=13, write-scratch=5, edit=2, run-script=2, other=1, compile=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+9/-2) · agent ['fastapi/dependencies/utils.py'] (+5/-2)
  - `fastapi/dependencies/utils.py`: first seen call 4, read 7, edited 33, in patch True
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
index 2b2e6c5a..dca677e5 100644
--- a/fastapi/dependencies/utils.py
+++ b/fastapi/dependencies/utils.py
@@ -724,7 +724,7 @@ def _get_multidict_value(
     field: ModelField, values: Mapping[str, Any], alias: Union[str, None] = None
 ) -> Any:
     alias = alias or field.alias
-    if is_sequence_field(field) and isinstance(values, (ImmutableMultiDict, Headers)):
+    if is_sequence_field(field) and isinstance(values, (ImmutableMultiDict, Headers, QueryParams)):
         value = values.getlist(alias)
     else:
         value = values.get(alias, None)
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
- **0** t+0.0 [8.945/1.3] 5983tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) r …[+509 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_572def47-c73_e0mn_24a/tmp/repro.py", line 40, in <module> raise e File "/tmp/swegemma_sandbox_572def47-c73_e0mn_24a/tmp/repro.py", line 36, in <module> test_pass_extra_list() ~~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_572def47-c73_e0mn_24a/tmp/repro.py", line 29, in test_pass_extra_list assert resp.json() == { ^^^^^^^^^^^^^^^^ ...<2 lines>... } ^ AssertionError [exit=1] Test failed: Traceback …[+27 chars]
- **1** t+10.2 [1.608/0.0] 6795tok
  - $ grep -rn "Query()" --include=*.py . | head -20 grep -rn "Header()" --include=*.py . | head -20
  - → exit=0: ./docs_src/websockets/tutorial002_an_py39.py:69: token: Annotated[Union[str, None], Query()] = None, ./docs_src/websockets/tutorial002_an.py:70: token: Annotated[Union[str, None], Query()] = None, ./docs_src/websockets/tutorial002_an_py310.py:69: token: Annotated[str | None, Query()] = None, ./docs_src/query_params_str_validations/tutorial011_an_py39.py:9:async def read_items(q: Annotated[Union[list[str], None], Query()] = None): ./docs_src/query_params_str_validations/tutori …[+206 chars]
- **2** t+11.9 [1.943/0.0] 8676tok
  - $ grep -rn "Query" fastapi/params.py grep -rn "Header" fastapi/params.py
  - → exit=0: 226:class Query(Param): # type: ignore[misc] 310:class Header(Param): # type: ignore[misc]
- **3** t+13.8 [0.737/0.0] 8791tok {tool-error}
  - $ grep -rn "solve_dependencies" fastapi/dependencies.py
  - → error: CommandError: grep: fastapi/dependencies.py: No such file or directory [exit=2] grep: fastapi/dependencies.py: No such file or directory
- **4** t+14.6 [0.935/0.0] 8910tok
  - $ find fastapi -name "*.py" | xargs grep -l "solve_dependencies"
  - → exit=0: fastapi/dependencies/utils.py fastapi/routing.py
- **5** t+15.5 [0.771/0.0] 9002tok
  - $ grep -rn "solve_dependencies" fastapi/dependencies/utils.py
  - → exit=0: 565:async def solve_dependencies( 616: solved_result = await solve_dependencies(
- **6** t+16.3 [1.05/0.0] 9099tok {tool-error}
  - $ read_file filepath="fastapi/dependencies/utils.py" start_line=565 end_line=700
  - → error: CommandError: /bin/bash: line 1: read_file: command not found [exit=127] /bin/bash: line 1: read_file: command not found
- **7** t+17.4 [0.975/0.0] 9241tok
  - read fastapi/dependencies/utils.py L565-700
  - → ok: 136 lines
- **8** t+18.4 [1.897/0.0] 10974tok
  - $ grep -rn "def request_params_to_args" fastapi/dependencies/utils.py
  - → exit=0: 747:def request_params_to_args(
- **9** t+20.3 [0.982/0.0] 11064tok
  - read fastapi/dependencies/utils.py L747-820
  - → ok: 74 lines
- **10** t+21.3 [1.499/0.0] 12075tok
  - read fastapi/dependencies/utils.py L821-850
  - → ok: 30 lines
- **11** t+22.8 [1.061/0.0] 12487tok
  - $ grep -rn "_get_multidict_value" fastapi/dependencies/utils.py
  - → exit=0: 723:def _get_multidict_value( 788: value = _get_multidict_value(field, received_params, alias=alias) 810: value = _get_multidict_value(field, received_params) 876: value = _get_multidict_value(field, received_body)
- **12** t+23.9 [1.026/0.0] 12650tok
  - read fastapi/dependencies/utils.py L723-735
  - → ok: 13 lines
- **13** t+24.9 [1.082/0.0] 12929tok
  - read fastapi/dependencies/utils.py L736-740
  - → ok: 5 lines
- **14** t+26.0 [0.84/0.0] 13090tok
  - $ grep -rn "ImmutableMultiDict" fastapi/dependencies/utils.py
  - → exit=0: 71: ImmutableMultiDict, 727: if is_sequence_field(field) and isinstance(values, (ImmutableMultiDict, Headers)):
- **15** t+26.9 [0.797/0.0] 13198tok
  - $ grep -rn "QueryParams" fastapi/dependencies/utils.py
  - → exit=0: 72: QueryParams, 749: received_params: Union[Mapping[str, Any], QueryParams, Headers],
- **16** t+27.7 [0.776/0.0] 13298tok
  - $ grep -rn "QueryParams" fastapi/ | head -20
  - → exit=0: fastapi/datastructures.py:23:from starlette.datastructures import QueryParams as QueryParams # noqa: F401 fastapi/dependencies/utils.py:72: QueryParams, fastapi/dependencies/utils.py:749: received_params: Union[Mapping[str, Any], QueryParams, Headers], [stderr] grep: fastapi/dependencies/__pycache__/utils.cpython-313.pyc: binary file matches grep: fastapi/__pycache__/datastructures.cpython-313.pyc: binary file matches
- **17** t+28.5 [0.979/0.0] 13500tok {repeat#2}
  - $ grep -rn "def request_params_to_args" fastapi/dependencies/utils.py
  - → exit=0: 747:def request_params_to_args(
- **18** t+29.5 [1.095/0.0] 13590tok
  - read fastapi/dependencies/utils.py L770-815
  - → ok: 46 lines
- **19** t+30.6 [6.055/0.1] 14261tok {tool-error}
  - $ cat > /tmp/debug_params.py <<'EOF' from starlette.datastructures import QueryParams from starlette.datastructures import Headers from starlette.datastructures import FormData qp = QueryParams([("param", "123"), ("param2", "456"), ("param2", "789")]) print(f"QueryParams items: {list(qp.items())}") print(f"QueryParams get: {qp.get('param2')}") print(f"QueryParams getlist: {qp.ge …[+256 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_572def47-c73_e0mn_24a/tmp/debug_params.py", line 10, in <module> h = Headers([("param", "123"), ("param2", "456"), ("param2", "789")]) File "/tmp/swegemma_sandbox_572def47-c73_e0mn_24a/venv/lib/python3.13/site-packages/starlette/datastructures.py", line 517, in __init__ self._list = [(key.lower().encode("latin-1"), value.encode("latin-1")) for key, value in headers.items()] ^^^^^^^^^^^^^ AttributeErr …[+28 chars]
- **20** t+36.8 [5.685/0.1] 15089tok
  - $ cat > /tmp/debug_params.py <<'EOF' from starlette.datastructures import QueryParams from starlette.datastructures import Headers qp = QueryParams([("param", "123"), ("param2", "456"), ("param2", "789")]) print(f"QueryParams items: {list(qp.items())}") print(f"QueryParams get: {qp.get('param2')}") print(f"QueryParams getlist: {qp.getlist('param2')}") h = Headers({"param": "123 …[+187 chars]
  - → exit=0: QueryParams items: [('param', '123'), ('param2', '789')] QueryParams get: 789 QueryParams getlist: ['456', '789'] Headers items: [('param', '123'), ('param2', '789')] Headers get: 789 Headers getlist: ['789']
  ── compaction-summary-request @call 21
     summary the model will continue from: The conversation provides a detailed problem statement for a software engineering task in the `fastapi/fastapi` repository. **Problem Summary:** There is a bug where `Query` or `Header` parameters declared as Pydantic models with `extra="allow"` do not correctly handle multiple values for extra parameters. Only the last value of the provided list is passed to the model validator, instead of the entire list. This behavior is consistent with a known issue previously identified in Form parameters (#14303). **Key Technical Details:** - **Expected Behavior:** If a user passes `param2=["456", "789"]` to a model that allows extra fields, the resulting model instance should conta …[+810 chars]
  ── context-reset (post-compaction) @call 22
- **22** t+51.2 [8.664/0.6] 5025tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) r …[+536 chars]
  - → exit=0: Response JSON: {'param': '123', 'param2': '789'} Test failed:
- **23** t+60.5 [1.095/0.0] 5401tok
  - read fastapi/dependencies/utils.py L780-800
  - → ok: 21 lines
- **24** t+61.6 [1.031/0.0] 5762tok
  - read fastapi/dependencies/utils.py L760-770
  - → ok: 11 lines
- **25** t+62.6 [0.968/0.0] 6047tok
  - read fastapi/dependencies/utils.py L750-760
  - → ok: 11 lines
- **26** t+63.6 [0.858/0.0] 6266tok {repeat#2}
  - $ grep -rn "_get_multidict_value" fastapi/dependencies/utils.py
  - → exit=0: 723:def _get_multidict_value( 788: value = _get_multidict_value(field, received_params, alias=alias) 810: value = _get_multidict_value(field, received_params) 876: value = _get_multidict_value(field, received_body)
- **27** t+64.5 [0.936/0.0] 6429tok
  - read fastapi/dependencies/utils.py L720-735
  - → ok: 16 lines
- **28** t+65.5 [0.986/0.0] 6718tok
  - read fastapi/dependencies/utils.py L735-745
  - → ok: 11 lines
- **29** t+66.5 [0.78/0.0] 6918tok {repeat#2}
  - $ grep -rn "ImmutableMultiDict" fastapi/dependencies/utils.py
  - → exit=0: 71: ImmutableMultiDict, 727: if is_sequence_field(field) and isinstance(values, (ImmutableMultiDict, Headers)):
- **30** t+67.3 [0.873/0.0] 7026tok
  - read fastapi/dependencies/utils.py L60-80
  - → ok: 21 lines
- **31** t+68.1 [1.049/0.0] 7376tok
  - read fastapi/dependencies/utils.py L720-730
  - → ok: 11 lines
- **32** t+69.2 [2.253/0.1] 7640tok
  - $ cat > /tmp/debug_types.py <<'EOF' from starlette.datastructures import QueryParams, Headers, FormData print(f"QueryParams: {type(QueryParams())}") print(f"Headers: {type(Headers())}") print(f"FormData: {type(FormData())}") EOF python3 /tmp/debug_types.py
  - → exit=0: QueryParams: <class 'starlette.datastructures.QueryParams'> Headers: <class 'starlette.datastructures.Headers'> FormData: <class 'starlette.datastructures.FormData'>
- **33** t+71.6 [6.157/0.1] 7856tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' if is_sequence_field(field) and isinstance(values, (ImmutableMultiDict, Headers)): value = values.getlist(alias) else: value = values.get(alias, None) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if is_sequence_field(field) and isinstance(values, (ImmutableMultiDict, Headers, QueryParams)): value = values.getlist(alia …[+385 chars]
  - → exit=0: edited
- **34** t+77.8 [0.632/0.7] 8209tok
  - $ python3 /tmp/repro.py
  - → exit=0: Response JSON: {'param': '123', 'param2': '789'} Test failed:
- **35** t+79.1 [1.052/0.0] 8336tok
  - read fastapi/dependencies/utils.py L785-795
  - → ok: 11 lines
- **36** t+80.2 [6.404/0.1] 8618tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' for key, value in received_params.items(): if key not in processed_keys: params_to_process[key] = value OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' for key, value in received_params.items(): if key not in processed_keys: if hasattr(received_params, "getlist"): params_to_process[key] = rece …[+422 chars]
  - → exit=0: edited
- **37** t+86.7 [0.662/0.7] 8975tok {repeat#2}
  - $ python3 /tmp/repro.py
  - → exit=0: Response JSON: {'param': '123', 'param2': ['456', '789']} Test passed!
- **38** t+88.0 [0.755/0.1] 9107tok
  - $ python -m py_compile fastapi/dependencies/utils.py
  - → exit=0: 
- **39** t+88.8 [0.335/0.0] 9211tok
  - submit_patch()
  - → ok: {'patch_size': 1087, 'files_changed': 1}
- **40** t+89.2 [0.306/None] 9262tok fin=stop {no-tool-call}
  - thought: <|channel>thought <channel|>
  - (no tool call)
  - → text: 
