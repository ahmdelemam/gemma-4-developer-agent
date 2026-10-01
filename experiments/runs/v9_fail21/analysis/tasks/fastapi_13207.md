# fastapi_13207 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, malformed-calls x1, late-first-edit (call 33), compacted x2, undeclared-tool-call
- budget: tool calls counted 34 / emitted 35 (malformed 1) · LLM calls 38 · wall 128.5s (LLM 100.9s, tools 8.5s)
- context: max prompt 14932 tok · max completion 508 · compactions 2 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 33 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 7 · scratch scripts written before the first edit 5
- compaction summaries built from agent history: 0/2
- malformed calls: 1 from call 19 · recovered afterwards: True (edit_file: 0 malformed, valid edit landed later: None) · shapes {'value-split-into-bogus-keys': 1}
- visible reasoning in 1/36 responses · agent tool results with env errors: 0
- command mix: read_file=13, search=6, write-scratch=5, view=5, run_skill_script=1, other=1, edit=1, run-script=1, test=1, submit_patch=1
- files: gold ['fastapi/_compat/v2.py'] (+12/-2) · agent ['fastapi/_compat/v2.py'] (+2/-2)
  - `fastapi/_compat/v2.py`: first seen call 5, read 5, edited 33, in patch True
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
index 3d91814c..5df02214 100644
--- a/fastapi/_compat/v2.py
+++ b/fastapi/_compat/v2.py
@@ -181,7 +181,7 @@ def get_schema_from_model_field(
     separate_input_output_schemas: bool = True,
 ) -> Dict[str, Any]:
     override_mode: Union[Literal["validation"], None] = (
-        None if separate_input_output_schemas else "validation"
+        None if separate_input_output_schemas else "serialization"
     )
     # This expects that GenerateJsonSchema was already used to generate the definitions
     json_schema = field_mapping[(field, override_mode or field.mode)]
@@ -205,7 +205,7 @@ def get_definitions(
 ]:
     schema_generator = GenerateJsonSchema(ref_template=REF_TEMPLATE)
     override_mode: Union[Literal["validation"], None] = (
-        None if separate_input_output_schemas else "validation"
+        None if separate_input_output_schemas else "serialization"
     )
     validation_fields = [field for field in fields if field.mode == "validation"]
     serialization_fields = [field for field in fields if field.mode == "serialization"]

