# fastapi_14479 — FAILED · regression (only non-target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: regression (only non-target tests fail)
- budget: tool calls counted 9 / emitted 11 (malformed 0) · LLM calls 12 · wall 50.4s (LLM 34.8s, tools 4.7s)
- context: max prompt 12132 tok · max completion 397 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 2 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 1 · scratch scripts written before the first edit 1
- visible reasoning in 1/12 responses · agent tool results with env errors: 0
- command mix: search=3, write-scratch=1, read_file=1, edit=1, run-script=1, compile=1, get_status=1, test=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+1/-1) · agent ['fastapi/dependencies/utils.py'] (+1/-1)
  - `fastapi/dependencies/utils.py`: first seen call 1, read 1, edited 2, in patch True
- hidden tests: {'failed': 4} · target tests (added by test_patch): 0 · failed target 0 · failed other 4
  - FAILED `tests/test_invalid_sequence_param.py::test_invalid_dict`
  - FAILED `tests/test_invalid_sequence_param.py::test_invalid_sequence`
  - FAILED `tests/test_invalid_sequence_param.py::test_invalid_simple_dict`
  - FAILED `tests/test_invalid_sequence_param.py::test_invalid_tuple`

## Issue
```text
🚸 Improve error message for invalid query parameter type annotations

When I bumped FastAPI from 0.181.1 to 0.181.2, project started crashing on startup with AssertionError. The traceback didn’t provide any helpful context. After debugging, I found that issue was caused by incorrectly typed query parameters after the changes introduced in PR #12942 

This PR adds a clearer error message to assertion, indicating that query parameter type is incorrect, and updates tests to ensure that new message is present.

Below is an example of a wrongly typed query parameter that didn’t fail before 0.181.2, but starts failing in 0.181.2 and later:
```python
from typing import Annotated, Any
from fastapi import FastAPI, Query
from pydantic import BeforeValidator, WithJsonSchema

app = FastAPI()

FilterableStr = Annotated[
    str | dict,
    BeforeValidator(lambda x: x),
    WithJsonSchema({"type": "string"}, mode="serialization"),
]

@app.get("/hello")
async def get_hello(data: FilterableStr | None = Query(default=None)) -> Any:
    return data
```


Stacktrace before:
```python
  File "/Users/tony/Projects/fastapi_exampl/.venv/lib/python3.13/site-packages/fastapi/routing.py", line 630, in __init__
    self.dependant = get_dependant(path=self.path_format, call=self.endpoint)
                     ~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/Users/tony/Projects/fastapi_exampl/.venv/lib/python3.13/site-packages/fastapi/dependencies/utils.py", line 293, in get_dependant
    param_details = analyze_param(
        param_name=param_name,
    ...<2 lines>...
        is_path_param=is_path_param,
    )
  File "/Users/tony/Projects/fastapi_exampl/.venv/lib/python3.13/site-packages/fastapi/dependencies/utils.py", line 510, in analyze_param
    is_scalar_field(field)
    ...<5 lines>...
    )
AssertionError
```

Stacktrace after:
```python
  File "/Users/tony/Projects/fastapi_exampl/.venv/lib/python3.13/site-packages/fastapi/dependencies/utils.py", line 293, in get_dependant
    param_details = analyze_param(
        param_name=param_name,
    ...<2 lines>...
        is_path_param=is_path_param,
    )
  File "/Users/tony/Projects/fastapi_exampl/.venv/lib/python3.13/site-packages/fastapi/dependencies/utils.py", line 510, in analyze_param
    is_scalar_field(field)
    ...<5 lines>...
    )
