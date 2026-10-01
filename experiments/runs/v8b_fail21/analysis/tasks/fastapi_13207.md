# fastapi_13207 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, no-tests-after-last-edit, compacted x1, undeclared-tool-call
- budget: tool calls counted 17 / emitted 19 (malformed 0) · LLM calls 21 · wall 81.0s (LLM 61.1s, tools 3.3s)
- context: max prompt 15018 tok · max completion 438 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 14 · edits 1/2 ok · tests run 0 (0 after last edit) · max identical streak 1
- near-duplicate consecutive calls 7 · scratch scripts written before the first edit 3
- compaction summaries built from agent history: 0/1
- visible reasoning in 1/20 responses · agent tool results with env errors: 0
- command mix: read_file=9, write-scratch=3, edit=2, run_skill_script=1, run-script=1, compile=1, get_status=1, submit_patch=1
- files: gold ['fastapi/_compat/v2.py'] (+12/-2) · agent ['fastapi/_compat/v2.py'] (+4/-4)
  - `fastapi/_compat/v2.py`: first seen call 4, read 4, edited 15, in patch True
- hidden tests: {'passed': 6} · target tests (added by test_patch): 1 · failed target 0 · failed other 0

## Issue
```text
🐛 Fix OpenAPI schema support for computed fields when using `separate_input_output_schemas=False`

This demonstrates how the output schema differs when the FastAPI app runs with different values for `separate_input_output_schemas` - namely, the computed fields are omitted.

Initially reported here: https://github.com/fastapi/fastapi/discussions/10342
```
## Gold patch
```diff
--- a/fastapi/_compat/v2.py
+++ b/fastapi/_compat/v2.py
@@ -180,8 +180,13 @@ def get_schema_from_model_field(
     ],
     separate_input_output_schemas: bool = True,
 ) -> Dict[str, Any]:
+    computed_fields = field._type_adapter.core_schema.get("schema", {}).get(
+        "computed_fields", []
+    )
     override_mode: Union[Literal["validation"], None] = (
-        None if separate_input_output_schemas else "validation"
+        None
+        if (separate_input_output_schemas or len(computed_fields) > 0)
+        else "validation"
     )
     # This expects that GenerateJsonSchema was already used to generate the definitions
     json_schema = field_mapping[(field, override_mode or field.mode)]
@@ -203,9 +208,14 @@ def get_definitions(
     Dict[Tuple[ModelField, Literal["validation", "serialization"]], JsonSchemaValue],
     Dict[str, Dict[str, Any]],
 ]:
+    has_computed_fields: bool = any(
+        field._type_adapter.core_schema.get("schema", {}).get("computed_fields", [])
+        for field in fields
+    )
+
     schema_generator = GenerateJsonSchema(ref_template=REF_TEMPLATE)
     override_mode: Union[Literal["validation"], None] = (
-        None if separate_input_output_schemas else "validation"
+        None if (separate_input_output_schemas or has_computed_fields) else "validation"
     )
     validation_fields = [field for field in fields if field.mode == "validation"]
     serialization_fields = [field for field in fields if field.mode == "serialization"]
```
## Hidden-test expectations (added test_patch lines that pin exact behavior)
```text
(none matched; see `task --full`)
```
## Agent patch
```diff
diff --git a/fastapi/_compat/v2.py b/fastapi/_compat/v2.py
index 3d91814c..bf6ef2a3 100644
--- a/fastapi/_compat/v2.py
+++ b/fastapi/_compat/v2.py
@@ -180,8 +180,8 @@ def get_schema_from_model_field(
     ],
     separate_input_output_schemas: bool = True,
 ) -> Dict[str, Any]:
-    override_mode: Union[Literal["validation"], None] = (
-        None if separate_input_output_schemas else "validation"
+    override_mode: Union[Literal["serialization"], None] = (
+        None if separate_input_output_schemas else "serialization"
     )
     # This expects that GenerateJsonSchema was already used to generate the definitions
     json_schema = field_mapping[(field, override_mode or field.mode)]
@@ -204,8 +204,8 @@ def get_definitions(
     Dict[str, Dict[str, Any]],
 ]:
     schema_generator = GenerateJsonSchema(ref_template=REF_TEMPLATE)
-    override_mode: Union[Literal["validation"], None] = (
-        None if separate_input_output_schemas else "validation"
+    override_mode: Union[Literal["serialization"], None] = (
+        None if separate_input_output_schemas else "serialization"
     )
     validation_fields = [field for field in fields if field.mode == "validation"]
     serialization_fields = [field for field in fields if field.mode == "serialization"]

```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [3.828/0.6] 6156tok {undeclared-tool}
  - run_skill_script({"args": ["separate_input_output_schemas", "computed_fields"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': 'find_code: 54 source files, 426 test files (paths relative to the repo root); terms: computed, computed_fields, fields, input, output, schemas, separate, separate_input_output_schemas\nSource files (best fi …[+2138 chars]
- **1** t+4.4 [7.484/0.9] 7117tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from pydantic import BaseModel, computed_field from fastapi.openapi.utils import get_openapi import json class Item(BaseModel): name: str @computed_field @property def description(self) -> str: return f"Item {self.name}" app = FastAPI(separate_input_output_schemas=False) @app.get("/items", r …[+679 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_60039aa8-9f7_zhqqqce_/tmp/repro.py", line 20, in <module> openapi_schema = get_openapi(app, app.title, app.version, app.description, app.routes) TypeError: get_openapi() takes 0 positional arguments but 5 were given [exit=1] Traceback (most recent call last): File "/tmp/swegemma_sandbox_60039aa8-9f7_zhqqqce_/tmp/repro.py", line 20, in <module> openapi_schema = get_openapi(app, app.title, app.version, …[+27 chars]
- **2** t+12.9 [1.087/0.0] 7704tok
  - read fastapi/openapi/utils.py L460-
  - → ok: 99 lines
- **3** t+13.9 [8.204/0.5] 8957tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from pydantic import BaseModel, computed_field from fastapi.openapi.utils import get_openapi import json class Item(BaseModel): name: str @computed_field @property def description(self) -> str: return f"Item {self.name}" app = FastAPI(separate_input_output_schemas=False) @app.get("/items", r …[+712 chars]
  - → exit=0: { "openapi": "3.1.0", "info": { "title": "FastAPI", "version": "0.1.0" }, "paths": { "/items": { "get": { "summary": "Read Item", "operationId": "read_item_items_get", "responses": { "200": { "description": "Successful Response", "content": { "application/json": { "schema": { "$ref": "#/components/schemas/Item" } } } } } } } }, "components": { "schemas": { "Item": { "properties": { "name": { "type": "string", "title": …[+208 chars]
- **4** t+22.7 [1.261/0.0] 9710tok
  - read fastapi/_compat/v2.py L190-
  - → ok: 150 lines TRUNCATED
- **5** t+23.9 [1.816/0.0] 11625tok
  - read fastapi/_compat/v2.py L1-
  - → ok: 150 lines TRUNCATED
- **6** t+25.8 [1.78/0.0] 13156tok
  - read fastapi/_compat/v2.py L200-
  - → ok: 150 lines TRUNCATED
- **7** t+27.6 [11.63/0.5] 15018tok {tool-error}
  - $ cat > /tmp/repro_both.py <<'EOF' from fastapi import FastAPI from pydantic import BaseModel, computed_field from fastapi.openapi.utils import get_openapi import json class Item(BaseModel): name: str @computed_field @property def description(self) -> str: return f"Item {self.name}" def check_schema(separate_input_output_schemas: bool): app = Fa …[+1033 chars]
  - → error: CommandError: separate_input_output_schemas=True: SUCCESS separate_input_output_schemas=False: FAILURE SOME FAILED [exit=1] separate_input_output_schemas=True: SUCCESS separate_input_output_schemas=False: FAILURE SOME FAILED
  ── compaction-summary-request @call 8
     summary the model will continue from: The conversation is a setup for a software engineering task within the `fastapi/fastapi` repository. **Problem Statement:** There is a bug where computed fields are omitted from the OpenAPI schema when `separate_input_output_schemas` is set to `False`. **Task Objectives:** * Fix the OpenAPI schema support for computed fields when `separate_input_output_schemas=False`. * Verify the fix with targeted tests. * Submit a patch to resolve the issue. **Constraints & Environment:** * **Budget:** 6 minutes, 40 tool calls, and 60 loop iterations. * **Environment:** Offline; all dependencies are pre-installed. Source code is located in `/workspace`. * **Limits:** 120s command timeou …[+318 chars]
  ── context-reset (post-compaction) @call 9
- **9** t+45.7 [4.337/0.0] 7568tok
  - read fastapi/_compat/v2.py L200-230
  - → ok: 31 lines
- **10** t+50.1 [1.243/0.0] 8046tok
  - read fastapi/_compat/v2.py L231-250
  - → ok: 20 lines
- **11** t+51.3 [1.21/0.0] 8448tok
  - read fastapi/_compat/v2.py L150-200
  - → ok: 51 lines
- **12** t+52.6 [1.362/0.0] 9110tok
  - read fastapi/_compat/v2.py L180-199
  - → ok: 20 lines
- **13** t+53.9 [1.149/0.0] 9506tok
  - read fastapi/_compat/v2.py L200-250
  - → ok: 51 lines
- **14** t+55.1 [6.027/0.1] 10270tok {tool-error}
  - $ cat > /tmp/old.txt <<'OLD_EOF' override_mode: Union[Literal["validation"], None] = ( None if separate_input_output_schemas else "validation" ) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' override_mode: Union[Literal["serialization"], None] = ( None if separate_input_output_schemas else "serialization" ) NEW_EOF python3 - <<'PY_EOF' import pathlib; p = …[+276 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 2 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 2 times: re-read the lines and copy them exactly
- **15** t+61.2 [6.094/0.1] 10669tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' override_mode: Union[Literal["validation"], None] = ( None if separate_input_output_schemas else "validation" ) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' override_mode: Union[Literal["serialization"], None] = ( None if separate_input_output_schemas else "serialization" ) NEW_EOF python3 - <<'PY_EOF' import pathlib; p = …[+349 chars]
  - → exit=0: edited
- **16** t+67.4 [0.742/0.5] 10966tok
  - $ timeout 20 python /tmp/repro_both.py
  - → exit=0: separate_input_output_schemas=True: SUCCESS separate_input_output_schemas=False: SUCCESS ALL PASSED
- **17** t+68.6 [0.761/0.1] 11069tok
  - $ python -m py_compile fastapi/_compat/v2.py
  - → exit=0: 
- **18** t+69.5 [0.312/0.0] 11139tok
  - get_status()
  - → ok: {'tool_calls_used': 17, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 23, 'max_tool_calls': 40, 'time_seconds_remaining': 290.1992411760002, 'max_time_minutes': 6, 'agent_elapsed_seconds': 69.80075967199991, 'max_turns': 60, 'command_timeout_seconds': 120}
- **19** t+69.8 [0.46/0.0] 11302tok
  - submit_patch()
  - → ok: {'patch_size': 1280, 'files_changed': 1}
- **20** t+70.3 [0.305/None] 11353tok fin=stop {no-tool-call}
  - thought: <|channel>thought <channel|>
  - (no tool call)
  - → text: 