```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [3.965/0.7] 6227tok {undeclared-tool}
  - run_skill_script({"args": ["separate_input_output_schemas", "computed_fields"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 53 source files, 426 test files (paths relative to the repo root); terms: computed, computed_fields, fields, input, output, schemas, separate, separate_input_output_schem …[+2192 chars]
- **1** t+4.6 [7.748/1.0] 7183tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from pydantic import BaseModel, computed_field from fastapi.openapi.utils import get_openapi app = FastAPI(separate_input_output_schemas=False) class Item(BaseModel): name: str price: float @computed_field @property def total_cost(self) -> float: return self.price * 1.2 @app.get("/items", re …[+647 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_453ec75e-0ce_ecfveetu/tmp/repro.py", line 20, in <module> openapi_schema = get_openapi(app, app.openapi_url) TypeError: get_openapi() takes 0 positional arguments but 2 were given [exit=1] Traceback (most recent call last): File "/tmp/swegemma_sandbox_453ec75e-0ce_ecfveetu/tmp/repro.py", line 20, in <module> openapi_schema = get_openapi(app, app.openapi_url) TypeError: get_openapi() takes 0 positiona …[+28 chars]
- **2** t+13.4 [1.181/0.0] 7744tok
  - $ sed -n '460,475p' fastapi/openapi/utils.py
  - → exit=0: flat_models = callback_flat_models + list( body_fields_from_routes + responses_from_routes + request_fields_from_routes ) return flat_models def get_openapi( *, title: str, version: str, openapi_version: str = "3.1.0", summary: Optional[str] = None, description: Optional[str] = None, routes: Sequence[BaseRoute], webhooks: Optional[Sequence[BaseRoute]] = None,
- **3** t+14.6 [8.045/0.5] 7950tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from pydantic import BaseModel, computed_field from fastapi.openapi.utils import get_openapi from fastapi.routing import APIRoute app = FastAPI(separate_input_output_schemas=False) class Item(BaseModel): name: str price: float @computed_field @property def total_cost(self) -> float: return se …[+772 chars]
  - → error: CommandError: { "openapi": "3.1.0", "info": { "title": "FastAPI", "version": "0.1.0" }, "paths": { "/items": { "get": { "summary": "Read Item", "operationId": "read_item_items_get", "responses": { "200": { "description": "Successful Response", "content": { "application/json": { "schema": { "$ref": "#/components/schemas/Item" } } } } } } } }, "components": { "schemas": { "Item": { "properties": { "name": { "type": "string", "title": "Name" }, "price": { "type": "number", "titl …[+27 chars]
- **4** t+23.1 [1.483/0.0] 8992tok
  - $ sed -n '262,342p' fastapi/_compat/main.py
  - → exit=0: model_name_map = v1.get_model_name_map(all_flat_models) return model_name_map def get_definitions( *, fields: List[ModelField], model_name_map: ModelNameMap, separate_input_output_schemas: bool = True, ) -> Tuple[ Dict[ Tuple[ModelField, Literal["validation", "serialization"]], may_v1.JsonSchemaValue, ], Dict[str, Dict[str, Any]], ]: if sys.version_info < (3, 14): v1_fields = [field for field in fields if isinstance(field, may_v1.ModelField)] v1_field_maps, v1_definitions = m …[+109 chars]
- **5** t+24.6 [1.39/0.0] 9942tok
  - $ sed -n '192,272p' fastapi/_compat/v2.py
  - → exit=0: "_", " " ) return json_schema def get_definitions( *, fields: Sequence[ModelField], model_name_map: ModelNameMap, separate_input_output_schemas: bool = True, ) -> Tuple[ Dict[Tuple[ModelField, Literal["validation", "serialization"]], JsonSchemaValue], Dict[str, Dict[str, Any]], ]: schema_generator = GenerateJsonSchema(ref_template=REF_TEMPLATE) override_mode: Union[Literal["validation"], None] = ( None if separate_input_output_schemas else "validation" ) validation_fields = [ …[+149 chars]
- **6** t+26.0 [1.305/0.0] 10910tok
  - $ grep -rn "GenerateJsonSchema" fastapi/_compat/v2.py
  - → exit=0: 31:from pydantic.json_schema import GenerateJsonSchema as GenerateJsonSchema 186: # This expects that GenerateJsonSchema was already used to generate the definitions 206: schema_generator = GenerateJsonSchema(ref_template=REF_TEMPLATE)
- **7** t+27.4 [0.775/0.0] 11040tok {tool-error}
  - $ read_file filepath=fastapi/_compat/v2.py
  - → error: CommandError: /bin/bash: line 1: read_file: command not found [exit=127] /bin/bash: line 1: read_file: command not found
- **8** t+28.2 [0.657/0.0] 11159tok
  - read fastapi/_compat/v2.py
  - → ok: 150 lines TRUNCATED
- **9** t+28.8 [1.962/0.0] 12655tok
  - read fastapi/_compat/v2.py L190-280
  - → ok: 91 lines
- **10** t+30.8 [1.386/0.2] 13842tok
  - $ grep -rn "computed_field" .
  - → exit=0: ./docs/en/docs/release-notes.md:2807:* ✨ Enable Pydantic's serialization mode for responses, add support for Pydantic's `computed_field`, better OpenAPI for response models, proper required attributes, better generated clients. PR [#10011](https://github.com/tiangolo/fastapi/pull/10011) by [@tiangolo](https://github.com/tiangolo). ./tests/test_computed_fields.py:12: from pydantic import BaseModel, computed_field ./tests/test_computed_fields.py:18: @computed_field [stderr] gre …[+36 chars]
- **11** t+32.4 [0.774/0.0] 14062tok
  - $ cat tests/test_computed_fields.py
  - → exit=0: import pytest from fastapi import FastAPI from fastapi.testclient import TestClient from .utils import needs_pydanticv2 @pytest.fixture(name="client") def get_client(): app = FastAPI() from pydantic import BaseModel, computed_field class Rectangle(BaseModel): width: int length: int @computed_field @property def area(self) -> int: return self.width * self.length @app.get("/") def read_root() -> Rectangle: return Rectangle(width=3, length=4) @app.get("/responses", responses={20 …[+111 chars]
- **12** t+33.2 [7.725/0.5] 14932tok {tool-error}
  - $ cat > /tmp/repro_v2.py <<'EOF' from fastapi import FastAPI from pydantic import BaseModel, computed_field import json app = FastAPI(separate_input_output_schemas=False) class Item(BaseModel): name: str price: float @computed_field @property def total_cost(self) -> float: return self.price * 1.2 @app.get("/items", response_model=Item) def read_ite …[+543 chars]
  - → error: CommandError: FAILED: computed field 'total_cost' not found in schema [exit=1] FAILED: computed field 'total_cost' not found in schema
  ── compaction-summary-request @call 13
     summary the model will continue from: The user has provided a software engineering task for the `fastapi/fastapi` repository. **Problem Statement:** There is a bug where computed fields are omitted from the OpenAPI schema when `separate_input_output_schemas` is set to `False`. **Context & Constraints:** - **Goal:** Fix the OpenAPI schema support for computed fields in the specific configuration described. - **Time Budget:** 6 minutes. - **Tool Budget:** 40 calls. - **Environment:** Offline, with all dependencies pre-installed in `/workspace`. - **Requirements:** Analyze the codebase, verify the fix with tests, and submit a patch. **Current Status:** The conversation has just begun. The AI has been provided wi …[+186 chars]
  ── context-reset (post-compaction) @call 14
- **14** t+46.5 [2.91/0.2] 5109tok
  - $ grep -rn "separate_input_output_schemas" .
  - → exit=0: ./docs/es/docs/how-to/separate-openapi-schemas.md:86:En ese caso, puedes desactivar esta funcionalidad en **FastAPI**, con el parámetro `separate_input_output_schemas=False`. ./docs/es/docs/how-to/separate-openapi-schemas.md:90:El soporte para `separate_input_output_schemas` fue agregado en FastAPI `0.102.0`. 🤓 ./docs/de/docs/how-to/separate-openapi-schemas.md:86:In diesem Fall können Sie diese Funktion in **FastAPI** mit dem Parameter `separate_input_output_schemas=False` de …[+215 chars]
- **15** t+49.6 [1.489/0.0] 6987tok {repeat#2}
  - read fastapi/_compat/v2.py
  - → ok: 150 lines TRUNCATED
- **16** t+51.1 [1.706/0.0] 8483tok
  - read fastapi/_compat/v2.py L181-210
  - → ok: 30 lines
- **17** t+52.8 [1.293/0.0] 8999tok
  - read fastapi/_compat/v2.py L211-300
  - → ok: 90 lines
- **18** t+54.1 [1.534/0.0] 10080tok
  - read fastapi/_compat/v2.py L301-486
  - → ok: 150 lines TRUNCATED
- **19** t+55.6 [2.05/0.0] 11972tok {malformed-args}
  - read fastapi/_compat/v2.py L-486
  - raw args (missing [], unexpected ['start_line"']): `{"end_line": 486, "filepath": "fastapi/_compat/v2.py", "start_line\"": 451}`
  - → ok: 150 lines TRUNCATED
- **20** t+57.7 [1.786/0.0] 13484tok
  - $ grep -n "override_mode" fastapi/_compat/v2.py
  - → exit=0: 183: override_mode: Union[Literal["validation"], None] = ( 187: json_schema = field_mapping[(field, override_mode or field.mode)] 207: override_mode: Union[Literal["validation"], None] = ( 241: (field, override_mode or field.mode, field._type_adapter.core_schema)
- **21** t+59.5 [11.988/0.5] 13646tok
  - $ cat > /tmp/repro_v3.py <<'EOF' from fastapi import FastAPI from pydantic import BaseModel, computed_field import json def test_separate_true(): app = FastAPI(separate_input_output_schemas=True) class Item(BaseModel): name: str price: float @computed_field @property def total_cost(self) -> float: return self.price * 1. …[+1307 chars]
  - → exit=0: separate_input_output_schemas=True: SUCCESS separate_input_output_schemas=False: FAILED
- **22** t+72.0 [1.46/0.0] 14212tok {repeat#2}
  - read fastapi/_compat/v2.py L181-210
  - → ok: 30 lines
- **23** t+73.5 [1.365/0.0] 14728tok
  - $ sed -n '181,210p' fastapi/_compat/v2.py
  - → exit=0: separate_input_output_schemas: bool = True, ) -> Dict[str, Any]: override_mode: Union[Literal["validation"], None] = ( None if separate_input_output_schemas else "validation" ) # This expects that GenerateJsonSchema was already used to generate the definitions json_schema = field_mapping[(field, override_mode or field.mode)] if "$ref" not in json_schema: # TODO remove when deprecating Pydantic v1 # Ref: https://github.com/pydantic/pydantic/blob/d61792cc42c80b13b23e3ffa74bc37e …[+138 chars]
  ── compaction-summary-request @call 24
     summary the model will continue from: The AI agent has been assigned a bug fix for the `fastapi/fastapi` repository. The issue involves computed fields being omitted from the OpenAPI schema when `separate_input_output_schemas` is set to `False`. **Key Information:** * **Objective:** Restore OpenAPI schema support for computed fields under the specified configuration. * **Constraints:** The agent has a limited time budget (6 minutes) and tool budget (40 calls). **Status:** * **Decisions Made:** None. * **Unresolved Tasks:** The entire task remains open, including code analysis, bug verification via tests, and the implementation/submission of a patch.
  ── context-reset (post-compaction) @call 25
- **25** t+77.7 [3.159/0.0] 5142tok {repeat#2}
  - read fastapi/_compat/v2.py L211-300
  - → ok: 90 lines
- **26** t+80.9 [1.425/0.0] 6223tok
  - $ grep -rn "separate_input_output_schemas" fastapi/ || echo "NO MATCH"
  - → exit=0: fastapi/applications.py:791: separate_input_output_schemas: Annotated[ fastapi/applications.py:875: self.separate_input_output_schemas = separate_input_output_schemas fastapi/applications.py:1078: separate_input_output_schemas=self.separate_input_output_schemas, fastapi/openapi/utils.py:102: separate_input_output_schemas: bool = True, fastapi/openapi/utils.py:133: separate_input_output_schemas=separate_input_output_schemas, fastapi/openapi/utils.py:175: separate_input_output_ …[+157 chars]
- **27** t+82.3 [1.49/0.0] 7365tok {repeat#3}
  - read fastapi/_compat/v2.py L181-210
  - → ok: 30 lines
- **28** t+83.8 [1.161/0.0] 7881tok
  - read fastapi/_compat/v2.py L211-230
  - → ok: 20 lines
- **29** t+85.0 [0.973/0.0] 8185tok
  - $ grep -rn "computed_field" fastapi/ || echo "NO MATCH"
  - → exit=0: NO MATCH
- **30** t+86.0 [1.051/0.0] 8255tok {repeat#4}
  - read fastapi/_compat/v2.py L181-210
  - → ok: 30 lines
- **31** t+87.1 [11.708/0.5] 8771tok
  - $ cat > /tmp/repro_v4.py <<'EOF' from fastapi import FastAPI from pydantic import BaseModel, computed_field import json def test_separate_true(): app = FastAPI(separate_input_output_schemas=True) class Item(BaseModel): name: str price: float @computed_field @property def total_cost(self) -> float: return self.price * 1. …[+1307 chars]
  - → exit=0: separate_input_output_schemas=True: SUCCESS separate_input_output_schemas=False: FAILED
- **32** t+99.3 [1.35/0.0] 9373tok {repeat#5}
  - read fastapi/_compat/v2.py L181-210
  - → ok: 30 lines
- **33** t+100.7 [6.35/0.1] 9924tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' override_mode: Union[Literal["validation"], None] = ( None if separate_input_output_schemas else "validation" ) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' override_mode: Union[Literal["validation"], None] = ( None if separate_input_output_schemas else "serialization" ) NEW_EOF python3 - <<'PY_EOF' import pathlib, py_com …[+337 chars]
  - → exit=0: edited, compiles
- **34** t+107.1 [0.87/0.5] 10260tok
  - $ python3 /tmp/repro_v4.py
  - → exit=0: separate_input_output_schemas=True: SUCCESS separate_input_output_schemas=False: SUCCESS
- **35** t+108.5 [0.953/3.8] 10383tok {undeclared-tool}
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: fastapi/_compat/v2.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\n ],\n "title": "Item"\n }\n }\n }\n}\n\nSUCCESS: computed field \'total_cost\' found in schema\nTests: te …[+454 chars]
- **36** t+113.3 [0.499/0.0] 10689tok
  - submit_patch()
  - → ok: {'patch_size': 1116, 'files_changed': 1}
- **37** t+113.8 [3.941/None] 10735tok fin=stop {no-tool-call}
  - thought: The issue was that when `separate_input_output_schemas` was set to `False`, the `override_mode` in `fastapi/_compat/v2.py` was set to `"validation"`. However, computed fields in Pydantic v2 are primarily part of the serialization process, not the validation process. By changing the `override_mode` to `"serialization"` when `separate_input_output_schemas` is `False`, the compute …[+343 chars]
  - (no tool call)
  - → text: 