AssertionError: Query param 'data' must be of one of the supported types
```
```
## Gold patch
```diff
--- a/fastapi/dependencies/utils.py
+++ b/fastapi/dependencies/utils.py
@@ -552,7 +552,7 @@ def analyze_param(
                     # For Pydantic v1
                     and getattr(field, "shape", 1) == 1
                 )
-            )
+            ), f"Query parameter {param_name!r} must be one of the supported types"
 
     return ParamDetails(type_annotation=type_annotation, depends=depends, field=field)
 
```
## Hidden-test expectations (added test_patch lines that pin exact behavior)
```text
with pytest.raises(
match="Query parameter 'q' must be one of the supported types",
with pytest.raises(
match="Query parameter 'q' must be one of the supported types",
with pytest.raises(
match="Query parameter 'q' must be one of the supported types",
with pytest.raises(
match="Query parameter 'q' must be one of the supported types",
```
## Agent patch
```diff
diff --git a/fastapi/dependencies/utils.py b/fastapi/dependencies/utils.py
index 39d0bd89..fec399eb 100644
--- a/fastapi/dependencies/utils.py
+++ b/fastapi/dependencies/utils.py
@@ -552,7 +552,7 @@ def analyze_param(
                     # For Pydantic v1
                     and getattr(field, "shape", 1) == 1
                 )
-            )
+            ), f"Query param '{param_name}' must be of one of the supported types"
 
     return ParamDetails(type_annotation=type_annotation, depends=depends, field=field)
 

```
## Hidden-test failure excerpt
```text
            AssertionError,
E       AssertionError: Regex pattern did not match.
tests/test_invalid_sequence_param.py:24: AssertionError
            AssertionError,
                assert field_info.default in {
                    assert not is_path_param, "Path parameters cannot have default values"
            assert depends is None, (
            assert field_info is None, (
            assert field_info is None, (
            assert depends is None, f"Cannot specify `Depends` for type {type_annotation!r}"
            assert field_info is None, (
                assert isinstance(
                assert is_scalar_field(field=field), (
                assert (
E               AssertionError: Query param 'q' must be of one of the supported types
fastapi/dependencies/utils.py:548: AssertionError
            AssertionError,
E       AssertionError: Regex pattern did not match.
tests/test_invalid_sequence_param.py:39: AssertionError
            AssertionError,
                assert field_info.default in {
                    assert not is_path_param, "Path parameters cannot have default values"
            assert depends is None, (
            assert field_info is None, (
            assert field_info is None, (
            assert depends is None, f"Cannot specify `Depends` for type {type_annotation!r}"
            assert field_info is None, (
                assert isinstance(
                assert is_scalar_field(field=field), (
                assert (
E               AssertionError: Query param 'q' must be of one of the supported types
fastapi/dependencies/utils.py:548: AssertionError
            AssertionError,
E       AssertionError: Regex pattern did not match.
tests/test_invalid_sequence_param.py:54: AssertionError
FAILED tests/test_invalid_sequence_param.py::test_invalid_sequence - Assertio...
FAILED tests/test_invalid_sequence_param.py::test_invalid_tuple - AssertionEr...
FAILED tests/test_invalid_sequence_param.py::test_invalid_dict - AssertionErr...
FAILED tests/test_invalid_sequence_param.py::test_invalid_simple_dict - Asser...
4 failed in 0.85s
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [7.732/1.0] 7025tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from typing import Annotated, Any from fastapi import FastAPI, Query from pydantic import BeforeValidator, WithJsonSchema app = FastAPI() FilterableStr = Annotated[ str | dict, BeforeValidator(lambda x: x), WithJsonSchema({"type": "string"}, mode="serialization"), ] @app.get("/hello") async def get_hello(data: FilterableStr | None = Qu …[+338 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_26069b03-e65_w5uk7i69/tmp/repro.py", line 13, in <module> @app.get("/hello") ~~~~~~~^^^^^^^^^^ File "/tmp/swegemma_sandbox_26069b03-e65_w5uk7i69/workspace/fastapi/routing.py", line 1138, in decorator self.add_api_route( ~~~~~~~~~~~~~~~~~~^ path, ^^^^^ ...<23 lines>... generate_unique_id_function=generate_unique_id_function, ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/tmp/swege …[+29 chars]
- **1** t+8.7 [1.773/0.0] 8563tok
  - read fastapi/dependencies/utils.py L530-560
  - → ok: 31 lines
- **2** t+10.5 [9.195/0.1] 9001tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' elif isinstance(field_info, (params.Query, temp_pydantic_v1_params.Query)): assert ( is_scalar_field(field) or is_scalar_sequence_field(field) or ( _is_model_class(field.type_) # For Pydantic v1 and getattr(field, "shape" …[+873 chars]
  - → exit=0: edited
- **3** t+19.8 [0.803/0.5] 9438tok {tool-error}
  - $ python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_26069b03-e65_w5uk7i69/tmp/repro.py", line 13, in <module> @app.get("/hello") ~~~~~~~^^^^^^^^^^ File "/tmp/swegemma_sandbox_26069b03-e65_w5uk7i69/workspace/fastapi/routing.py", line 1138, in decorator self.add_api_route( ~~~~~~~~~~~~~~~~~~^ path, ^^^^^ ...<23 lines>... generate_unique_id_function=generate_unique_id_function, ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/tmp/swege …[+29 chars]
- **4** t+21.1 [1.465/0.1] 10820tok
  - $ python -m py_compile fastapi/dependencies/utils.py
  - → exit=0: 
- **5** t+22.6 [0.308/0.0] 10889tok
  - get_status()
  - → ok: {'tool_calls_used': 5, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 35, 'max_tool_calls': 40, 'time_seconds_remaining': 337.04506236299994, 'max_time_minutes': 6, 'agent_elapsed_seconds': 22.954938416999994, 'max_turns': 60, 'command_timeout_seconds': 120}
- **6** t+23.0 [0.802/0.0] 11053tok
  - $ grep -rln "analyze_param" tests | head -3
  - → exit=0: 
- **7** t+23.8 [0.76/0.0] 11123tok
  - $ grep -rln "get_dependant" tests | head -3
  - → exit=0: 
- **8** t+24.6 [0.802/0.0] 11194tok
  - $ grep -rln "Query" tests | head -3
  - → exit=0: tests/test_query_cookie_header_model_extra_params.py tests/test_ambiguous_params.py tests/test_required_noneable.py
- **9** t+25.4 [1.649/3.0] 11305tok
  - $ timeout 100 sh -c 'python /tmp/repro.py; python -m pytest tests/test_query_cookie_header_model_extra_params.py -x -q -p no:cacheprovider'
  - → exit=0: ..... [100%] 5 passed in 0.43s [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_26069b03-e65_w5uk7i69/tmp/repro.py", line 13, in <module> @app.get("/hello") ~~~~~~~^^^^^^^^^^ File "/tmp/swegemma_sandbox_26069b03-e65_w5uk7i69/workspace/fastapi/routing.py", line 1138, in decorator self.add_api_route( ~~~~~~~~~~~~~~~~~~^ path, ^^^^^ ...<23 lines>... generate_unique_id_function=generate_unique_id_function, ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ …[+80 chars]
- **10** t+30.0 [0.75/0.0] 12082tok
  - submit_patch()
  - → ok: {'patch_size': 524, 'files_changed': 1}
- **11** t+30.8 [8.735/None] 12132tok fin=stop {no-tool-call}
  - thought: The issue was that an `AssertionError` was raised without a helpful message when a query parameter was incorrectly typed. I have updated `fastapi/dependencies/utils.py` to include a descriptive error message: `f"Query param '{param_name}' must be of one of the supported types"`. I verified the fix by: 1. Creating a reproduction script that triggers the `AssertionError`. 2. Conf …[+793 chars]
  - (no tool call)
  - → text: 
