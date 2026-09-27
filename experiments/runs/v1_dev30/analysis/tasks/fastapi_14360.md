# fastapi_14360 — FAILED · eval-env-broken (missing test dependency)

- repo `fastapi/fastapi` · end `submitted`
- labels: eval-env-broken (missing test dependency), agent-hit-env-error x3
- budget: tool calls counted 13 / emitted 15 (malformed 0) · LLM calls 16 · wall 63.3s (LLM 50.2s, tools 4.2s)
- context: max prompt 10961 tok · max completion 642 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 8 · edits 1/1 ok · tests run 2 (1 after last edit) · max identical streak 1
- visible reasoning in 1/16 responses · agent tool results with env errors: 3
- command mix: search=4, read_file=3, write-scratch=2, test=2, edit_file=1, compile=1, get_status=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+1/-2) · agent ['fastapi/dependencies/utils.py'] (+1/-2)
  - `fastapi/dependencies/utils.py`: first seen call 0, read 1, edited 8, in patch True
- hidden tests: {'error': 1} · target tests (added by test_patch): 6 · failed target 1 · failed other 0 · signals ['import-error', 'collection-error']
- ⚠ eval-environment errors in hidden tests: ['missing test dependency'] missing modules ['dirty_equals'] — the verdict may not reflect the patch
  - FAILED `tests/test_request_param_model_by_alias.py` (target)

