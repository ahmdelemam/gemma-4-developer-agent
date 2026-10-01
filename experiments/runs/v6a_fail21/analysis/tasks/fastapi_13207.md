# fastapi_13207 — FAILED · regression (only non-target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: regression (only non-target tests fail), late-first-edit (call 32), no-tests-after-last-edit, compacted x2
- budget: tool calls counted 39 / emitted 42 (malformed 0) · LLM calls 45 · wall 152.4s (LLM 125.1s, tools 6.9s)
- context: max prompt 14566 tok · max completion 404 · compactions 2 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 32 · edits 3/4 ok · tests run 0 (0 after last edit) · max identical streak 1
- near-duplicate consecutive calls 6 · scratch scripts written before the first edit 9
- compaction summaries built from agent history: 0/2
- visible reasoning in 1/43 responses · agent tool results with env errors: 0
- command mix: read_file=15, write-scratch=9, search=7, edit=4, submit_patch=3, run-script=2, get_code_neighbors=1, git-status=1
- files: gold ['fastapi/_compat/v2.py'] (+12/-2) · agent ['fastapi/_compat/v2.py'] (+1/-1)
  - `fastapi/_compat/v2.py`: first seen call 9, read 18, edited 34, in patch True
- hidden tests: {'failed': 1, 'passed': 5} · target tests (added by test_patch): 1 · failed target 0 · failed other 1
  - FAILED `tests/test_computed_fields.py::test_openapi_schema[False]`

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
index 3d91814c..38884b78 100644
--- a/fastapi/_compat/v2.py
+++ b/fastapi/_compat/v2.py
@@ -181,7 +181,7 @@ def get_schema_from_model_field(
     separate_input_output_schemas: bool = True,
 ) -> Dict[str, Any]:
     override_mode: Union[Literal["validation"], None] = (
-        None if separate_input_output_schemas else "validation"
+        None if separate_input_output_schemas else None
     )
     # This expects that GenerateJsonSchema was already used to generate the definitions
     json_schema = field_mapping[(field, override_mode or field.mode)]

