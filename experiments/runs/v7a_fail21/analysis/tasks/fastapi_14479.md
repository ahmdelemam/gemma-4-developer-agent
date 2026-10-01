# fastapi_14479 — FAILED · regression (only non-target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: regression (only non-target tests fail)
- budget: tool calls counted 7 / emitted 9 (malformed 0) · LLM calls 10 · wall 47.8s (LLM 33.2s, tools 3.8s)
- context: max prompt 12589 tok · max completion 397 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 2 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 1 · scratch scripts written before the first edit 1
- visible reasoning in 1/10 responses · agent tool results with env errors: 0
- command mix: search=2, write-scratch=1, read_file=1, edit=1, run-script=1, test=1, get_status=1, submit_patch=1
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
- **0** t+0.0 [7.771/0.9] 6978tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from typing import Annotated, Any from fastapi import FastAPI, Query from pydantic import BeforeValidator, WithJsonSchema app = FastAPI() FilterableStr = Annotated[ str | dict, BeforeValidator(lambda x: x), WithJsonSchema({"type": "string"}, mode="serialization"), ] @app.get("/hello") async def get_hello(data: FilterableStr | None = Qu …[+374 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_5033717c-c42_hkttl0ct/tmp/repro.py", line 13, in <module> @app.get("/hello") ~~~~~~~^^^^^^^^^^ File "/tmp/swegemma_sandbox_5033717c-c42_hkttl0ct/workspace/fastapi/routing.py", line 1138, in decorator self.add_api_route( ~~~~~~~~~~~~~~~~~~^ path, ^^^^^ ...<23 lines>... generate_unique_id_function=generate_unique_id_function, ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/tmp/swege …[+29 chars]
- **1** t+8.7 [1.59/0.0] 8485tok
  - read fastapi/dependencies/utils.py L530-
  - → ok: 150 lines TRUNCATED
- **2** t+10.3 [10.046/0.1] 10307tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' elif isinstance(field_info, (params.Query, temp_pydantic_v1_params.Query)): assert ( is_scalar_field(field) or is_scalar_sequence_field(field) or ( _is_model_class(field.type_) # For Pydantic v1 and getattr(field, "shape" …[+873 chars]
  - → exit=0: edited
- **3** t+20.4 [0.942/0.5] 10744tok {tool-error}
  - $ python3 /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_5033717c-c42_hkttl0ct/tmp/repro.py", line 13, in <module> @app.get("/hello") ~~~~~~~^^^^^^^^^^ File "/tmp/swegemma_sandbox_5033717c-c42_hkttl0ct/workspace/fastapi/routing.py", line 1138, in decorator self.add_api_route( ~~~~~~~~~~~~~~~~~~^ path, ^^^^^ ...<23 lines>... generate_unique_id_function=generate_unique_id_function, ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/tmp/swege …[+29 chars]
- **4** t+21.9 [1.605/0.0] 12091tok
  - $ grep -rln "analyze_param" tests | head -3
  - → exit=0: 
- **5** t+23.5 [0.822/0.0] 12161tok
  - $ grep -rln "Query" tests | head -3
  - → exit=0: tests/test_query_cookie_header_model_extra_params.py tests/test_ambiguous_params.py tests/test_required_noneable.py
- **6** t+24.4 [1.202/2.3] 12272tok
  - $ python -m pytest tests/test_query_cookie_header_model_extra_params.py -x -q -p no:cacheprovider
  - → exit=0: ..... [100%] 5 passed in 0.42s
- **7** t+27.9 [0.349/0.0] 12381tok
  - get_status()
  - → ok: {'tool_calls_used': 7, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 33, 'max_tool_calls': 40, 'time_seconds_remaining': 331.732499705, 'max_time_minutes': 6, 'agent_elapsed_seconds': 28.26750113800017, 'max_turns': 60, 'command_timeout_seconds': 120}
- **8** t+28.3 [0.35/0.0] 12539tok
  - submit_patch()
  - → ok: {'patch_size': 524, 'files_changed': 1}
- **9** t+28.7 [8.532/None] 12589tok fin=stop {no-tool-call}
  - thought: The issue was that an `AssertionError` occurred when an invalid type was used for a query parameter, but the error message was empty, making it difficult to debug. I have updated `fastapi/dependencies/utils.py` to include a descriptive error message: `f"Query param '{param_name}' must be of one of the supported types"`. I verified the fix using the provided reproduction case, w …[+778 chars]
  - (no tool call)
  - → text: 
