# fastapi_14479 — FAILED · regression (only non-target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: regression (only non-target tests fail), no-tests-after-last-edit
- budget: tool calls counted 8 / emitted 10 (malformed 0) · LLM calls 11 · wall 39.7s (LLM 27.2s, tools 1.7s)
- context: max prompt 11154 tok · max completion 397 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 5 · edits 1/1 ok · tests run 0 (0 after last edit) · max identical streak 1
- near-duplicate consecutive calls 0 · scratch scripts written before the first edit 1
- visible reasoning in 1/11 responses · agent tool results with env errors: 0
- command mix: search=3, write-scratch=1, read_file=1, edit=1, compile=1, run-script=1, get_status=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+1/-1) · agent ['fastapi/dependencies/utils.py'] (+1/-1)
  - `fastapi/dependencies/utils.py`: first seen call 1, read 1, edited 5, in patch True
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
4 failed in 0.86s
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [7.806/1.0] 6814tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from typing import Annotated, Any from fastapi import FastAPI, Query from pydantic import BeforeValidator, WithJsonSchema app = FastAPI() FilterableStr = Annotated[ str | dict, BeforeValidator(lambda x: x), WithJsonSchema({"type": "string"}, mode="serialization"), ] @app.get("/hello") async def get_hello(data: FilterableStr | None = Qu …[+419 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_46d326cc-ae7_76yiudz4/tmp/repro.py", line 13, in <module> @app.get("/hello") ~~~~~~~^^^^^^^^^^ File "/tmp/swegemma_sandbox_46d326cc-ae7_76yiudz4/workspace/fastapi/routing.py", line 1138, in decorator self.add_api_route( ~~~~~~~~~~~~~~~~~~^ path, ^^^^^ ...<23 lines>... generate_unique_id_function=generate_unique_id_function, ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/tmp/swege …[+29 chars]
- **1** t+8.8 [1.747/0.0] 8316tok
  - read fastapi/dependencies/utils.py L530-560
  - → ok: 31 lines
- **2** t+10.5 [1.025/0.0] 8754tok
  - $ grep -rln "analyze_param" tests | head -3
  - → exit=0: 
- **3** t+11.6 [0.874/0.0] 8824tok
  - $ grep -r "is_scalar_field" tests | head -10
  - → exit=0: tests/test_compat.py: is_scalar_field, tests/test_compat.py: assert not is_scalar_field(fields[0])
- **4** t+12.5 [0.837/0.0] 8935tok
  - $ grep -r "Query param" tests | head -10
  - → exit=0: tests/test_compat_params_v1.py:# Query parameter tests tests/test_tutorial/test_websockets/test_tutorial002.py: assert data == "Query parameter q is: 3" tests/test_tutorial/test_websockets/test_tutorial002.py: assert data == "Query parameter q is: 3"
- **5** t+13.3 [9.05/0.1] 9096tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' elif isinstance(field_info, (params.Query, temp_pydantic_v1_params.Query)): assert ( is_scalar_field(field) or is_scalar_sequence_field(field) or ( _is_model_class(field.type_) # For Pydantic v1 and getattr(field, "shape" …[+873 chars]
  - → exit=0: edited
- **6** t+22.5 [0.917/0.1] 9533tok
  - $ python -m py_compile fastapi/dependencies/utils.py
  - → exit=0: 
- **7** t+23.5 [0.719/0.5] 9602tok {tool-error}
  - $ timeout 100 python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_46d326cc-ae7_76yiudz4/tmp/repro.py", line 13, in <module> @app.get("/hello") ~~~~~~~^^^^^^^^^^ File "/tmp/swegemma_sandbox_46d326cc-ae7_76yiudz4/workspace/fastapi/routing.py", line 1138, in decorator self.add_api_route( ~~~~~~~~~~~~~~~~~~^ path, ^^^^^ ...<23 lines>... generate_unique_id_function=generate_unique_id_function, ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/tmp/swege …[+29 chars]
- **8** t+24.7 [1.003/0.0] 10941tok
  - get_status()
  - → ok: {'tool_calls_used': 8, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 32, 'max_tool_calls': 40, 'time_seconds_remaining': 334.2864018380001, 'max_time_minutes': 6, 'agent_elapsed_seconds': 25.713599612000053, 'max_turns': 60, 'command_timeout_seconds': 120}
- **9** t+25.7 [0.342/0.0] 11104tok
  - submit_patch()
  - → ok: {'patch_size': 524, 'files_changed': 1}
- **10** t+26.1 [2.833/None] 11154tok fin=stop {no-tool-call}
  - thought: The issue was that an `AssertionError` was raised without a helpful error message when a query parameter had an invalid type annotation. I have updated `fastapi/dependencies/utils.py` to include a descriptive error message: `f"Query param '{param_name}' must be of one of the supported types"`. I verified the fix using the provided reproduction script, which now correctly output …[+151 chars]
  - (no tool call)
  - → text: 
