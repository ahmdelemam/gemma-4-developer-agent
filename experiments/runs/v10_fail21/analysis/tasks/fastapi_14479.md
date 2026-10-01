# fastapi_14479 — FAILED · regression (only non-target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: regression (only non-target tests fail), compacted x1, undeclared-tool-call
- budget: tool calls counted 13 / emitted 14 (malformed 0) · LLM calls 16 · wall 120.2s (LLM 84.9s, tools 10.8s)
- context: max prompt 14613 tok · max completion 481 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 3 · edits 1/1 ok · tests run 4 (4 after last edit) · max identical streak 1
- near-duplicate consecutive calls 2 · scratch scripts written before the first edit 1
- compaction summaries built from agent history: 1/1
- thinking: 15/16 model calls carried thoughts · 3310 completion tokens on those calls
- visible reasoning in 15/15 responses · agent tool results with env errors: 0
- command mix: test=4, search=3, read_file=2, run-script=2, write-scratch=1, edit=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+1/-1) · agent ['fastapi/dependencies/utils.py'] (+1/-1)
  - `fastapi/dependencies/utils.py`: first seen call 1, read 1, edited 3, in patch True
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
- **0** t+0.0 [14.101/1.0] 7801tok {tool-error}
  - thought: The user wants to improve an error message for invalid query parameter type annotations in FastAPI. The issue is that an `AssertionError` is raised without a helpful message when a query parameter has an unsupported type. The provided example shows that `FilterableStr` (which is `Annotated[str | dict, ...]` ) causes this when used as a query parameter. The stacktrace points to  …[+461 chars]
  - $ cat > /tmp/repro.py <<'EOF' from typing import Annotated, Any from fastapi import FastAPI, Query from pydantic import BeforeValidator, WithJsonSchema app = FastAPI() FilterableStr = Annotated[ str | dict, BeforeValidator(lambda x: x), WithJsonSchema({"type": "string"}, mode="serialization"), ] @app.get("/hello") async def get_hello(data: FilterableStr | None = Qu …[+565 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_fd5937a2-585_bmbc3w5h/tmp/repro.py", line 13, in <module> @app.get("/hello") ~~~~~~~^^^^^^^^^^ File "/tmp/swegemma_sandbox_fd5937a2-585_bmbc3w5h/workspace/fastapi/routing.py", line 1138, in decorator self.add_api_route( ~~~~~~~~~~~~~~~~~~^ path, ^^^^^ ...<23 lines>... generate_unique_id_function=generate_unique_id_function, ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/tmp/swege …[+29 chars]
- **1** t+15.1 [5.941/0.0] 9539tok
  - thought: The reproduction script failed with `AssertionError` as expected. Now I need to find where this `AssertionError` is raised in `fastapi/dependencies/utils.py`. The traceback says: ```python File "/tmp/swegemma_sandbox_fd5937a2-585_bmbc3w5h/workspace/fastapi/dependencies/utils.py", line 548, in analyze_param is_scalar_field(field) ...<5 lines>... ) AssertionError ``` Wait, the tr …[+197 chars]
  - read fastapi/dependencies/utils.py L530-560
  - → ok: 31 lines
- **2** t+21.0 [10.015/0.0] 10151tok
  - thought: I found the `AssertionError` for query parameters: ```python elif isinstance(field_info, (params.Query, temp_pydantic_v1_params.Query)): assert ( is_scalar_field(field) or is_scalar_sequence_field(field) or ( _is_model_class(field.type_) # For Pydantic v1 and getattr(field, "shape", 1) == 1 ) ) ``` I need to change this to: ```python elif isinstance(field_info, (params.Query, t …[+759 chars]
  - read fastapi/dependencies/utils.py L450-530
  - → ok: 81 lines
- **3** t+31.1 [10.823/0.1] 11591tok
  - thought: Yes, `param_name` is an argument to `analyze_param`. Now I will apply the fix.
  - $ cat > /tmp/old.txt <<'OLD_EOF' elif isinstance(field_info, (params.Query, temp_pydantic_v1_params.Query)): assert ( is_scalar_field(field) or is_scalar_sequence_field(field) or ( _is_model_class(field.type_) # For Pydantic v1 and getattr(field, "shape" …[+937 chars]
  - → exit=0: edited, compiles
- **4** t+42.0 [1.235/0.5] 12074tok {tool-error}
  - thought: Now let's verify the fix with the reproduction script.
  - $ python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_fd5937a2-585_bmbc3w5h/tmp/repro.py", line 13, in <module> @app.get("/hello") ~~~~~~~^^^^^^^^^^ File "/tmp/swegemma_sandbox_fd5937a2-585_bmbc3w5h/workspace/fastapi/routing.py", line 1138, in decorator self.add_api_route( ~~~~~~~~~~~~~~~~~~^ path, ^^^^^ ...<23 lines>... generate_unique_id_function=generate_unique_id_function, ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/tmp/swege …[+29 chars]
- **5** t+43.7 [8.046/0.0] 13398tok
  - thought: The error message is now `AssertionError: Query param 'data' must be of one of the supported types`, which matches the requirement. The issue description also mentions "updates tests to ensure that new message is present". I should check if there are existing tests for this or if I should add new ones. Since I'm not supposed to edit tests unless I'm adding new ones to verify my …[+794 chars]
  - $ grep -rn "is_scalar_field" tests/
  - → exit=0: tests/test_compat.py:8: is_scalar_field, tests/test_compat.py:179: assert not is_scalar_field(fields[0])
- **6** t+51.8 [1.839/0.0] 13790tok {tool-error}
  - thought: The tests don't seem to cover the `AssertionError` in `analyze_param`. Let's check if there are any tests for `analyze_param` or `get_dependant`.
  - $ grep -rn "analyze_param" tests/
  - → error: CommandError: [exit=1]
- **7** t+53.7 [1.324/0.0] 13914tok {tool-error}
  - thought: No tests for `analyze_param` specifically. Let's check for `get_dependant`.
  - $ grep -rn "get_dependant" tests/
  - → error: CommandError: [exit=1]
- **8** t+55.0 [6.224/4.8] 14019tok {undeclared-tool}
  - thought: It seems `get_dependant` and `analyze_param` are internal utilities used by other parts of the system. The issue says "updates tests to ensure that new message is present". If I cannot edit tests, I cannot fulfill this part of the request. But maybe I can add a new test file in `/tmp` or just rely on the repro script. Wait, the rules say "Never edit tests...". This is a strict  …[+451 chars]
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: fastapi/dependencies/utils.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 1\n ...<2 lines>...\n is_path_param=is_path_param,\n )\n File "/tmp/swegemma_sandbox_fd5937a2-585_bm …[+543 chars]
- **9** t+66.0 [10.209/0.0] 14613tok
  - thought: The `verify.py` script says "PROBLEMS: the repro still fails (exit 1)". This is because the repro script is *designed* to fail with the `AssertionError`. The goal of the repro script is to show that the `AssertionError` is raised, and now it's raised with the correct message. To make `verify.py` happy, I should probably make the repro script catch the `AssertionError` and check …[+57 chars]
  - $ cat > /tmp/repro.py <<'EOF' from typing import Annotated, Any from fastapi import FastAPI, Query from pydantic import BeforeValidator, WithJsonSchema import pytest app = FastAPI() FilterableStr = Annotated[ str | dict, BeforeValidator(lambda x: x), WithJsonSchema({"type": "string"}, mode="serialization"), ] @app.get("/hello") async def get_hello(data: FilterableS …[+729 chars]
  - → exit=0: 
  ── compaction-summary-request @call 10
     summary the model will continue from: The conversation focuses on improving an error message in the `fastapi` repository when a query parameter has an invalid type annotation. **Key Information & Actions:** * **Issue:** An `AssertionError` without a descriptive message was triggered when using unsupported types for query parameters (e.g., `Annotated[str | dict, ...]`), making debugging difficult for users. * **Root Cause:** The error was located in `fastapi/dependencies/utils.py` within the `analyze_param` function, where an `assert` statement checked for scalar fields or specific model classes but lacked an error message. * **Solution:** The agent modified the `assert` statement in `fastapi/dependencies/util …[+550 chars]
  ── context-reset (post-compaction) @call 11
- **11** t+89.6 [11.311/0.0] 5551tok
  - thought: Wait, the previous repro script was: ```python from typing import Annotated, Any from fastapi import FastAPI, Query from pydantic import BeforeValidator, WithJsonSchema app = FastAPI() FilterableStr = Annotated[ str | dict, BeforeValidator(lambda x: x), WithJsonSchema({"type": "string"}, mode="serialization"), ] @app.get("/hello") async def get_hello(data: FilterableStr | None  …[+183 chars]
  - $ cat > /tmp/repro.py <<'EOF' from typing import Annotated, Any from fastapi import FastAPI, Query from pydantic import BeforeValidator, WithJsonSchema def test_repro(): try: app = FastAPI() FilterableStr = Annotated[ str | dict, BeforeValidator(lambda x: x), WithJsonSchema({"type": "string"}, mode="serialization"), …[+561 chars]
  - → exit=0: 
- **12** t+101.0 [0.949/0.5] 6007tok
  - thought: Now let's run it.
  - $ python3 /tmp/repro.py
  - → exit=0: Caught expected AssertionError with correct message! Repro passed!
- **13** t+102.4 [1.172/3.9] 6091tok {undeclared-tool, repeat#2}
  - thought: Now `verify.py` should be happy.
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: fastapi/dependencies/utils.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nCaught expected AssertionError with correct message!\nRepro passed!\nTests: tests/test_compat.py, …[+273 chars]
- **14** t+107.5 [0.718/0.0] 6354tok
  - thought: Everything is OK. I'll submit the patch.
  - submit_patch()
  - → ok: {'patch_size': 524, 'files_changed': 1}
- **15** t+108.2 [0.999/None] 6415tok fin=stop {no-tool-call}
  - thought: The issue is resolved. I've added the error message to the `AssertionError` in `fastapi/dependencies/utils.py` and verified it with a repro script.
  - (no tool call)
  - → text: 