## Issue
```text
🐛 Fix Query\Header\Cookie parameter model alias

When we declare Query\Header\Cookie parameter as model and specify `alias` for the field, there are currently 2 issues:
1. Value is extracted by alias, but it's put into `values` with the key `field.name` instead of `key.alias`. Then, when we attempt to validate the model passing `values`, it fails to find the value for that field (because it searches by alias) and we have validation error.
2. If we pass the value by name, we will correctly get validation error, but the `input` field will not contain the extra parameter (passed by name). That's because the `field.name` were mistakenly added to `processed_keys`. We should only add the parameter alias, not both.

This PR fixes these two issues
```
## Gold patch
```diff
--- a/fastapi/dependencies/utils.py
+++ b/fastapi/dependencies/utils.py
@@ -787,9 +787,8 @@ def request_params_to_args(
                 )
         value = _get_multidict_value(field, received_params, alias=alias)
         if value is not None:
-            params_to_process[field.name] = value
+            params_to_process[field.alias] = value
         processed_keys.add(alias or field.alias)
-        processed_keys.add(field.name)
 
     for key in received_params.keys():
         if key not in processed_keys:
```
## Hidden-test expectations (added test_patch lines that pin exact behavior)
```text
assert response.status_code == 200, response.text
assert response.json() == {"param": "value"}
assert response.status_code == 200, response.text
assert response.json() == {"param": "value"}
assert response.status_code == 200, response.text
assert response.json() == {"param": "value"}
assert response.status_code == 422, response.text
assert details["detail"][0]["input"] == {"param": "value"}
assert response.status_code == 422, response.text
assert details["detail"][0]["input"] == IsPartialDict({"param": "value"})
assert response.status_code == 422, response.text
assert details["detail"][0]["input"] == {"param": "value"}
```
## Agent patch
```diff
diff --git a/fastapi/dependencies/utils.py b/fastapi/dependencies/utils.py
index 20cb2c88..ee53e3e3 100644
--- a/fastapi/dependencies/utils.py
+++ b/fastapi/dependencies/utils.py
@@ -787,9 +787,8 @@ def request_params_to_args(
                 )
         value = _get_multidict_value(field, received_params, alias=alias)
         if value is not None:
-            params_to_process[field.name] = value
+            params_to_process[alias or field.alias or field.name] = value
         processed_keys.add(alias or field.alias)
-        processed_keys.add(field.name)
 
     for key in received_params.keys():
         if key not in processed_keys:

```
## Hidden-test failure excerpt
```text
ImportError while importing test module '/tmp/swegemma_sandbox_86dff32a-cd4_rwu6k69s/workspace/tests/test_request_param_model_by_alias.py'.
E   ModuleNotFoundError: No module named 'dirty_equals'
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [2.828/0.0] 5073tok
  - $ grep -rn "processed_keys" --include=*.py . | head -20
  - → exit=0: ./fastapi/dependencies/utils.py:772: processed_keys = set() ./fastapi/dependencies/utils.py:791: processed_keys.add(alias or field.alias) ./fastapi/dependencies/utils.py:792: processed_keys.add(field.name) ./fastapi/dependencies/utils.py:795: if key not in processed_keys:
- **1** t+2.9 [1.002/0.0] 5244tok
  - read fastapi/dependencies/utils.py L750-820
  - → ok: 71 lines
- **2** t+3.9 [14.325/0.6] 6229tok {env-error, tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query, Header, Cookie from fastapi.testclient import TestClient from pydantic import BaseModel, Field app = FastAPI() class QueryModel(BaseModel): q_alias: str = Field(..., alias="q-alias") @app.get("/query") async def read_query(query: QueryModel = Query()): return {"query": query} class HeaderModel(BaseModel …[+1758 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_c4255350-477_nitjfluu/tmp/repro.py", line 5, in <module> app = FastAPI() File "/tmp/swegemma_sandbox_c4255350-477_nitjfluu/workspace/fastapi/applications.py", line 927, in __init__ ] = webhooks or routing.APIRouter() ~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_c4255350-477_nitjfluu/workspace/fastapi/routing.py", line 921, in __init__ super().__init__( ~~~~~~~~~~~~~~~~^ routes=routes, ^^^^^^^^^^^^ …[+28 chars]
- **3** t+18.8 [10.46/0.5] 7466tok {env-error, tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query, Header, Cookie from fastapi.testclient import TestClient from pydantic import BaseModel, Field app = FastAPI() class QueryModel(BaseModel): q_alias: str = Field(..., alias="q-alias") @app.get("/query") async def read_query(query: QueryModel = Query()): return {"query": query} client = TestClient(app) d …[+1038 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_c4255350-477_nitjfluu/tmp/repro.py", line 5, in <module> app = FastAPI() File "/tmp/swegemma_sandbox_c4255350-477_nitjfluu/workspace/fastapi/applications.py", line 927, in __init__ ] = webhooks or routing.APIRouter() ~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_c4255350-477_nitjfluu/workspace/fastapi/routing.py", line 921, in __init__ super().__init__( ~~~~~~~~~~~~~~~~^ routes=routes, ^^^^^^^^^^^^ …[+28 chars]
- **4** t+29.8 [1.113/1.2] 8508tok
  - $ python -m pytest --version
  - → exit=0: pytest 8.4.2 [stderr] [2026-09-27 11:21:53,479] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json.
- **5** t+32.1 [0.857/0.0] 8633tok
  - $ grep -rn "processed_keys" fastapi/dependencies/utils.py
  - → exit=0: 772: processed_keys = set() 791: processed_keys.add(alias or field.alias) 792: processed_keys.add(field.name) 795: if key not in processed_keys:
- **6** t+32.9 [0.978/0.0] 8764tok
  - read fastapi/dependencies/utils.py L770-800
  - → ok: 31 lines
- **7** t+33.9 [1.142/0.0] 9233tok
  - read fastapi/dependencies/utils.py L750-770
  - → ok: 21 lines
- **8** t+35.1 [4.156/0.0] 9611tok
  - edit fastapi/dependencies/utils.py old=5L/241c new=4L/226c
  - → ok: occurrences=1 strategy=exact
- **9** t+39.3 [0.883/0.1] 10007tok
  - $ python -m py_compile fastapi/dependencies/utils.py
  - → exit=0: 
- **10** t+40.2 [0.712/0.0] 10075tok
  - $ grep -rln "test_dependencies" tests | head -5
  - → exit=0: 
- **11** t+41.0 [0.672/0.0] 10144tok
  - $ grep -rln "Query" tests | head -5
  - → exit=0: tests/test_query_cookie_header_model_extra_params.py tests/test_ambiguous_params.py tests/test_required_noneable.py tests/test_allow_inf_nan_in_enforcing.py tests/test_security_api_key_query_optional.py
- **12** t+41.7 [1.282/1.8] 10289tok {env-error, tool-error}
  - $ timeout 100 python -m pytest tests/test_query_cookie_header_model_extra_params.py -x -q -p no:cacheprovider
  - → error: CommandError: [2026-09-27 11:22:05,498] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json. [exit=2] ==================================== ERRORS ==================================== ____ ERROR collecting tests/test_query_cookie_header_model_extra_params.py _____ tests/test_query_cookie_header_model_extra_params.py:6: in <module> app = FastAPI() ^^^^^^^^^ fastapi/applications.py:927: in __init__ ] = webho …[+28 chars]
- **13** t+44.7 [0.533/0.0] 10747tok
  - get_status()
  - → ok: {'tool_calls_used': 13, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 27, 'max_tool_calls': 40, 'time_seconds_remaining': 314.73756436199983, 'max_time_minutes': 6, 'agent_elapsed_seconds': 45.26243668999996, 'max_turns': 60, 'command_timeout_seconds': 120}
- **14** t+45.3 [0.35/0.0] 10911tok
  - submit_patch()
  - → ok: {'patch_size': 649, 'files_changed': 1}
- **15** t+45.7 [8.872/None] 10961tok fin=stop {no-tool-call}
  - thought: The issue was that when a `Query`, `Header`, or `Cookie` parameter was declared as a Pydantic model with field aliases, the values were being extracted using the alias but stored in the `params_to_process` dictionary using the field's internal name. This caused validation to fail because Pydantic expects the alias when one is defined. Additionally, both the alias and the field  …[+1010 chars]
  - (no tool call)
  - → text: 
