# fastapi_14479 — FAILED · regression (only non-target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: regression (only non-target tests fail), malformed-calls x1
- budget: tool calls counted 11 / emitted 13 (malformed 1) · LLM calls 14 · wall 53.7s (LLM 34.7s, tools 7.7s)
- context: max prompt 12590 tok · max completion 399 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 3 · edits 1/1 ok · tests run 3 (3 after last edit) · max identical streak 1
- near-duplicate consecutive calls 3 · scratch scripts written before the first edit 1
- malformed calls: 1 from call 1 · recovered afterwards: True (edit_file: 0 malformed, valid edit landed later: None) · shapes {'next-arg-glued-into-filepath': 1}
- visible reasoning in 1/14 responses · agent tool results with env errors: 0
- command mix: search=3, test=3, read_file=2, write-scratch=1, edit=1, run-script=1, get_status=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+1/-1) · agent ['fastapi/dependencies/utils.py'] (+1/-1)
  - `fastapi/dependencies/utils.py`: first seen call 1, read 2, edited 3, in patch True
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
index 39d0bd89..5a19008c 100644
--- a/fastapi/dependencies/utils.py
+++ b/fastapi/dependencies/utils.py
@@ -552,7 +552,7 @@ def analyze_param(
                     # For Pydantic v1
                     and getattr(field, "shape", 1) == 1
                 )
-            )
+            ), f"Query param {param_name!r} must be of one of the supported types"
 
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
4 failed in 0.86s
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [7.476/1.0] 7812tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from typing import Annotated, Any from fastapi import FastAPI, Query from pydantic import BeforeValidator, WithJsonSchema app = FastAPI() FilterableStr = Annotated[ str | dict, BeforeValidator(lambda x: x), WithJsonSchema({"type": "string"}, mode="serialization"), ] @app.get("/hello") async def get_hello(data: FilterableStr | None = Qu …[+226 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_e9729260-ac6_virkw07j/tmp/repro.py", line 13, in <module> @app.get("/hello") ~~~~~~~^^^^^^^^^^ File "/tmp/swegemma_sandbox_e9729260-ac6_virkw07j/workspace/fastapi/routing.py", line 1138, in decorator self.add_api_route( ~~~~~~~~~~~~~~~~~~^ path, ^^^^^ ...<23 lines>... generate_unique_id_function=generate_unique_id_function, ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/tmp/swege …[+29 chars]
- **1** t+8.5 [1.715/0.0] 9220tok {malformed-args, tool-error}
  - read fastapi/dependencies/utils.py`,start_line:530,end_line:560
  - raw args (missing [], unexpected []): `{"filepath": "fastapi/dependencies/utils.py`,start_line:530,end_line:560"}`
  - → error: FileReadError: Source path /workspace/fastapi/dependencies/utils.py`,start_line:530,end_line:560 not found in sandbox e9729260-ac6
- **2** t+10.2 [1.07/0.0] 9337tok
  - read fastapi/dependencies/utils.py L500-560
  - → ok: 61 lines
- **3** t+11.3 [9.562/0.1] 10114tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' elif isinstance(field_info, (params.Query, temp_pydantic_v1_params.Query)): assert ( is_scalar_field(field) or is_scalar_sequence_field(field) or ( _is_model_class(field.type_) # For Pydantic v1 and getattr(field, "shape" …[+873 chars]
  - → exit=0: edited
- **4** t+20.9 [0.837/0.5] 10547tok {tool-error}
  - $ python3 /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_e9729260-ac6_virkw07j/tmp/repro.py", line 13, in <module> @app.get("/hello") ~~~~~~~^^^^^^^^^^ File "/tmp/swegemma_sandbox_e9729260-ac6_virkw07j/workspace/fastapi/routing.py", line 1138, in decorator self.add_api_route( ~~~~~~~~~~~~~~~~~~^ path, ^^^^^ ...<23 lines>... generate_unique_id_function=generate_unique_id_function, ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/tmp/swege …[+29 chars]
- **5** t+22.3 [1.549/0.0] 11831tok
  - $ grep -rln "analyze_param" tests | head -3
  - → exit=0: 
- **6** t+23.9 [0.799/0.0] 11894tok
  - $ grep -rln "get_dependant" tests | head -3
  - → exit=0: 
- **7** t+24.7 [0.698/0.0] 11958tok
  - $ grep -rln "Query" tests | head -3
  - → exit=0: tests/test_query_cookie_header_model_extra_params.py tests/test_ambiguous_params.py tests/test_required_noneable.py
- **8** t+25.4 [1.384/2.5] 12063tok
  - $ timeout 100 sh -c 'python -m pytest tests/test_query_cookie_header_model_extra_params.py -x -q -p no:cacheprovider'
  - → exit=0: ..... [100%] 5 passed in 0.43s
- **9** t+29.2 [1.274/1.8] 12176tok
  - $ timeout 100 sh -c 'python -m pytest tests/test_ambiguous_params.py -x -q -p no:cacheprovider'
  - → exit=0: .. [100%] 2 passed in 0.34s
- **10** t+32.3 [1.267/1.8] 12281tok
  - $ timeout 100 sh -c 'python -m pytest tests/test_required_noneable.py -x -q -p no:cacheprovider'
  - → exit=0: ....... [100%] 7 passed in 0.36s
- **11** t+35.3 [0.338/0.0] 12387tok
  - get_status()
  - → ok: {'tool_calls_used': 11, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 29, 'max_tool_calls': 40, 'time_seconds_remaining': 324.3040375400001, 'max_time_minutes': 6, 'agent_elapsed_seconds': 35.69596331299999, 'max_turns': 60, 'command_timeout_seconds': 120}
- **12** t+35.7 [0.452/0.0] 12545tok
  - submit_patch()
  - → ok: {'patch_size': 524, 'files_changed': 1}
- **13** t+36.2 [6.254/None] 12590tok fin=stop {no-tool-call}
  - thought: The issue was that an `AssertionError` was raised without a helpful error message when a query parameter had an invalid type annotation. I have updated the assertion in `fastapi/dependencies/utils.py` within the `analyze_param` function to include a clear error message: `f"Query param {param_name!r} must be of one of the supported types"`. I verified the fix by creating a repro …[+553 chars]
  - (no tool call)
  - → text: 
