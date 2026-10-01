# fastapi_14356 — FAILED · wrong-fix + regression

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix + regression, identical-call-streak x5, late-first-edit (call 33), compacted x1
- budget: tool calls counted 37 / emitted 39 (malformed 0) · LLM calls 41 · wall 104.3s (LLM 79.4s, tools 5.9s)
- context: max prompt 14367 tok · max completion 304 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 33 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 5
  - streak ×5 from call 14, ended by compaction: $ python3 -c "from starlette.datastructures import QueryParams; q = QueryParams([('param', '123'), ( …[+118 chars]
- near-duplicate consecutive calls 4 · scratch scripts written before the first edit 2
- compaction summaries built from agent history: 0/1
- visible reasoning in 1/40 responses · agent tool results with env errors: 0 · longest action cycle: period 1 × 5
- command mix: search=14, read_file=10, run-script=8, write-scratch=2, edit=1, compile=1, test=1, get_status=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+9/-2) · agent ['fastapi/dependencies/utils.py'] (+4/-1)
  - `fastapi/dependencies/utils.py`: first seen call 2, read 3, edited 33, in patch True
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
- **0** t+0.0 [8.909/1.3] 5910tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) r …[+509 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_6d76804b-a1c_n94lxu9c/tmp/repro.py", line 40, in <module> raise e File "/tmp/swegemma_sandbox_6d76804b-a1c_n94lxu9c/tmp/repro.py", line 36, in <module> test_pass_extra_list() ~~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_6d76804b-a1c_n94lxu9c/tmp/repro.py", line 29, in test_pass_extra_list assert resp.json() == { ^^^^^^^^^^^^^^^^ ...<2 lines>... } ^ AssertionError [exit=1] Test failed: Traceback …[+27 chars]
- **1** t+10.2 [1.824/0.0] 6734tok
  - $ grep -rn "Query" --include=*.py fastapi/params.py | head -20 grep -rn "solve_dependencies" --include=*.py fastapi/dependencies.py | head -20
  - → exit=0: 226:class Query(Param): # type: ignore[misc] [stderr] grep: fastapi/dependencies.py: No such file or directory
- **2** t+12.1 [0.914/0.0] 6868tok
  - $ find fastapi -name "*.py" | xargs grep -l "solve_dependencies"
  - → exit=0: fastapi/dependencies/utils.py fastapi/routing.py
- **3** t+13.0 [0.579/0.0] 6960tok
  - read fastapi/dependencies/utils.py
  - → ok: 150 lines TRUNCATED
- **4** t+13.6 [1.443/0.0] 8403tok
  - $ grep -n "solve_dependencies" fastapi/dependencies/utils.py
  - → exit=0: 565:async def solve_dependencies( 616: solved_result = await solve_dependencies(
- **5** t+15.1 [0.938/0.0] 8500tok
  - read fastapi/dependencies/utils.py L565-750
  - → ok: 150 lines TRUNCATED
- **6** t+16.0 [1.874/0.0] 10393tok
  - $ grep -n "request_params_to_args" fastapi/dependencies/utils.py
  - → exit=0: 652: path_values, path_errors = request_params_to_args( 655: query_values, query_errors = request_params_to_args( 658: header_values, header_errors = request_params_to_args( 661: cookie_values, cookie_errors = request_params_to_args( 747:def request_params_to_args(
- **7** t+17.9 [1.004/0.0] 10570tok
  - read fastapi/dependencies/utils.py L747-850
  - → ok: 104 lines
- **8** t+18.9 [1.587/0.0] 11877tok
  - $ grep -n "_get_multidict_value" fastapi/dependencies/utils.py
  - → exit=0: 723:def _get_multidict_value( 788: value = _get_multidict_value(field, received_params, alias=alias) 810: value = _get_multidict_value(field, received_params) 876: value = _get_multidict_value(field, received_body)
- **9** t+20.5 [1.002/0.0] 12040tok
  - read fastapi/dependencies/utils.py L723-760
  - → ok: 38 lines
- **10** t+21.5 [1.199/0.0] 12534tok
  - read fastapi/dependencies/utils.py L780-820
  - → ok: 41 lines
- **11** t+22.7 [2.626/0.1] 13149tok
  - $ python3 -c "from starlette.datastructures import QueryParams; q = QueryParams({'param': '123', 'param2': ['456', '789']}); print(f'items: {list(q.items())}'); print(f'getlist: {q.getlist(\"param2\")}')"
  - → exit=0: items: [('param', '123'), ('param2', "['456', '789']")] getlist: ["['456', '789']"]
- **12** t+25.5 [2.372/0.1] 13331tok
  - $ python3 -c "from starlette.datastructures import QueryParams; q = QueryParams([('param', '123'), ('param2', '456'), ('param2', '789')]); print(f'items: {list(q.items())}'); print(f'getlist: {q.getlist(\"param2\")}')"
  - → exit=0: items: [('param', '123'), ('param2', '789')] getlist: ['456', '789']
- **13** t+28.0 [2.138/0.1] 13504tok
  - $ python3 -c "from starlette.datastructures import QueryParams; q = QueryParams({'param': '123', 'param2': ['456', '789']}); print(f'type: {type(q)}'); print(f'items: {list(q.items())}')"
  - → exit=0: type: <class 'starlette.datastructures.QueryParams'> items: [('param', '123'), ('param2', "['456', '789']")]
- **14** t+30.3 [2.521/0.1] 13675tok {repeat#2}
  - $ python3 -c "from starlette.datastructures import QueryParams; q = QueryParams([('param', '123'), ('param2', '456'), ('param2', '789')]); print(f'items: {list(q.items())}'); print(f'getlist: {q.getlist(\"param2\")}')"
  - → exit=0: items: [('param', '123'), ('param2', '789')] getlist: ['456', '789']
  - ⟳ identical call and result repeated 4 more time(s): calls 15–18
  ── compaction-summary-request @call 19
     summary the model will continue from: The conversation established a software engineering task for the `fastapi/fastapi` repository. **Problem Statement:** There is a bug where `Query` or `Header` parameters declared as Pydantic models with `extra="allow"` do not correctly handle extra parameters passed with multiple values. Currently, only the last value of such a parameter is passed to the model validator, whereas it should be passed as a list of all values. **Key Details:** - **Observed Behavior:** Passing `param2=["456", "789"]` results in `{"param2": "789"}`. - **Expected Behavior:** The result should be `{"param2": ["456", "789"]}`. - **Context:** The issue is similar to a known problem with `Form` para …[+510 chars]
  ── context-reset (post-compaction) @call 20
- **20** t+50.1 [7.661/0.7] 3549tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) r …[+512 chars]
  - → error: CommandError: AssertionError: [exit=1] AssertionError:
- **21** t+58.5 [1.276/0.0] 3920tok
  - $ grep -rn "Query" fastapi/params.py | head -20 grep -rn "Header" fastapi/params.py | head -20
  - → exit=0: 226:class Query(Param): # type: ignore[misc] 310:class Header(Param): # type: ignore[misc]
- **22** t+59.8 [0.863/0.0] 4045tok
  - $ grep -rn "solve_dependencies" fastapi/dependencies.py | head -20
  - → exit=0: [stderr] grep: fastapi/dependencies.py: No such file or directory
- **23** t+60.6 [0.843/0.0] 4134tok {repeat#2}
  - $ find fastapi -name "*.py" | xargs grep -l "solve_dependencies"
  - → exit=0: fastapi/dependencies/utils.py fastapi/routing.py
- **24** t+61.5 [0.721/0.0] 4226tok
  - $ grep -rn "Query" fastapi/routing.py | head -20
  - → exit=0: 901: [FastAPI docs for Query Parameters and String Validations](https://fastapi.tiangolo.com/tutorial/query-params-str-validations/#exclude-parameters-from-openapi). 1713: [FastAPI docs for Query Parameters and String Validations](https://fastapi.tiangolo.com/tutorial/query-params-str-validations/#exclude-parameters-from-openapi). 2090: [FastAPI docs for Query Parameters and String Validations](https://fastapi.tiangolo.com/tutorial/query-params-str-validations/#exclude-parame …[+154 chars]
- **25** t+62.2 [0.977/0.0] 4729tok
  - $ grep -rn "solve_dependencies" fastapi/dependencies/utils.py | head -20
  - → exit=0: 565:async def solve_dependencies( 616: solved_result = await solve_dependencies(
- **26** t+63.2 [0.709/0.0] 4831tok
  - read fastapi/dependencies/utils.py L565-
  - → ok: 150 lines TRUNCATED
- **27** t+64.0 [1.68/0.0] 6716tok
  - $ grep -rn "request_params_to_args" fastapi/dependencies/utils.py
  - → exit=0: 652: path_values, path_errors = request_params_to_args( 655: query_values, query_errors = request_params_to_args( 658: header_values, header_errors = request_params_to_args( 661: cookie_values, cookie_errors = request_params_to_args( 747:def request_params_to_args(
- **28** t+65.7 [0.782/0.0] 6893tok
  - read fastapi/dependencies/utils.py L747-
  - → ok: 150 lines TRUNCATED
- **29** t+66.5 [1.84/0.0] 8730tok
  - read fastapi/dependencies/utils.py L770-810
  - → ok: 41 lines
- **30** t+68.3 [1.132/0.0] 9327tok {repeat#2}
  - $ grep -n "_get_multidict_value" fastapi/dependencies/utils.py
  - → exit=0: 723:def _get_multidict_value( 788: value = _get_multidict_value(field, received_params, alias=alias) 810: value = _get_multidict_value(field, received_params) 876: value = _get_multidict_value(field, received_body)
- **31** t+69.5 [1.013/0.0] 9526tok
  - read fastapi/dependencies/utils.py L723-740
  - → ok: 18 lines
- **32** t+70.5 [1.113/0.0] 9886tok
  - read fastapi/dependencies/utils.py L723-735
  - → ok: 13 lines
- **33** t+71.6 [6.664/0.1] 10200tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' for key, value in received_params.items(): if key not in processed_keys: params_to_process[key] = value OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' for key, value in received_params.items(): if key not in processed_keys: if hasattr(received_params, "getlist"): params_to_process[key] = rece …[+422 chars]
  - → exit=0: edited
- **34** t+78.4 [1.149/0.7] 10557tok
  - $ python3 -m py_compile fastapi/dependencies/utils.py python3 /tmp/repro.py
  - → exit=0: Test passed!
- **35** t+80.3 [0.934/0.0] 10677tok
  - $ grep -rln "request_params_to_args" tests | head -n 10
  - → exit=0: 
- **36** t+81.2 [0.813/0.0] 10789tok
  - $ grep -rln "Query" tests | head -n 10
  - → exit=0: tests/test_ambiguous_params.py tests/test_required_noneable.py tests/test_allow_inf_nan_in_enforcing.py tests/test_security_api_key_query_optional.py tests/test_multi_query_errors.py tests/test_security_api_key_query.py tests/test_schema_extra_examples.py tests/test_compat_params_v1.py tests/main.py tests/test_openapi_query_parameter_extension.py
- **37** t+82.1 [1.193/2.3] 11031tok
  - $ timeout 100 python -m pytest tests/test_multi_query_errors.py -x -q -p no:cacheprovider
  - → exit=0: ... [100%] 3 passed in 0.38s
- **38** t+85.6 [0.366/0.0] 11174tok
  - get_status()
  - → ok: {'tool_calls_used': 37, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 3, 'max_tool_calls': 40, 'time_seconds_remaining': 274.06184137200034, 'max_time_minutes': 6, 'agent_elapsed_seconds': 85.93815987299968, 'max_turns': 60, 'command_timeout_seconds': 120}
- **39** t+85.9 [0.381/0.0] 11337tok
  - submit_patch()
  - → ok: {'patch_size': 634, 'files_changed': 1}
- **40** t+86.4 [6.808/None] 11387tok fin=stop {no-tool-call}
  - thought: The issue was that when using a Pydantic model with `extra="allow"` as a `Query` or `Header` parameter, extra parameters passed with multiple values were only being captured as the last value. This happened because `request_params_to_args` in `fastapi/dependencies/utils.py` was iterating over `received_params.items()`, which for `QueryParams` or `Headers` only returns the last  …[+659 chars]
  - (no tool call)
  - → text: 
