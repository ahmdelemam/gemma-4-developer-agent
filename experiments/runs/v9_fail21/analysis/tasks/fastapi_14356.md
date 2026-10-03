# fastapi_14356 — FAILED · wrong-fix + regression

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix + regression, undeclared-tool-call
- budget: tool calls counted 18 / emitted 19 (malformed 0) · LLM calls 20 · wall 58.8s (LLM 41.0s, tools 6.5s)
- context: max prompt 13454 tok · max completion 306 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 15 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 2
- near-duplicate consecutive calls 3 · scratch scripts written before the first edit 1
- visible reasoning in 1/20 responses · agent tool results with env errors: 0
- command mix: search=5, view=5, read_file=3, write-scratch=1, run_skill_script=1, edit=1, run-script=1, test=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+9/-2) · agent ['fastapi/dependencies/utils.py'] (+4/-1)
  - `fastapi/dependencies/utils.py`: first seen call 2, read 3, edited 15, in patch True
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
index 2b2e6c5a..237d6ad6 100644
--- a/fastapi/dependencies/utils.py
+++ b/fastapi/dependencies/utils.py
@@ -793,7 +793,10 @@ def request_params_to_args(
 
     for key, value in received_params.items():
         if key not in processed_keys:
-            params_to_process[key] = value
+            if isinstance(received_params, (ImmutableMultiDict, Headers)):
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
- **0** t+0.0 [9.657/1.4] 6993tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) r …[+509 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_4ea7c3b7-7af_963mucer/tmp/repro.py", line 40, in <module> raise e File "/tmp/swegemma_sandbox_4ea7c3b7-7af_963mucer/tmp/repro.py", line 36, in <module> test_pass_extra_list() ~~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_4ea7c3b7-7af_963mucer/tmp/repro.py", line 29, in test_pass_extra_list assert resp.json() == { ^^^^^^^^^^^^^^^^ ...<2 lines>... } ^ AssertionError [exit=1] Test failed: Traceback …[+27 chars]
- **1** t+11.0 [1.608/0.7] 7763tok {undeclared-tool}
  - run_skill_script({"args": ["\"Query\"", "\"Header\"", "\"extra\"", "\"model\""], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 53 source files, 423 test files (paths relative to the repo root); terms: extra, header, model, query\nSource files (best first; similar scores = equally likely, compare …[+1984 chars]
- **2** t+13.4 [1.358/0.0] 8685tok
  - $ grep -rn "request_params_to_args" fastapi/dependencies/utils.py
  - → exit=0: 652: path_values, path_errors = request_params_to_args( 655: query_values, query_errors = request_params_to_args( 658: header_values, header_errors = request_params_to_args( 661: cookie_values, cookie_errors = request_params_to_args( 747:def request_params_to_args(
- **3** t+14.7 [0.816/0.0] 8855tok
  - read fastapi/dependencies/utils.py L747-
  - → ok: 150 lines TRUNCATED
- **4** t+15.6 [1.914/0.0] 10639tok
  - $ sed -n '780,815p' fastapi/dependencies/utils.py
  - → exit=0: field.field_info, "convert_underscores", default_convert_underscores ) if convert_underscores: alias = ( field.alias if field.alias != field.name else field.name.replace("_", "-") ) value = _get_multidict_value(field, received_params, alias=alias) if value is not None: params_to_process[field.name] = value processed_keys.add(alias or field.alias) processed_keys.add(field.name) for key, value in received_params.items(): if key not in processed_keys: params_to_process[key] = va …[+24 chars]
- **5** t+17.5 [1.102/0.0] 11138tok
  - $ grep -n "_get_multidict_value" fastapi/dependencies/utils.py
  - → exit=0: 723:def _get_multidict_value( 788: value = _get_multidict_value(field, received_params, alias=alias) 810: value = _get_multidict_value(field, received_params) 876: value = _get_multidict_value(field, received_body)
- **6** t+18.6 [1.016/0.0] 11294tok
  - read fastapi/dependencies/utils.py L723-745
  - → ok: 23 lines
- **7** t+19.6 [1.128/0.0] 11631tok
  - $ sed -n '795,805p' fastapi/dependencies/utils.py
  - → exit=0: if key not in processed_keys: params_to_process[key] = value if single_not_embedded_field: field_info = first_field.field_info assert isinstance(field_info, (params.Param, temp_pydantic_v1_params.Param)), ( "Params must be subclasses of Param" ) loc: Tuple[str, ...] = (field_info.in_.value,) v_, errors_ = _validate_value_with_model_field( field=first_field, value=params_to_process, values=values, loc=loc
- **8** t+20.8 [0.874/0.0] 11853tok
  - $ grep -n "ImmutableMultiDict" fastapi/dependencies/utils.py
  - → exit=0: 71: ImmutableMultiDict, 727: if is_sequence_field(field) and isinstance(values, (ImmutableMultiDict, Headers)):
- **9** t+21.7 [0.839/0.0] 11954tok {tool-error}
  - $ grep -n "from .* import ImmutableMultiDict" fastapi/dependencies/utils.py
  - → error: CommandError: [exit=1]
- **10** t+22.5 [0.902/0.0] 12038tok
  - $ grep -n "ImmutableMultiDict" fastapi/dependencies/utils.py | head -n 1
  - → exit=0: 71: ImmutableMultiDict,
- **11** t+23.4 [0.912/0.0] 12117tok
  - read fastapi/dependencies/utils.py L60-75
  - → ok: 16 lines
- **12** t+24.4 [1.083/0.0] 12371tok
  - $ sed -n '795,800p' fastapi/dependencies/utils.py
  - → exit=0: if key not in processed_keys: params_to_process[key] = value if single_not_embedded_field: field_info = first_field.field_info assert isinstance(field_info, (params.Param, temp_pydantic_v1_params.Param)), (
  - ⟳ identical call and result repeated 1 more time(s): calls 13–13
- **14** t+26.4 [0.936/0.0] 12665tok
  - $ sed -n '794,800p' fastapi/dependencies/utils.py
  - → exit=0: for key, value in received_params.items(): if key not in processed_keys: params_to_process[key] = value if single_not_embedded_field: field_info = first_field.field_info assert isinstance(field_info, (params.Param, temp_pydantic_v1_params.Param)), (
- **15** t+27.4 [7.156/0.1] 12826tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' for key, value in received_params.items(): if key not in processed_keys: params_to_process[key] = value OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' for key, value in received_params.items(): if key not in processed_keys: if isinstance(received_params, (ImmutableMultiDict, Headers)): params …[+509 chars]
  - → exit=0: edited, compiles
- **16** t+34.6 [0.824/0.7] 13168tok
  - $ python3 /tmp/repro.py
  - → exit=0: Test passed!
- **17** t+36.1 [0.945/3.6] 13230tok {undeclared-tool}
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: fastapi/dependencies/utils.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nTest passed!\nTests: tests/test_multipart_installation.py -> 11 passed in 0.30s\nOK: imports fine …[+105 chars]
- **18** t+40.6 [0.419/0.0] 13409tok
  - submit_patch()
  - → ok: {'patch_size': 657, 'files_changed': 1}
- **19** t+41.1 [6.597/None] 13454tok fin=stop {no-tool-call}
  - thought: The issue was that when using a Pydantic model for `Query` or `Header` parameters with `extra="allow"`, extra parameters passed as lists were only being captured as their last value. This occurred because the code was iterating over `received_params.items()`, which for `ImmutableMultiDict` (used by Starlette for query params) and `Headers` returns only the last value for each k …[+664 chars]
  - (no tool call)
  - → text: 
