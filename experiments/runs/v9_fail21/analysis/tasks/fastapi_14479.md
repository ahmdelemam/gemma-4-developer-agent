# fastapi_14479 — FAILED · regression (only non-target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: regression (only non-target tests fail), malformed-calls x3, compacted x1, undeclared-tool-call
- budget: tool calls counted 16 / emitted 17 (malformed 3) · LLM calls 19 · wall 76.5s (LLM 53.0s, tools 5.6s)
- context: max prompt 14711 tok · max completion 424 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 10 · edits 1/2 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 2 · scratch scripts written before the first edit 1
- compaction summaries built from agent history: 0/1
- malformed calls: 3 from call 1 · recovered afterwards: True (edit_file: 0 malformed, valid edit landed later: None) · shapes {'next-arg-glued-into-filepath': 3}
- visible reasoning in 1/18 responses · agent tool results with env errors: 0
- command mix: read_file=4, view=4, edit=2, run-script=2, write-scratch=1, search=1, other=1, test=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+1/-1) · agent ['fastapi/dependencies/utils.py'] (+1/-1)
  - `fastapi/dependencies/utils.py`: first seen call 1, read 5, edited 14, in patch True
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
- **0** t+0.0 [8.258/1.0] 7824tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from typing import Annotated, Any from fastapi import FastAPI, Query from pydantic import BeforeValidator, WithJsonSchema app = FastAPI() FilterableStr = Annotated[ str | dict, BeforeValidator(lambda x: x), WithJsonSchema({"type": "string"}, mode="serialization"), ] @app.get("/hello") async def get_hello(data: FilterableStr | None = Qu …[+322 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_226381fe-6a6_9eiwdq7e/tmp/repro.py", line 13, in <module> @app.get("/hello") ~~~~~~~^^^^^^^^^^ File "/tmp/swegemma_sandbox_226381fe-6a6_9eiwdq7e/workspace/fastapi/routing.py", line 1138, in decorator self.add_api_route( ~~~~~~~~~~~~~~~~~~^ path, ^^^^^ ...<23 lines>... generate_unique_id_function=generate_unique_id_function, ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/tmp/swege …[+29 chars]
- **1** t+9.2 [1.756/0.0] 9274tok {malformed-args, tool-error}
  - read fastapi/dependencies/utils.py`,start_line:530,end_line:560
  - raw args (missing [], unexpected []): `{"filepath": "fastapi/dependencies/utils.py`,start_line:530,end_line:560"}`
  - → error: FileReadError: Source path /workspace/fastapi/dependencies/utils.py`,start_line:530,end_line:560 not found in sandbox 226381fe-6a6
- **2** t+11.0 [0.69/0.0] 9392tok
  - $ ls -R fastapi/dependencies/
  - → exit=0: fastapi/dependencies/: __init__.py models.py __pycache__ utils.py fastapi/dependencies/__pycache__: __init__.cpython-313.pyc models.cpython-313.pyc utils.cpython-313.pyc
- **3** t+11.7 [1.053/0.0] 9529tok {malformed-args, tool-error}
  - read fastapi/dependencies/utils.py`,start_line:500,end_line:600
  - raw args (missing [], unexpected []): `{"filepath": "fastapi/dependencies/utils.py`,start_line:500,end_line:600"}`
  - → error: FileReadError: Source path /workspace/fastapi/dependencies/utils.py`,start_line:500,end_line:600 not found in sandbox 226381fe-6a6
- **4** t+12.8 [0.754/0.0] 9647tok {tool-error}
  - $ read_file fastapi/dependencies/utils.py
  - → error: CommandError: /bin/bash: line 1: read_file: command not found [exit=127] /bin/bash: line 1: read_file: command not found
- **5** t+13.5 [0.722/0.0] 9761tok
  - read fastapi/dependencies/utils.py
  - → ok: 150 lines TRUNCATED
- **6** t+14.3 [1.733/0.0] 11194tok {malformed-args, tool-error, repeat#2}
  - read fastapi/dependencies/utils.py`,start_line:500,end_line:600
  - raw args (missing [], unexpected []): `{"filepath": "fastapi/dependencies/utils.py`,start_line:500,end_line:600"}`
  - → error: FileReadError: Source path /workspace/fastapi/dependencies/utils.py`,start_line:500,end_line:600 not found in sandbox 226381fe-6a6
- **7** t+16.0 [1.008/0.0] 11312tok
  - $ sed -n '500,600p' fastapi/dependencies/utils.py
  - → exit=0: annotation=use_annotation, default=default_value ) else: field_info = params.Query(annotation=use_annotation, default=default_value) field = None # It's a field_info, not a dependency if field_info is not None: # Handle field_info.in_ if is_path_param: assert isinstance( field_info, (params.Path, temp_pydantic_v1_params.Path) ), ( f"Cannot use `{field_info.__class__.__name__}` for path param" f" {param_name!r}" ) elif ( isinstance(field_info, (params.Param, temp_pydantic_v1_p …[+34 chars]
- **8** t+17.0 [1.625/0.0] 12476tok
  - $ sed -n '550,565p' fastapi/dependencies/utils.py
  - → exit=0: or ( _is_model_class(field.type_) # For Pydantic v1 and getattr(field, "shape", 1) == 1 ) ) return ParamDetails(type_annotation=type_annotation, depends=depends, field=field) def add_param_to_fields(*, field: ModelField, dependant: Dependant) -> None: field_info = field.field_info field_info_in = getattr(field_info, "in_", None) if field_info_in == params.ParamTypes.path: dependant.path_params.append(field) elif field_info_in == params.ParamTypes.query:
- **9** t+18.7 [1.03/0.0] 12724tok
  - $ sed -n '540,555p' fastapi/dependencies/utils.py
  - → exit=0: field_info=field_info, ) if is_path_param: assert is_scalar_field(field=field), ( "Path params must be of one of the supported types" ) elif isinstance(field_info, (params.Query, temp_pydantic_v1_params.Query)): assert ( is_scalar_field(field) or is_scalar_sequence_field(field) or ( _is_model_class(field.type_) # For Pydantic v1 and getattr(field, "shape", 1) == 1 ) )
- **10** t+19.7 [9.999/0.0] 12952tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' elif isinstance(field_info, (params.Query, temp_pydantic_v1_params.Query)):\n assert (\n is_scalar_field(field)\n or is_scalar_sequence_field(field)\n or (\n _is_model_class(field.type_)\n # For Pydantic v1\n and getattr(field, …[+949 chars]
  - → exit=0: [stderr] /bin/bash: line 20: warning: here-document at line 1 delimited by end-of-file (wanted `OLD_EOF')
- **11** t+29.7 [0.972/0.5] 13441tok {tool-error}
  - $ timeout 20 python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_226381fe-6a6_9eiwdq7e/tmp/repro.py", line 13, in <module> @app.get("/hello") ~~~~~~~^^^^^^^^^^ File "/tmp/swegemma_sandbox_226381fe-6a6_9eiwdq7e/workspace/fastapi/routing.py", line 1138, in decorator self.add_api_route( ~~~~~~~~~~~~~~~~~~^ path, ^^^^^ ...<23 lines>... generate_unique_id_function=generate_unique_id_function, ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/tmp/swege …[+29 chars]
- **12** t+31.2 [1.795/0.0] 14711tok {repeat#2}
  - $ sed -n '540,555p' fastapi/dependencies/utils.py
  - → exit=0: field_info=field_info, ) if is_path_param: assert is_scalar_field(field=field), ( "Path params must be of one of the supported types" ) elif isinstance(field_info, (params.Query, temp_pydantic_v1_params.Query)): assert ( is_scalar_field(field) or is_scalar_sequence_field(field) or ( _is_model_class(field.type_) # For Pydantic v1 and getattr(field, "shape", 1) == 1 ) )
  ── compaction-summary-request @call 13
     summary the model will continue from: The user wants me to summarize a conversation history. However, the provided text is not a conversation history, but rather a **problem statement and set of instructions** for a software engineering task. **Summary of the provided text:** * **Issue:** A regression was introduced in `fastapi` version 0.181.2 where incorrectly typed query parameters cause the application to crash on startup with a generic `AssertionError`, providing no helpful context for debugging. * **Goal:** Improve the error message of this assertion to clearly indicate that the query parameter type is incorrect (e.g., `"AssertionError: Query param 'data' must be of one of the supported types"`) and add …[+544 chars]
  ── context-reset (post-compaction) @call 14
- **14** t+40.0 [11.935/0.1] 6403tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' elif isinstance(field_info, (params.Query, temp_pydantic_v1_params.Query)): assert ( is_scalar_field(field) or is_scalar_sequence_field(field) or ( _is_model_class(field.type_) # For Pydantic v1 and getattr(field, "shape" …[+937 chars]
  - → exit=0: edited, compiles
- **15** t+52.0 [0.923/0.5] 6859tok {tool-error, repeat#2}
  - $ timeout 20 python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_226381fe-6a6_9eiwdq7e/tmp/repro.py", line 13, in <module> @app.get("/hello") ~~~~~~~^^^^^^^^^^ File "/tmp/swegemma_sandbox_226381fe-6a6_9eiwdq7e/workspace/fastapi/routing.py", line 1138, in decorator self.add_api_route( ~~~~~~~~~~~~~~~~~~^ path, ^^^^^ ...<23 lines>... generate_unique_id_function=generate_unique_id_function, ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/tmp/swege …[+29 chars]
- **16** t+53.5 [1.613/3.5] 8157tok {undeclared-tool}
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: fastapi/dependencies/utils.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 1\n ...<2 lines>...\n is_path_param=is_path_param,\n )\n File "/tmp/swegemma_sandbox_226381fe-6a6_9e …[+388 chars]
- **17** t+58.6 [0.551/0.0] 8450tok
  - submit_patch()
  - → ok: {'patch_size': 524, 'files_changed': 1}
- **18** t+59.2 [6.59/None] 8495tok fin=stop {no-tool-call}
  - thought: The issue was that an `AssertionError` was raised without a descriptive message when a query parameter had an unsupported type. This made debugging difficult for users. I have updated `fastapi/dependencies/utils.py` to include a clear error message in the assertion: `f"Query param {param_name!r} must be of one of the supported types"`. The fix was verified by running the provid …[+530 chars]
  - (no tool call)
  - → text: 