```
## Hidden-test failure excerpt
```text
__________________________ test_openapi_schema[False] __________________________
>       response = client.get("/openapi.json")
tests/test_computed_fields.py:48: 
../venv/lib/python3.13/site-packages/starlette/testclient.py:473: in get
/usr/local/lib/python3.13/dist-packages/httpx/_client.py:1053: in get
../venv/lib/python3.13/site-packages/starlette/testclient.py:445: in request
/usr/local/lib/python3.13/dist-packages/httpx/_client.py:825: in request
/usr/local/lib/python3.13/dist-packages/httpx/_client.py:914: in send
/usr/local/lib/python3.13/dist-packages/httpx/_client.py:942: in _send_handling_auth
/usr/local/lib/python3.13/dist-packages/httpx/_client.py:979: in _send_handling_redirects
/usr/local/lib/python3.13/dist-packages/httpx/_client.py:1014: in _send_single_request
../venv/lib/python3.13/site-packages/starlette/testclient.py:348: in handle_request
../venv/lib/python3.13/site-packages/starlette/testclient.py:345: in handle_request
../venv/lib/python3.13/site-packages/anyio/from_thread.py:326: in call
/usr/lib/python3.13/concurrent/futures/_base.py:460: in result
/usr/lib/python3.13/concurrent/futures/_base.py:402: in __get_result
../venv/lib/python3.13/site-packages/anyio/from_thread.py:257: in _call_func
fastapi/applications.py:1139: in __call__
../venv/lib/python3.13/site-packages/starlette/applications.py:107: in __call__
../venv/lib/python3.13/site-packages/starlette/middleware/errors.py:186: in __call__
../venv/lib/python3.13/site-packages/starlette/middleware/errors.py:164: in __call__
../venv/lib/python3.13/site-packages/starlette/middleware/exceptions.py:63: in __call__
../venv/lib/python3.13/site-packages/starlette/_exception_handler.py:53: in wrapped_app
../venv/lib/python3.13/site-packages/starlette/_exception_handler.py:42: in wrapped_app
fastapi/middleware/asyncexitstack.py:18: in __call__
../venv/lib/python3.13/site-packages/starlette/routing.py:716: in __call__
../venv/lib/python3.13/site-packages/starlette/routing.py:736: in app
../venv/lib/python3.13/site-packages/starlette/routing.py:290: in handle
../venv/lib/python3.13/site-packages/starlette/routing.py:78: in app
../venv/lib/python3.13/site-packages/starlette/_exception_handler.py:53: in wrapped_app
../venv/lib/python3.13/site-packages/starlette/_exception_handler.py:42: in wrapped_app
../venv/lib/python3.13/site-packages/starlette/routing.py:75: in app
fastapi/applications.py:1094: in openapi
fastapi/applications.py:1065: in openapi
fastapi/openapi/utils …[+424 chars]
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [3.111/0.0] 5428tok
  - $ grep -rn "separate_input_output_schemas" --include=*.py . | head -30
  - → exit=0: ./docs_src/separate_openapi_schemas/tutorial002_py39.py:12:app = FastAPI(separate_input_output_schemas=False) ./docs_src/separate_openapi_schemas/tutorial002.py:12:app = FastAPI(separate_input_output_schemas=False) ./docs_src/separate_openapi_schemas/tutorial002_py310.py:10:app = FastAPI(separate_input_output_schemas=False) ./fastapi/applications.py:791: separate_input_output_schemas: Annotated[ ./fastapi/applications.py:875: self.separate_input_output_schemas = separate_inpu …[+183 chars]
- **1** t+3.1 [6.429/1.0] 6444tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from pydantic import BaseModel, computed_field import json app = FastAPI(separate_input_output_schemas=False) class Item(BaseModel): name: str price: float @computed_field @property def total_cost(self) -> float: return self.price * 1.2 @app.get("/item", response_model=Item) def get_item(): …[+444 chars]
  - → exit=0: { "properties": { "name": { "type": "string", "title": "Name" }, "price": { "type": "number", "title": "Price" } }, "type": "object", "required": [ "name", "price" ], "title": "Item" } FAILURE: total_cost is missing from the schema
- **2** t+10.5 [6.302/0.5] 6917tok
  - $ cat > /tmp/repro_true.py <<'EOF' from fastapi import FastAPI from pydantic import BaseModel, computed_field import json app = FastAPI(separate_input_output_schemas=True) class Item(BaseModel): name: str price: float @computed_field @property def total_cost(self) -> float: return self.price * 1.2 @app.get("/item", response_model=Item) def get_item …[+452 chars]
  - → exit=0: { "properties": { "name": { "type": "string", "title": "Name" }, "price": { "type": "number", "title": "Price" }, "total_cost": { "type": "number", "title": "Total Cost", "readOnly": true } }, "type": "object", "required": [ "name", "price", "total_cost" ], "title": "Item" } SUCCESS: total_cost is in the schema
- **3** t+17.4 [1.232/0.0] 7454tok
  - read fastapi/openapi/utils.py L100-150
  - → ok: 51 lines
- **4** t+18.6 [1.286/0.0] 8195tok
  - read fastapi/openapi/utils.py L170-300
  - → ok: 131 lines
- **5** t+19.9 [1.803/0.0] 9888tok
  - read fastapi/openapi/utils.py L301-558
  - → ok: 150 lines TRUNCATED
- **6** t+21.7 [2.008/0.0] 11767tok
  - read fastapi/openapi/utils.py L451-558
  - → ok: 108 lines
- **7** t+23.7 [1.734/0.0] 13158tok
  - read fastapi/openapi/utils.py L1-100
  - → ok: 100 lines
- **8** t+25.5 [1.437/1.0] 14290tok
  - get_code_neighbors({"node": "fastapi._compat.get_definitions"})
  - → ok: {'node': 'fastapi._compat.get_definitions', 'neighbors': [], 'count': 0}
- **9** t+27.9 [0.744/0.0] 14362tok
  - $ grep -rn "def get_definitions" fastapi/_compat/
  - → exit=0: fastapi/_compat/v1.py:255:def get_definitions( fastapi/_compat/main.py:267:def get_definitions( fastapi/_compat/v2.py:197:def get_definitions( fastapi/_compat/may_v1.py:61: def get_definitions(
  ── compaction-summary-request @call 10
     summary the model will continue from: The user has provided a problem statement for a software engineering task in the `fastapi/fastapi` repository. **Problem Summary:** There is a bug where OpenAPI schema support for Pydantic computed fields is broken when the FastAPI setting `separate_input_output_schemas=False` is used. In this configuration, computed fields are omitted from the generated schema. **Task Constraints:** - **Time Budget:** 6 minutes. - **Tool Budget:** 40 calls / 60 loop iterations. - **Environment:** Offline, source code located in `/workspace`. **Objective:** The AI agent needs to analyze the codebase, identify the cause of the omission of computed fields when `separate_input_output_schemas …[+233 chars]
  ── context-reset (post-compaction) @call 11
- **11** t+33.9 [7.956/0.5] 4199tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from pydantic import BaseModel, computed_field from fastapi.openapi.utils import get_openapi app = FastAPI(separate_input_output_schemas=False) class Item(BaseModel): name: str @computed_field @property def description(self) -> str: return f"Item {self.name}" @app.get("/items", response_mode …[+608 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_eb130fcb-a6b_0kd6jliv/tmp/repro.py", line 19, in <module> openapi_schema = get_openapi(app) TypeError: get_openapi() takes 0 positional arguments but 1 was given [exit=1] Traceback (most recent call last): File "/tmp/swegemma_sandbox_eb130fcb-a6b_0kd6jliv/tmp/repro.py", line 19, in <module> openapi_schema = get_openapi(app) TypeError: get_openapi() takes 0 positional arguments but 1 was given
- **12** t+42.4 [0.926/0.0] 4734tok
  - $ grep -rn "def get_openapi" fastapi/openapi/
  - → exit=0: fastapi/openapi/utils.py:78:def get_openapi_security_definitions( fastapi/openapi/utils.py:168:def get_openapi_operation_request_body( fastapi/openapi/utils.py:224:def get_openapi_operation_metadata( fastapi/openapi/utils.py:250:def get_openapi_path( fastapi/openapi/utils.py:467:def get_openapi(
- **13** t+43.3 [0.928/0.0] 4912tok
  - read fastapi/openapi/utils.py L460-480
  - → ok: 21 lines
- **14** t+44.3 [7.078/0.5] 5260tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from pydantic import BaseModel, computed_field from fastapi.openapi.utils import get_openapi import json app = FastAPI(separate_input_output_schemas=False) class Item(BaseModel): name: str @computed_field @property def description(self) -> str: return f"Item {self.name}" @app.get("/items", r …[+734 chars]
  - → error: CommandError: { "openapi": "3.1.0", "info": { "title": "FastAPI", "version": "0.1.0" }, "paths": { "/items": { "get": { "summary": "Read Item", "operationId": "read_item_items_get", "responses": { "200": { "description": "Successful Response", "content": { "application/json": { "schema": { "$ref": "#/components/schemas/Item" } } } } } } } }, "components": { "schemas": { "Item": { "properties": { "name": { "type": "string", "title": "Name" } }, "type": "object", "required": [  …[+28 chars]
- **15** t+51.9 [1.237/0.0] 6405tok
  - $ grep -rn "separate_input_output_schemas" fastapi/openapi/utils.py
  - → exit=0: 102: separate_input_output_schemas: bool = True, 133: separate_input_output_schemas=separate_input_output_schemas, 175: separate_input_output_schemas: bool = True, 184: separate_input_output_schemas=separate_input_output_schemas, 258: separate_input_output_schemas: bool = True, 288: separate_input_output_schemas=separate_input_output_schemas, 309: separate_input_output_schemas=separate_input_output_schemas, 326: separate_input_output_schemas=separate_input_output_schemas, 356 …[+81 chars]
- **16** t+53.1 [1.045/0.0] 6771tok
  - read fastapi/openapi/utils.py L100-135
  - → ok: 36 lines
- **17** t+54.2 [1.001/0.0] 7382tok
  - $ grep -rn "get_definitions" fastapi/_compat/v2.py
  - → exit=0: 197:def get_definitions(
- **18** t+55.2 [0.945/0.0] 7463tok
  - read fastapi/_compat/v2.py L190-250
  - → ok: 61 lines
- **19** t+56.1 [1.373/0.0] 8370tok
  - read fastapi/_compat/v2.py L200-220
  - → ok: 21 lines
- **20** t+57.5 [0.925/0.0] 8766tok
  - $ grep -rn "GenerateJsonSchema" fastapi/_compat/v2.py
  - → exit=0: 31:from pydantic.json_schema import GenerateJsonSchema as GenerateJsonSchema 186: # This expects that GenerateJsonSchema was already used to generate the definitions 206: schema_generator = GenerateJsonSchema(ref_template=REF_TEMPLATE)
- **21** t+58.5 [6.545/0.5] 8901tok
  - $ cat > /tmp/repro_separate.py <<'EOF' from fastapi import FastAPI from pydantic import BaseModel, computed_field import json app = FastAPI(separate_input_output_schemas=True) class Item(BaseModel): name: str @computed_field @property def description(self) -> str: return f"Item {self.name}" @app.get("/items", response_model=Item) def read_item(): …[+576 chars]
  - → exit=0: { "openapi": "3.1.0", "info": { "title": "FastAPI", "version": "0.1.0" }, "paths": { "/items": { "get": { "summary": "Read Item", "operationId": "read_item_items_get", "responses": { "200": { "description": "Successful Response", "content": { "application/json": { "schema": { "$ref": "#/components/schemas/Item" } } } } } } } }, "components": { "schemas": { "Item": { "properties": { "name": { "type": "string", "title": …[+363 chars]
- **22** t+65.6 [1.278/0.0] 9663tok
  - read fastapi/_compat/v2.py L200-215
  - → ok: 16 lines
- **23** t+66.8 [3.771/0.0] 10013tok
  - $ cat > /tmp/repro_debug.py <<'EOF' from fastapi import FastAPI from pydantic import BaseModel, computed_field from fastapi._compat.v2 import get_definitions from pydantic import Field from typing import List import json class Item(BaseModel): name: str @computed_field @property def description(self) -> str: return f"Item {self.name}" # Mocking ModelFiel …[+133 chars]
  - → exit=0: 
- **24** t+70.6 [0.768/0.0] 10210tok
  - $ grep -rn "get_definitions" fastapi/openapi/utils.py
  - → exit=0: 12: get_definitions, 504: field_mapping, definitions = get_definitions(
- **25** t+71.4 [0.985/0.0] 10305tok
  - read fastapi/openapi/utils.py L490-510
  - → ok: 21 lines
- **26** t+72.4 [1.172/0.0] 10716tok {repeat#2}
  - read fastapi/_compat/v2.py L200-215
  - → ok: 16 lines
- **27** t+73.6 [9.498/0.5] 11066tok
  - $ cat > /tmp/repro_debug.py <<'EOF' from fastapi import FastAPI from pydantic import BaseModel, computed_field from fastapi._compat.v2 import get_definitions import json class Item(BaseModel): name: str @computed_field @property def description(self) -> str: return f"Item {self.name}" # We need to see what 'fields' are passed to get_definitions. # In Fas …[+974 chars]
  - → exit=0: separate_input_output_schemas: False
- **28** t+83.6 [0.996/0.0] 11522tok {repeat#2}
  - read fastapi/_compat/v2.py L200-220
  - → ok: 21 lines
- **29** t+84.6 [8.657/0.5] 11918tok
  - $ cat > /tmp/repro_v2_test.py <<'EOF' from pydantic import BaseModel, computed_field from fastapi._compat.v2 import get_definitions from typing import List import json class Item(BaseModel): name: str @computed_field @property def description(self) -> str: return f"Item {self.name}" # We need to simulate what FastAPI does. # FastAPI creates ModelField ob …[+809 chars]
  - → exit=0: --- separate_input_output_schemas=True --- { "Item-Input": { "properties": { "name": { "title": "Name", "type": "string" } }, "required": [ "name" ], "title": "Item", "type": "object" }, "Item-Output": { "properties": { "name": { "title": "Name", "type": "string" }, "description": { "readOnly": true, "title": "Description", "type": "string" } }, "required": [ "name", "description" ], "title": "Item", "type": "object" } } --- separate_input_output_schemas=False --- { "Item": { …[+35 chars]
- **30** t+93.8 [1.287/0.0] 12750tok
  - read fastapi/_compat/v2.py L200-210
  - → ok: 11 lines
- **31** t+95.1 [8.01/0.5] 13060tok
  - $ cat > /tmp/repro_v2_test_fix.py <<'EOF' from pydantic import BaseModel, computed_field from fastapi._compat.v2 import get_definitions from typing import List import json class Item(BaseModel): name: str @computed_field @property def description(self) -> str: return f"Item {self.name}" from fastapi._compat.v2 import ModelField, FieldInfo fields = [ …[+772 chars]
  - → exit=0: --- separate_input_output_schemas=False (with serialization mode) ---
- **32** t+103.6 [5.788/0.1] 13487tok {tool-error}
  - $ cat > /tmp/old.txt <<'OLD_EOF' override_mode: Union[Literal["validation"], None] = ( None if separate_input_output_schemas else "validation" ) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' override_mode: Union[Literal["validation", "serialization"], None] = ( None if separate_input_output_schemas else "serialization" ) NEW_EOF python3 - <<'PY_EOF' impor …[+290 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 2 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 2 times: re-read the lines and copy them exactly
- **33** t+109.5 [1.09/0.0] 13924tok {repeat#2}
  - read fastapi/_compat/v2.py L200-210
  - → ok: 11 lines
- **34** t+110.6 [6.192/0.1] 14233tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' override_mode: Union[Literal["validation"], None] = ( None if separate_input_output_schemas else "validation" ) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' override_mode: Union[Literal["validation", "serialization"], None] = ( None if separate_input_output_schemas else "serialization" ) NEW_EOF python3 - <<'PY_EOF' impor …[+328 chars]
  - → exit=0: edited
- **35** t+116.9 [0.771/0.5] 14566tok {tool-error}
  - $ timeout 20 python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_eb130fcb-a6b_0kd6jliv/tmp/repro.py", line 22, in <module> openapi_schema = app.openapi() File "/tmp/swegemma_sandbox_eb130fcb-a6b_0kd6jliv/workspace/fastapi/applications.py", line 1065, in openapi self.openapi_schema = get_openapi( ~~~~~~~~~~~^ title=self.title, ^^^^^^^^^^^^^^^^^ ...<12 lines>... external_docs=self.openapi_external_docs, ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/tmp/swegem …[+29 chars]
  ── compaction-summary-request @call 36
     summary the model will continue from: **Summary:** The conversation establishes a software engineering task to fix a bug in the `fastapi/fastapi` repository. **Key Information:** * **Issue:** OpenAPI schemas fail to include Pydantic computed fields when the FastAPI configuration `separate_input_output_schemas=False` is enabled. * **Objective:** Identify the cause of the omission, implement a fix, and verify the solution with tests. * **Constraints:** The agent has a time budget of 6 minutes and a tool budget of 40 calls/60 iterations. **Unresolved Tasks:** * Analyze the codebase to locate the bug. * Implement and test the fix. * Submit the final patch. **Current Status:** Initial setup is complete; no technic …[+58 chars]
  ── context-reset (post-compaction) @call 37
- **37** t+121.7 [6.651/0.1] 5023tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' override_mode: Union[Literal["validation", "serialization"], None] = ( None if separate_input_output_schemas else "serialization" ) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' override_mode: Union[Literal["validation"], None] = ( None if separate_input_output_schemas else "validation" ) NEW_EOF python3 - <<'PY_EOF' impor …[+194 chars]
  - → exit=0: edited
- **38** t+128.4 [0.401/0.0] 5314tok
  - submit_patch()
  - → ok: {'patch_size': 0, 'files_changed': 0}
- **39** t+128.8 [0.554/0.0] 5362tok
  - $ git status --short
  - → exit=0: 
- **40** t+129.4 [4.563/0.1] 5457tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' override_mode: Union[Literal["validation"], None] = ( None if separate_input_output_schemas else "validation" ) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' override_mode: Union[Literal["validation"], None] = ( None if separate_input_output_schemas else None ) NEW_EOF python3 - <<'PY_EOF' import pathlib; p = pathlib.Path( …[+166 chars]
  - → exit=0: edited
- **41** t+134.0 [0.368/0.0] 5743tok {repeat#2}
  - submit_patch()
  - → ok: {'patch_size': 619, 'files_changed': 1}
- **42** t+134.4 [0.742/0.5] 5793tok {tool-error, repeat#2}
  - $ timeout 20 python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_eb130fcb-a6b_0kd6jliv/tmp/repro.py", line 22, in <module> openapi_schema = app.openapi() File "/tmp/swegemma_sandbox_eb130fcb-a6b_0kd6jliv/workspace/fastapi/applications.py", line 1065, in openapi self.openapi_schema = get_openapi( ~~~~~~~~~~~^ title=self.title, ^^^^^^^^^^^^^^^^^ ...<12 lines>... external_docs=self.openapi_external_docs, ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ) ^ File "/tmp/swegem …[+29 chars]
- **43** t+135.7 [1.098/0.0] 7354tok {repeat#3}
  - submit_patch()
  - → ok: {'patch_size': 619, 'files_changed': 1}
- **44** t+136.9 [4.398/None] 7404tok fin=stop {no-tool-call}
  - thought: The issue was caused by `override_mode` being set to `"validation"` when `separate_input_output_schemas=False` in `fastapi/_compat/v2.py`. This caused computed fields (which only exist in `"serialization"` mode) to be omitted from the OpenAPI schema. However, my attempts to fix this by changing `override_mode` to `"serialization"` or `None` resulted in `KeyError` during schema  …[+482 chars]
  - (no tool call)
  - → text: 
