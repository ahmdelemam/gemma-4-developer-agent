# fastapi_14356 — FAILED · wrong-fix + regression

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix + regression, late-first-edit (call 31), no-tests-after-last-edit, compacted x1
- budget: tool calls counted 35 / emitted 37 (malformed 0) · LLM calls 39 · wall 121.5s (LLM 97.4s, tools 5.3s)
- context: max prompt 14339 tok · max completion 354 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 31 · edits 1/1 ok · tests run 0 (0 after last edit) · max identical streak 1
- near-duplicate consecutive calls 5 · scratch scripts written before the first edit 9
- compaction summaries built from agent history: 0/1
- visible reasoning in 1/38 responses · agent tool results with env errors: 0
- command mix: read_file=14, write-scratch=9, search=9, edit=1, run-script=1, compile=1, get_status=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+9/-2) · agent ['fastapi/dependencies/utils.py'] (+5/-2)
  - `fastapi/dependencies/utils.py`: first seen call 2, read 3, edited 31, in patch True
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
index 2b2e6c5a..b498a073 100644
--- a/fastapi/dependencies/utils.py
+++ b/fastapi/dependencies/utils.py
@@ -791,9 +791,12 @@ def request_params_to_args(
         processed_keys.add(alias or field.alias)
         processed_keys.add(field.name)
 
-    for key, value in received_params.items():
+    for key in received_params:
         if key not in processed_keys:
-            params_to_process[key] = value
+            if isinstance(received_params, (ImmutableMultiDict, Headers)):
+                params_to_process[key] = received_params.getlist(key)
+            else:
+                params_to_process[key] = received_params.get(key)
 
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
- **0** t+0.0 [9.191/1.3] 6194tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) r …[+514 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_06ff9124-aec_l_bo0kz3/tmp/repro.py", line 40, in <module> raise e File "/tmp/swegemma_sandbox_06ff9124-aec_l_bo0kz3/tmp/repro.py", line 36, in <module> test_pass_extra_list() ~~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_06ff9124-aec_l_bo0kz3/tmp/repro.py", line 29, in test_pass_extra_list assert resp.json() == { ^^^^^^^^^^^^^^^^ ...<2 lines>... } ^ AssertionError [exit=1] Assertion failed: Trac …[+28 chars]
- **1** t+10.5 [1.822/0.0] 6994tok
  - $ grep -rn "Query" --include=*.py . | grep "params" | head -20 grep -rn "Header" --include=*.py . | grep "params" | head -20
  - → exit=0: ./docs_src/path_params_numeric_validations/tutorial001_py310.py:1:from fastapi import FastAPI, Path, Query ./docs_src/path_params_numeric_validations/tutorial001_py310.py:9: q: str | None = Query(default=None, alias="item-query"), ./docs_src/path_params_numeric_validations/tutorial006.py:1:from fastapi import FastAPI, Path, Query ./docs_src/path_params_numeric_validations/tutorial006.py:11: size: float = Query(gt=0, lt=10.5), ./docs_src/path_params_numeric_validations/tutoria …[+206 chars]
- **2** t+12.3 [2.444/0.1] 8715tok {tool-error}
  - $ grep -rn "solve_dependencies" --include=*.py . grep -rn "get_request_params" --include=*.py . grep -rn "extract_request_params" --include=*.py .
  - → error: CommandError: ./fastapi/dependencies/utils.py:565:async def solve_dependencies( ./fastapi/dependencies/utils.py:616: solved_result = await solve_dependencies( ./fastapi/routing.py:46: solve_dependencies, ./fastapi/routing.py:381: solved_result = await solve_dependencies( ./fastapi/routing.py:451: solved_result = await solve_dependencies( [exit=1] ./fastapi/dependencies/utils.py:565:async def solve_dependencies( ./fastapi/dependencies/utils.py:616: solved_result = await solve_ …[+27 chars]
- **3** t+14.8 [0.992/0.0] 9057tok
  - read fastapi/dependencies/utils.py L565-
  - → ok: 150 lines TRUNCATED
- **4** t+15.8 [1.964/0.0] 10942tok
  - read fastapi/dependencies/utils.py L680-714
  - → ok: 35 lines
- **5** t+17.8 [1.101/0.0] 11477tok
  - $ grep -rn "request_params_to_args" --include=*.py .
  - → exit=0: ./fastapi/dependencies/utils.py:652: path_values, path_errors = request_params_to_args( ./fastapi/dependencies/utils.py:655: query_values, query_errors = request_params_to_args( ./fastapi/dependencies/utils.py:658: header_values, header_errors = request_params_to_args( ./fastapi/dependencies/utils.py:661: cookie_values, cookie_errors = request_params_to_args( ./fastapi/dependencies/utils.py:747:def request_params_to_args(
- **6** t+18.9 [0.867/0.0] 11703tok
  - read fastapi/dependencies/utils.py L747-
  - → ok: 150 lines TRUNCATED
- **7** t+19.8 [2.045/0.0] 13540tok
  - read fastapi/dependencies/utils.py L770-810
  - → ok: 41 lines
- **8** t+21.9 [1.308/0.0] 14137tok
  - $ grep -rn "_get_multidict_value" --include=*.py .
  - → exit=0: ./fastapi/dependencies/utils.py:723:def _get_multidict_value( ./fastapi/dependencies/utils.py:788: value = _get_multidict_value(field, received_params, alias=alias) ./fastapi/dependencies/utils.py:810: value = _get_multidict_value(field, received_params) ./fastapi/dependencies/utils.py:876: value = _get_multidict_value(field, received_body)
- **9** t+23.2 [1.087/0.0] 14339tok
  - read fastapi/dependencies/utils.py L723-750
  - → ok: 28 lines
  ── compaction-summary-request @call 10
     summary the model will continue from: The conversation consists of a problem statement provided to an AI agent regarding a bug in the `fastapi/fastapi` repository. **Problem Summary:** When a `Query` or `Header` parameter is declared as a Pydantic model with `extra="allow"`, providing multiple values for an "extra" (undeclared) parameter results in only the last value being passed to the model validator, instead of the full list of values. **Key Details:** * **Expected Behavior:** If an extra parameter (e.g., `param2`) is passed with multiple values (`["456", "789"]`), the model should receive the entire list. * **Actual Behavior:** Only the last value (`"789"`) is received. * **Context:** The user noted that …[+525 chars]
  ── context-reset (post-compaction) @call 11
- **11** t+31.5 [8.341/0.7] 4520tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) r …[+535 chars]
  - → error: CommandError: AssertionError: [exit=1] AssertionError:
- **12** t+40.5 [1.097/0.0] 4897tok
  - read fastapi/dependencies/utils.py L790-805
  - → ok: 16 lines
- **13** t+41.6 [1.082/0.0] 5226tok
  - read fastapi/dependencies/utils.py L723-740
  - → ok: 18 lines
- **14** t+42.7 [1.004/0.0] 5551tok
  - read fastapi/dependencies/utils.py L780-795
  - → ok: 16 lines
- **15** t+43.7 [0.792/0.0] 5844tok
  - $ grep -rn "ImmutableMultiDict" --include=*.py .
  - → exit=0: ./fastapi/dependencies/utils.py:71: ImmutableMultiDict, ./fastapi/dependencies/utils.py:727: if is_sequence_field(field) and isinstance(values, (ImmutableMultiDict, Headers)):
- **16** t+44.5 [0.875/0.0] 5971tok
  - read fastapi/dependencies/utils.py L60-75
  - → ok: 16 lines
- **17** t+45.4 [5.699/0.1] 6231tok
  - $ cat > /tmp/test_multidict.py <<'EOF' from starlette.datastructures import QueryParams, ImmutableMultiDict from starlette.datastructures import Headers qp = QueryParams({"param": "123", "param2": ["456", "789"]}) print(f"QueryParams: {qp.items()}") print(f"QueryParams get: {qp.get('param2')}") imd = ImmutableMultiDict([("param", "123"), ("param2", "456"), ("param2", "789")]) p …[+332 chars]
  - → exit=0: QueryParams: dict_items([('param', '123'), ('param2', "['456', '789']")]) QueryParams get: ['456', '789'] ImmutableMultiDict items: dict_items([('param', '123'), ('param2', '789')]) ImmutableMultiDict get: 789 ImmutableMultiDict getlist: ['456', '789'] Headers: Headers({'param': '123', 'param2': '456'})
- **18** t+51.2 [7.307/0.1] 6659tok
  - $ cat > /tmp/test_multidict_2.py <<'EOF' from starlette.datastructures import QueryParams, ImmutableMultiDict, Headers # Simulate how FastAPI might receive QueryParams from Starlette # In Starlette, request.query_params is a QueryParams object. # QueryParams inherits from MultiDict (via starlette.datastructures.QueryParams) # Actually, let's check what QueryParams is. qp = Quer …[+590 chars]
  - → exit=0: QueryParams items: [('param', '123'), ('param2', '789')] QueryParams get: 789 QueryParams getlist: ['456', '789'] ImmutableMultiDict items: [('param', '123'), ('param2', '789')] ImmutableMultiDict get: 789 ImmutableMultiDict getlist: ['456', '789']
- **19** t+58.7 [1.19/0.0] 7129tok
  - read fastapi/dependencies/utils.py L790-800
  - → ok: 11 lines
- **20** t+59.9 [3.228/0.1] 7380tok
  - $ cat > /tmp/test_multidict_3.py <<'EOF' from starlette.datastructures import QueryParams, ImmutableMultiDict, Headers qp = QueryParams([("param", "123"), ("param2", "456"), ("param2", "789")]) print(f"qp.items(): {list(qp.items())}") print(f"qp.getlist('param2'): {qp.getlist('param2')}") EOF python3 /tmp/test_multidict_3.py
  - → exit=0: qp.items(): [('param', '123'), ('param2', '789')] qp.getlist('param2'): ['456', '789']
- **21** t+63.2 [0.95/0.0] 7604tok
  - read fastapi/dependencies/utils.py L723-735
  - → ok: 13 lines
- **22** t+64.2 [0.982/0.1] 7883tok {tool-error}
  - $ grep -n "class QueryParams" $(grep -rl "QueryParams" . | head -1)
  - → error: CommandError: [exit=1]
- **23** t+65.3 [0.629/0.2] 7980tok {tool-error}
  - $ grep -rn "class QueryParams" .
  - → error: CommandError: [exit=1]
- **24** t+66.2 [2.653/0.1] 8065tok
  - $ cat > /tmp/test_multidict_4.py <<'EOF' from starlette.datastructures import QueryParams, ImmutableMultiDict, Headers print(f"QueryParams is: {QueryParams}") print(f"ImmutableMultiDict is: {ImmutableMultiDict}") print(f"isinstance(QueryParams(), ImmutableMultiDict): {isinstance(QueryParams(), ImmutableMultiDict)}") EOF python3 /tmp/test_multidict_4.py
  - → exit=0: QueryParams is: <class 'starlette.datastructures.QueryParams'> ImmutableMultiDict is: <class 'starlette.datastructures.ImmutableMultiDict'> isinstance(QueryParams(), ImmutableMultiDict): True
- **25** t+69.0 [0.965/0.0] 8269tok
  - read fastapi/dependencies/utils.py L790-798
  - → ok: 9 lines
- **26** t+69.9 [3.551/0.1] 8478tok
  - $ cat > /tmp/test_multidict_5.py <<'EOF' from starlette.datastructures import QueryParams, ImmutableMultiDict, Headers qp = QueryParams([("param", "123"), ("param2", "456"), ("param2", "789")]) print(f"qp.items(): {list(qp.items())}") print(f"qp.getlist('param2'): {qp.getlist('param2')}") print(f"type(qp): {type(qp)}") EOF python3 /tmp/test_multidict_5.py
  - → exit=0: qp.items(): [('param', '123'), ('param2', '789')] qp.getlist('param2'): ['456', '789'] type(qp): <class 'starlette.datastructures.QueryParams'>
- **27** t+73.6 [0.981/0.0] 8733tok
  - read fastapi/dependencies/utils.py L723-730
  - → ok: 8 lines
- **28** t+74.6 [7.09/0.7] 8952tok {tool-error}
  - $ cat > /tmp/repro_fixed.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) …[+547 chars]
  - → error: CommandError: AssertionError: [exit=1] AssertionError:
- **29** t+82.4 [8.071/0.6] 9333tok
  - $ cat > /tmp/test_repro_debug.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel from fastapi.dependencies.utils import request_params_to_args app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} # We need to simulate what happens inside FastAPI # The issue is in request …[+696 chars]
  - → exit=0: QueryParams: param=123&param2=456&param2=789 Items: [('param', '123'), ('param2', '789')] Getlist param2: ['456', '789'] params_to_process: {'param2': '789'}
- **30** t+91.1 [1.011/0.0] 9807tok
  - read fastapi/dependencies/utils.py L790-797
  - → ok: 8 lines
- **31** t+92.1 [6.601/0.1] 10040tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' for key, value in received_params.items(): if key not in processed_keys: params_to_process[key] = value OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' for key in received_params: if key not in processed_keys: if isinstance(received_params, (ImmutableMultiDict, Headers)): params_to_process[key …[+449 chars]
  - → exit=0: edited
- **32** t+98.8 [0.672/0.7] 10403tok
  - $ python3 /tmp/repro.py
  - → exit=0: Test passed!
- **33** t+100.1 [0.876/0.0] 10508tok
  - $ grep -rln "request_params_to_args" tests | head -3
  - → exit=0: 
- **34** t+101.0 [0.841/0.2] 10617tok {tool-error}
  - $ grep -rln "request_params_to_args" . | grep tests
  - → error: CommandError: [exit=1]
- **35** t+102.1 [0.794/0.1] 10745tok
  - $ python -m py_compile fastapi/dependencies/utils.py
  - → exit=0: 
- **36** t+102.9 [0.336/0.0] 10849tok
  - get_status()
  - → ok: {'tool_calls_used': 35, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 5, 'max_tool_calls': 40, 'time_seconds_remaining': 256.71111396900005, 'max_time_minutes': 6, 'agent_elapsed_seconds': 103.2888868289997, 'max_turns': 60, 'command_timeout_seconds': 120}
- **37** t+103.3 [0.377/0.0] 11012tok
  - submit_patch()
  - → ok: {'patch_size': 799, 'files_changed': 1}
- **38** t+103.7 [6.586/None] 11062tok fin=stop {no-tool-call}
  - thought: The issue was that when a Pydantic model with `extra="allow"` was used for `Query` or `Header` parameters, any extra parameters passed with multiple values were only partially captured. Specifically, the code was iterating over `received_params.items()`, which for `ImmutableMultiDict` (used by `QueryParams` and `Headers`) only returns the last value for each key. I fixed this b …[+681 chars]
  - (no tool call)
  - → text: 
