# fastapi_14479 — FAILED · eval-env-broken (starlette>=1 in sandbox (fastapi tests need <1))

- repo `fastapi/fastapi` · end `submitted`
- labels: eval-env-broken (starlette>=1 in sandbox (fastapi tests need <1)), agent-hit-env-error x1
- budget: tool calls counted 12 / emitted 14 (malformed 0) · LLM calls 15 · wall 48.5s (LLM 35.7s, tools 3.5s)
- context: max prompt 12281 tok · max completion 262 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 3 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- visible reasoning in 1/15 responses · agent tool results with env errors: 1
- command mix: search=5, write-scratch=2, read_file=1, edit_file=1, run-script=1, compile=1, test=1, get_status=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+1/-1) · agent ['fastapi/dependencies/utils.py'] (+1/-1)
  - `fastapi/dependencies/utils.py`: first seen call 1, read 2, edited 3, in patch True
- hidden tests: {'failed': 4} · target tests (added by test_patch): 0 · failed target 0 · failed other 4
- ⚠ eval-environment errors in hidden tests: ['starlette>=1 in sandbox (fastapi tests need <1)'] missing modules [] — the verdict may not reflect the patch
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
E       TypeError: Router.__init__() got an unexpected keyword argument 'on_startup'
fastapi/routing.py:981: TypeError
            AssertionError,
E       TypeError: Router.__init__() got an unexpected keyword argument 'on_startup'
fastapi/routing.py:981: TypeError
            AssertionError,
E       TypeError: Router.__init__() got an unexpected keyword argument 'on_startup'
fastapi/routing.py:981: TypeError
            AssertionError,
E       TypeError: Router.__init__() got an unexpected keyword argument 'on_startup'
fastapi/routing.py:981: TypeError
FAILED tests/test_invalid_sequence_param.py::test_invalid_sequence - TypeErro...
FAILED tests/test_invalid_sequence_param.py::test_invalid_tuple - TypeError: ...
FAILED tests/test_invalid_sequence_param.py::test_invalid_dict - TypeError: R...
FAILED tests/test_invalid_sequence_param.py::test_invalid_simple_dict - TypeE...
4 failed in 0.59s
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [7.255/0.6] 6472tok {env-error, tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from typing import Annotated, Any from fastapi import FastAPI, Query from pydantic import BeforeValidator, WithJsonSchema app = FastAPI() FilterableStr = Annotated[ str | dict, BeforeValidator(lambda x: x), WithJsonSchema({"type": "string"}, mode="serialization"), ] @app.get("/hello") async def get_hello(data: FilterableStr | None = Qu …[+329 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_7f8bb6de-0af_fs884b0s/tmp/repro.py", line 5, in <module> app = FastAPI() File "/tmp/swegemma_sandbox_7f8bb6de-0af_fs884b0s/workspace/fastapi/applications.py", line 928, in __init__ ] = webhooks or routing.APIRouter() ~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_7f8bb6de-0af_fs884b0s/workspace/fastapi/routing.py", line 981, in __init__ super().__init__( ~~~~~~~~~~~~~~~~^ routes=routes, ^^^^^^^^^^^^ …[+28 chars]
- **1** t+7.8 [6.059/0.5] 7272tok
  - $ cat > /tmp/repro.py <<'EOF' from typing import Annotated, Any from fastapi import FastAPI, Query from pydantic import BeforeValidator, WithJsonSchema from fastapi.routing import APIRoute from fastapi.dependencies.utils import get_dependant # We want to trigger the get_dependant call which calls analyze_param # The issue is in analyze_param in fastapi/dependencies/utils.py Fil …[+481 chars]
  - → exit=0: Caught expected AssertionError:
- **2** t+14.4 [0.934/0.0] 7573tok
  - read fastapi/dependencies/utils.py L500-
  - → ok: 150 lines TRUNCATED
- **3** t+15.3 [6.911/0.0] 9414tok
  - edit fastapi/dependencies/utils.py old=10L/390c new=10L/459c
  - → ok: occurrences=1 strategy=exact
- **4** t+22.3 [0.823/0.5] 9864tok
  - $ python /tmp/repro.py
  - → exit=0: Caught expected AssertionError: Query param 'data' must be of one of the supported types
- **5** t+23.6 [0.825/0.1] 9947tok
  - $ python -m py_compile fastapi/dependencies/utils.py
  - → exit=0: 
- **6** t+24.5 [0.912/0.0] 10016tok
  - $ grep -rln "analyze_param" tests | head -n 20
  - → exit=0: 
- **7** t+25.4 [0.924/0.0] 10089tok
  - $ grep -rln "get_dependant" tests | head -n 20
  - → exit=0: 
- **8** t+26.4 [0.711/0.0] 10163tok
  - $ grep -r "Query param" tests
  - → exit=0: tests/test_compat_params_v1.py:# Query parameter tests tests/test_tutorial/test_websockets/test_tutorial002.py: assert data == "Query parameter q is: 3" tests/test_tutorial/test_websockets/test_tutorial002.py: assert data == "Query parameter q is: 3"
- **9** t+27.1 [1.066/0.0] 10319tok
  - $ grep -r "AssertionError" tests | grep "Query param" | head -n 20
  - → exit=0: 
- **10** t+28.2 [0.79/0.0] 10396tok
  - $ grep -r "is_scalar_field" tests
  - → exit=0: tests/test_compat.py: is_scalar_field, tests/test_compat.py: assert not is_scalar_field(fields[0])
- **11** t+29.0 [1.063/1.8] 10502tok {tool-error}
  - $ timeout 100 python -m pytest tests/test_compat.py -x -q -p no:cacheprovider
  - → error: CommandError: [2026-09-27 11:01:59,396] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json. [exit=1] ....F =================================== FAILURES =================================== _________________________________ test_complex _________________________________ def test_complex(): > app = FastAPI() ^^^^^^^^^ tests/test_compat.py:59: _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ …[+29 chars]
- **12** t+31.8 [1.285/0.0] 12068tok
  - get_status()
  - → ok: {'tool_calls_used': 12, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 28, 'max_tool_calls': 40, 'time_seconds_remaining': 326.8770776900001, 'max_time_minutes': 6, 'agent_elapsed_seconds': 33.12292318500022, 'max_turns': 60, 'command_timeout_seconds': 120}
- **13** t+33.1 [0.468/0.0] 12231tok
  - submit_patch()
  - → ok: {'patch_size': 524, 'files_changed': 1}
- **14** t+33.6 [5.655/None] 12281tok fin=stop {no-tool-call}
  - thought: The issue was that an `AssertionError` was raised without a descriptive message when a query parameter had an invalid type annotation. I have updated `fastapi/dependencies/utils.py` to include a clear error message: `f"Query param {param_name!r} must be of one of the supported types"`. I verified the fix using a reproduction script that triggers the `AssertionError` and confirm …[+711 chars]
  - (no tool call)
  - → text: 
