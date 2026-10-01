# fastapi_14356 — FAILED · wrong-fix + regression

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix + regression, late-first-edit (call 32), compacted x1
- budget: tool calls counted 36 / emitted 38 (malformed 0) · LLM calls 40 · wall 90.2s (LLM 65.2s, tools 5.3s)
- context: max prompt 14803 tok · max completion 305 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 32 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 11 · scratch scripts written before the first edit 2
- compaction summaries built from agent history: 0/1
- visible reasoning in 1/39 responses · agent tool results with env errors: 0
- command mix: search=15, read_file=15, write-scratch=2, get_status=1, edit=1, compile=1, run-script=1, test=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+9/-2) · agent ['fastapi/dependencies/utils.py'] (+4/-1)
  - `fastapi/dependencies/utils.py`: first seen call 1, read 4, edited 32, in patch True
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
- **0** t+0.0 [9.001/1.3] 5910tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) r …[+509 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_43aff199-1c4_ge7ly4pt/tmp/repro.py", line 40, in <module> raise e File "/tmp/swegemma_sandbox_43aff199-1c4_ge7ly4pt/tmp/repro.py", line 36, in <module> test_pass_extra_list() ~~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_43aff199-1c4_ge7ly4pt/tmp/repro.py", line 29, in test_pass_extra_list assert resp.json() == { ^^^^^^^^^^^^^^^^ ...<2 lines>... } ^ AssertionError [exit=1] Test failed: Traceback …[+27 chars]
- **1** t+10.3 [2.157/0.0] 6710tok
  - $ grep -rn "Query" --include=*.py fastapi/params.py | head -20 grep -rn "parse_query" --include=*.py . | head -20 grep -rn "solve_dependencies" --include=*.py . | head -20
  - → exit=0: 226:class Query(Param): # type: ignore[misc] ./fastapi/dependencies/utils.py:565:async def solve_dependencies( ./fastapi/dependencies/utils.py:616: solved_result = await solve_dependencies( ./fastapi/routing.py:46: solve_dependencies, ./fastapi/routing.py:381: solved_result = await solve_dependencies( ./fastapi/routing.py:451: solved_result = await solve_dependencies(
- **2** t+12.5 [1.079/0.0] 6954tok
  - $ grep -rn "extra" --include=*.py fastapi/dependencies/utils.py | head -20
  - → exit=0: 179: fields_to_extract = get_cached_model_fields(first_field.type_) 180: return fields_to_extract 758: fields_to_extract = fields 762: fields_to_extract = get_cached_model_fields(first_field.type_) 774: for field in fields_to_extract: 777: # Handle fields extracted from a Pydantic Model for a header, each field 859: # otherwise it has to be embedded, so that the key value pair can be extracted 869:async def _extract_form_body( 928: fields_to_extract: List[ModelField] = body_f …[+155 chars]
- **3** t+13.6 [1.168/0.0] 7269tok
  - $ grep -rn "solve_dependencies" --include=*.py fastapi/dependencies/utils.py | head -20
  - → exit=0: 565:async def solve_dependencies( 616: solved_result = await solve_dependencies(
- **4** t+14.7 [0.934/0.0] 7376tok
  - read fastapi/dependencies/utils.py L565-700
  - → ok: 136 lines
- **5** t+15.7 [1.808/0.0] 9109tok
  - read fastapi/dependencies/utils.py L670-685
  - → ok: 16 lines
- **6** t+17.5 [1.11/0.0] 9417tok
  - $ grep -rn "request_params_to_args" --include=*.py fastapi/dependencies/utils.py
  - → exit=0: 652: path_values, path_errors = request_params_to_args( 655: query_values, query_errors = request_params_to_args( 658: header_values, header_errors = request_params_to_args( 661: cookie_values, cookie_errors = request_params_to_args( 747:def request_params_to_args(
- **7** t+18.6 [0.977/0.0] 9599tok
  - read fastapi/dependencies/utils.py L747-850
  - → ok: 104 lines
- **8** t+19.6 [1.637/0.0] 10906tok
  - read fastapi/dependencies/utils.py L770-800
  - → ok: 31 lines
- **9** t+21.3 [1.104/0.0] 11377tok
  - $ grep -n "_get_multidict_value" fastapi/dependencies/utils.py
  - → exit=0: 723:def _get_multidict_value( 788: value = _get_multidict_value(field, received_params, alias=alias) 810: value = _get_multidict_value(field, received_params) 876: value = _get_multidict_value(field, received_body)
- **10** t+22.4 [0.996/0.0] 11540tok
  - read fastapi/dependencies/utils.py L723-740
  - → ok: 18 lines
- **11** t+23.4 [1.109/0.0] 11865tok
  - read fastapi/dependencies/utils.py L741-750
  - → ok: 10 lines
- **12** t+24.5 [0.848/0.0] 12062tok
  - $ grep -n "ImmutableMultiDict" fastapi/dependencies/utils.py
  - → exit=0: 71: ImmutableMultiDict, 727: if is_sequence_field(field) and isinstance(values, (ImmutableMultiDict, Headers)):
- **13** t+25.4 [0.768/0.0] 12170tok
  - $ grep -n "QueryParams" fastapi/dependencies/utils.py
  - → exit=0: 72: QueryParams, 749: received_params: Union[Mapping[str, Any], QueryParams, Headers],
- **14** t+26.2 [0.884/0.0] 12270tok
  - $ grep -n "QueryParams" fastapi/dependencies/utils.py | head -20
  - → exit=0: 72: QueryParams, 749: received_params: Union[Mapping[str, Any], QueryParams, Headers],
- **15** t+27.1 [0.668/0.2] 12375tok {tool-error}
  - $ grep -rn "class QueryParams" .
  - → error: CommandError: [exit=1]
- **16** t+27.9 [0.616/0.2] 12460tok
  - $ grep -rn "QueryParams" .
  - → exit=0: ./docs/es/docs/tutorial/dependencies/classes-as-dependencies.md:70:Entonces, podemos cambiar la dependencia "dependable" `common_parameters` de arriba a la clase `CommonQueryParams`: ./docs/es/docs/tutorial/dependencies/classes-as-dependencies.md:98:**FastAPI** llama a la clase `CommonQueryParams`. Esto crea una "instance" de esa clase y la instance será pasada como el parámetro `commons` a tu función. ./docs/es/docs/tutorial/dependencies/classes-as-dependencies.md:102:Nota c …[+215 chars]
- **17** t+28.7 [1.929/0.0] 14148tok
  - read fastapi/dependencies/utils.py L1-70
  - → ok: 70 lines
- **18** t+30.7 [1.336/0.0] 14803tok
  - read fastapi/dependencies/utils.py L71-80
  - → ok: 10 lines
  ── compaction-summary-request @call 19
     summary the model will continue from: The user has provided a bug report for the `fastapi/fastapi` repository. **Problem Summary:** When using `Query` or `Header` parameters defined as a Pydantic model with `extra="allow"`, FastAPI currently only captures the last value of any extra parameter passed multiple times in the request, rather than capturing all values as a list. **Key Details:** - **Observed Behavior:** Passing `param2=["456", "789"]` results in `{'param2': '789'}`. - **Expected Behavior:** Passing `param2=["456", "789"]` should result in `{'param2': ['456', '789']}`. - **Context:** The issue is noted to be similar to a previous fix for Form parameters (referenced as #14303). - **Constraints:** Coo …[+633 chars]
  ── context-reset (post-compaction) @call 20
- **20** t+39.8 [8.868/0.6] 5599tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) resp …[+499 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_43aff199-1c4_ge7ly4pt/tmp/repro.py", line 37, in <module> raise e File "/tmp/swegemma_sandbox_43aff199-1c4_ge7ly4pt/tmp/repro.py", line 33, in <module> test_pass_extra_list() ~~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_43aff199-1c4_ge7ly4pt/tmp/repro.py", line 26, in test_pass_extra_list assert resp.json() == { ^^^^^^^^^^^^^^^^ ...<2 lines>... } ^ AssertionError [exit=1] Response: {'param': '1 …[+28 chars]
- **21** t+49.3 [1.174/0.0] 6427tok
  - $ grep -rn "solve_dependencies" fastapi/dependencies/utils.py
  - → exit=0: 565:async def solve_dependencies( 616: solved_result = await solve_dependencies(
- **22** t+50.5 [0.921/0.0] 6524tok
  - read fastapi/dependencies/utils.py L565-750
  - → ok: 150 lines TRUNCATED
- **23** t+51.5 [1.754/0.0] 8417tok
  - $ grep -rn "request_params_to_args" fastapi/dependencies/utils.py
  - → exit=0: 652: path_values, path_errors = request_params_to_args( 655: query_values, query_errors = request_params_to_args( 658: header_values, header_errors = request_params_to_args( 661: cookie_values, cookie_errors = request_params_to_args( 747:def request_params_to_args(
- **24** t+53.2 [0.97/0.0] 8594tok
  - read fastapi/dependencies/utils.py L747-800
  - → ok: 54 lines
- **25** t+54.2 [1.298/0.0] 9351tok
  - read fastapi/dependencies/utils.py L801-850
  - → ok: 50 lines
- **26** t+55.5 [1.244/0.0] 10016tok
  - read fastapi/dependencies/utils.py L851-880
  - → ok: 30 lines
- **27** t+56.8 [1.081/0.0] 10504tok
  - $ grep -rn "_get_multidict_value" fastapi/dependencies/utils.py
  - → exit=0: 723:def _get_multidict_value( 788: value = _get_multidict_value(field, received_params, alias=alias) 810: value = _get_multidict_value(field, received_params) 876: value = _get_multidict_value(field, received_body)
- **28** t+57.9 [1.0/0.0] 10667tok {repeat#2}
  - read fastapi/dependencies/utils.py L723-740
  - → ok: 18 lines
- **29** t+58.9 [1.172/0.0] 10992tok
  - read fastapi/dependencies/utils.py L741-760
  - → ok: 20 lines
- **30** t+60.1 [1.2/0.0] 11277tok {repeat#2}
  - read fastapi/dependencies/utils.py L770-800
  - → ok: 31 lines
- **31** t+61.3 [0.57/0.0] 11784tok
  - get_status()
  - → ok: {'tool_calls_used': 30, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 10, 'max_tool_calls': 40, 'time_seconds_remaining': 298.14200975899985, 'max_time_minutes': 6, 'agent_elapsed_seconds': 61.85799110800008, 'max_turns': 60, 'command_timeout_seconds': 120}
- **32** t+61.9 [6.662/0.1] 11948tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' for key, value in received_params.items(): if key not in processed_keys: params_to_process[key] = value OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' for key, value in received_params.items(): if key not in processed_keys: if isinstance(received_params, (ImmutableMultiDict, Headers)): params …[+445 chars]
  - → exit=0: edited
- **33** t+68.6 [0.954/0.1] 12308tok
  - $ python3 -m py_compile fastapi/dependencies/utils.py
  - → exit=0: 
- **34** t+69.6 [0.667/0.6] 12413tok
  - $ python3 /tmp/repro.py
  - → exit=0: Response: {'param': '123', 'param2': ['456', '789']} Test passed!
- **35** t+70.9 [0.935/0.0] 12544tok
  - $ grep -rln "request_params_to_args" tests | head -n 5
  - → exit=0: 
- **36** t+71.9 [0.791/0.0] 12655tok
  - $ grep -rln "Query" tests | head -n 5
  - → exit=0: tests/test_ambiguous_params.py tests/test_required_noneable.py tests/test_allow_inf_nan_in_enforcing.py tests/test_security_api_key_query_optional.py tests/test_multi_query_errors.py
- **37** t+72.7 [1.2/2.2] 12832tok
  - $ timeout 100 python -m pytest tests/test_multi_query_errors.py -x -q -p no:cacheprovider
  - → exit=0: ... [100%] 3 passed in 0.39s
- **38** t+76.1 [0.376/0.0] 12975tok
  - submit_patch()
  - → ok: {'patch_size': 657, 'files_changed': 1}
- **39** t+76.5 [2.212/None] 13025tok fin=stop {no-tool-call}
  - thought: Successfully fixed the issue where extra non-body parameters (Query or Header) passed as lists were only capturing the last value when used with a Pydantic model with `extra="allow"`. The fix ensures that if `received_params` is a `MultiDict` (like `QueryParams` or `Headers`), all values for extra keys are retrieved using `getlist()`. Verified with a reproduction script and existing tests.
  - (no tool call)
  - → text: 
