# fastapi_14356 — FAILED · wrong-fix + regression

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix + regression, malformed-calls x1, identical-call-streak x5, late-first-edit (call 30), compacted x1, undeclared-tool-call
- budget: tool calls counted 36 / emitted 38 (malformed 1) · LLM calls 40 · wall 102.1s (LLM 76.5s, tools 6.6s)
- context: max prompt 14392 tok · max completion 312 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 30 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 5
  - streak ×5 from call 23, ended by self: read fastapi/dependencies/utils.py L793-797
- near-duplicate consecutive calls 13 · scratch scripts written before the first edit 4
- compaction summaries built from agent history: 0/1
- malformed calls: 1 from call 28 · recovered afterwards: True (edit_file: 0 malformed, valid edit landed later: None) · shapes {'next-arg-glued-into-filepath': 1}
- visible reasoning in 1/39 responses · agent tool results with env errors: 0 · longest action cycle: period 1 × 5
- command mix: read_file=22, search=5, write-scratch=4, run_skill_script=1, edit=1, run-script=1, compile=1, test=1, get_status=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+9/-2) · agent ['fastapi/dependencies/utils.py'] (+2/-2)
  - `fastapi/dependencies/utils.py`: first seen call 2, read 2, edited 30, in patch True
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
index 2b2e6c5a..071c0498 100644
--- a/fastapi/dependencies/utils.py
+++ b/fastapi/dependencies/utils.py
@@ -791,9 +791,9 @@ def request_params_to_args(
         processed_keys.add(alias or field.alias)
         processed_keys.add(field.name)
 
-    for key, value in received_params.items():
+    for key in received_params:
         if key not in processed_keys:
-            params_to_process[key] = value
+            params_to_process[key] = received_params.getlist(key) if hasattr(received_params, "getlist") else received_params[key]
 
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
- **0** t+0.0 [9.549/1.3] 6922tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) r …[+509 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_6951dc7f-cd4_qlihfg13/tmp/repro.py", line 40, in <module> raise e File "/tmp/swegemma_sandbox_6951dc7f-cd4_qlihfg13/tmp/repro.py", line 36, in <module> test_pass_extra_list() ~~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_6951dc7f-cd4_qlihfg13/tmp/repro.py", line 29, in test_pass_extra_list assert resp.json() == { ^^^^^^^^^^^^^^^^ ...<2 lines>... } ^ AssertionError [exit=1] Test failed: Traceback …[+27 chars]
- **1** t+10.8 [1.735/0.6] 7722tok {undeclared-tool}
  - run_skill_script({"args": ["Query", "Header", "extra", "model_validator"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': 'find_code: 54 source files, 423 test files (paths relative to the repo root); terms: extra, header, model, model_validator, query, validator\nSource files (best first):\n1. .adk_exec_0d38e9f0.py (score 10.3 …[+2093 chars]
- **2** t+13.2 [1.321/0.0] 8716tok
  - read fastapi/dependencies/utils.py L747-
  - → ok: 150 lines TRUNCATED
- **3** t+14.5 [2.008/0.0] 10553tok
  - read fastapi/dependencies/utils.py L747-820
  - → ok: 74 lines
- **4** t+16.5 [1.599/0.0] 11564tok
  - read fastapi/dependencies/utils.py L790-810
  - → ok: 21 lines
- **5** t+18.2 [1.194/0.0] 11941tok
  - $ grep -n "def _get_multidict_value" fastapi/dependencies/utils.py
  - → exit=0: 723:def _get_multidict_value(
- **6** t+19.4 [0.968/0.0] 12033tok
  - read fastapi/dependencies/utils.py L723-735
  - → ok: 13 lines
- **7** t+20.3 [1.084/0.0] 12312tok
  - read fastapi/dependencies/utils.py L736-740
  - → ok: 5 lines
- **8** t+21.4 [1.095/0.0] 12473tok
  - read fastapi/dependencies/utils.py L740-750
  - → ok: 11 lines
- **9** t+22.5 [0.992/0.0] 12677tok
  - $ grep -n "ImmutableMultiDict" fastapi/dependencies/utils.py
  - → exit=0: 71: ImmutableMultiDict, 727: if is_sequence_field(field) and isinstance(values, (ImmutableMultiDict, Headers)):
- **10** t+23.5 [0.981/0.0] 12785tok
  - read fastapi/dependencies/utils.py L60-80
  - → ok: 21 lines
- **11** t+24.5 [1.208/0.0] 13099tok
  - read fastapi/dependencies/utils.py L795-805
  - → ok: 11 lines
- **12** t+25.8 [1.109/0.0] 13371tok
  - read fastapi/dependencies/utils.py L785-800
  - → ok: 16 lines
- **13** t+26.9 [5.862/0.1] 13686tok
  - $ cat > /tmp/debug_params.py <<'EOF' from starlette.datastructures import QueryParams, Headers, ImmutableMultiDict from typing import Any def test_multidict(): qp = QueryParams({"param": "123", "param2": ["456", "789"]}) print(f"QueryParams: {qp}") print(f"QueryParams items: {list(qp.items())}") print(f"QueryParams get('param2'): {qp.get('param2')}") # Q …[+300 chars]
  - → exit=0: QueryParams: param=123&param2=%5B%27456%27%2C+%27789%27%5D QueryParams items: [('param', '123'), ('param2', "['456', '789']")] QueryParams get('param2'): ['456', '789'] Has getlist: True
- **14** t+32.9 [5.225/0.1] 14063tok
  - $ cat > /tmp/debug_params_2.py <<'EOF' from starlette.datastructures import QueryParams # Simulating how TestClient.get(params={"param2": ["456", "789"]}) works # It usually results in multiple keys in the query string: ?param2=456&param2=789 qp = QueryParams([("param", "123"), ("param2", "456"), ("param2", "789")]) print(f"QueryParams: {qp}") print(f"QueryParams items: {list(qp …[+168 chars]
  - → exit=0: QueryParams: param=123&param2=456&param2=789 QueryParams items: [('param', '123'), ('param2', '789')] QueryParams get('param2'): 789 QueryParams getlist('param2'): ['456', '789']
- **15** t+38.2 [1.244/0.0] 14392tok {repeat#2}
  - read fastapi/dependencies/utils.py L785-800
  - → ok: 16 lines
  ── compaction-summary-request @call 16
     summary the model will continue from: The conversation consists of a problem statement and a set of instructions for an AI agent tasked with fixing a bug in the `fastapi/fastapi` repository. **Key Information:** - **Bug:** When `Query` or `Header` parameters are defined as a Pydantic model with `extra="allow"`, passing multiple values for an extra parameter results in only the last value being captured, rather than the full list. - **Expected Behavior:** All values for the extra parameter should be passed to the model validator as a list. - **Context:** The issue is noted to be similar to a previous problem with `Form` parameters (referenced as #14303). - **Constraint:** For `Cookies`, the current behavior (o …[+756 chars]
  ── context-reset (post-compaction) @call 17
- **17** t+47.3 [3.041/0.0] 5098tok
  - read fastapi/dependencies/utils.py L750-784
  - → ok: 35 lines
- **18** t+50.4 [1.086/0.0] 5615tok
  - read fastapi/dependencies/utils.py L765-784
  - → ok: 20 lines
- **19** t+51.5 [6.842/0.6] 5945tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) r …[+536 chars]
  - → exit=0: Response JSON: {'param': '123', 'param2': '789'} Test failed:
- **20** t+59.0 [1.048/0.0] 6321tok
  - read fastapi/dependencies/utils.py L780-790
  - → ok: 11 lines
- **21** t+60.0 [0.973/0.0] 6561tok
  - read fastapi/dependencies/utils.py L775-784
  - → ok: 10 lines
- **22** t+61.0 [0.963/0.0] 6791tok
  - read fastapi/dependencies/utils.py L785-795
  - → ok: 11 lines
- **23** t+62.0 [0.981/0.0] 7038tok
  - read fastapi/dependencies/utils.py L793-797
  - → ok: 5 lines
  - ⟳ identical call and result repeated 4 more time(s): calls 24–27
- **28** t+66.9 [0.953/0.0] 7818tok {malformed-args, tool-error}
  - read fastapi/dependencies/utils.py`,start_line:793 L-797
  - raw args (missing [], unexpected []): `{"end_line": 797, "filepath": "fastapi/dependencies/utils.py`,start_line:793"}`
  - → error: FileReadError: Source path /workspace/fastapi/dependencies/utils.py`,start_line:793 not found in sandbox 6951dc7f-cd4
- **29** t+67.9 [0.937/0.0] 7933tok {repeat#6}
  - read fastapi/dependencies/utils.py L793-797
  - → ok: 5 lines
- **30** t+68.8 [6.024/0.1] 8089tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' for key, value in received_params.items(): if key not in processed_keys: params_to_process[key] = value OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' for key in received_params: if key not in processed_keys: params_to_process[key] = received_params.getlist(key) if hasattr(received_params, "getlist") else re …[+351 chars]
  - → exit=0: edited
- **31** t+74.9 [0.774/0.7] 8432tok
  - $ python3 /tmp/repro.py
  - → exit=0: Response JSON: {'param': '123', 'param2': ['456', '789']} Test passed!
- **32** t+76.4 [0.75/0.1] 8564tok
  - $ python -m py_compile fastapi/dependencies/utils.py
  - → exit=0: 
- **33** t+77.2 [0.795/0.0] 8668tok
  - $ grep -rln "params_to_process" tests | head -3
  - → exit=0: 
- **34** t+78.0 [0.848/0.0] 8775tok
  - $ grep -rln "get_multidict_value" tests | head -3
  - → exit=0: 
- **35** t+78.9 [0.801/0.0] 8884tok
  - $ grep -rln "model_with_extra" tests | head -3
  - → exit=0: tests/test_response_model_as_return_annotation.py
- **36** t+79.7 [1.538/3.0] 9008tok
  - $ timeout 100 sh -c 'python /tmp/repro.py; python -m pytest tests/test_response_model_as_return_annotation.py -x -q -p no:cacheprovider'
  - → exit=0: Response JSON: {'param': '123', 'param2': ['456', '789']} Test passed! .....................................s. [100%] 38 passed, 1 skipped in 0.55s
- **37** t+84.2 [0.375/0.0] 9209tok
  - get_status()
  - → ok: {'tool_calls_used': 36, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 4, 'max_tool_calls': 40, 'time_seconds_remaining': 275.39317249800115, 'max_time_minutes': 6, 'agent_elapsed_seconds': 84.60682845899828, 'max_turns': 60, 'command_timeout_seconds': 120}
- **38** t+84.6 [0.348/0.0] 9372tok
  - submit_patch()
  - → ok: {'patch_size': 697, 'files_changed': 1}
- **39** t+85.0 [6.379/None] 9422tok fin=stop {no-tool-call}
  - thought: The issue was that when a Pydantic model with `extra="allow"` was used for `Query` or `Header` parameters, only the last value of an extra parameter was being passed to the model validator. This happened because the code was iterating over `received_params.items()`, which for `QueryParams` (a MultiDict-like object) returns only the last value for each key. I fixed this by chang …[+642 chars]
  - (no tool call)
  - → text: 
