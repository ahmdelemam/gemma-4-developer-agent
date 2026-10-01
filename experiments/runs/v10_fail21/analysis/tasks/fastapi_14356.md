# fastapi_14356 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, compacted x1, undeclared-tool-call
- budget: tool calls counted 20 / emitted 21 (malformed 0) · LLM calls 23 · wall 205.8s (LLM 170.3s, tools 7.9s)
- context: max prompt 14533 tok · max completion 1540 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 17 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 3 · scratch scripts written before the first edit 2
- compaction summaries built from agent history: 1/1
- thinking: 17/23 model calls carried thoughts · 6263 completion tokens on those calls
- visible reasoning in 18/22 responses · agent tool results with env errors: 0
- command mix: read_file=8, search=5, write-scratch=2, run-script=2, run_skill_script=1, edit=1, test=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+9/-2) · agent ['fastapi/dependencies/utils.py'] (+10/-2)
  - `fastapi/dependencies/utils.py`: first seen call 3, read 4, edited 17, in patch True
- hidden tests: {'passed': 41} · target tests (added by test_patch): 6 · failed target 0 · failed other 0

## Issue
```text
🐛 Fix parsing extra non-body parameter list

Currently if we declare Query or Header parameters as model with `extra="allow"` and then pass extra parameter with multiple values, only last value of such parameter will be passed to model validator:

```py
from fastapi import FastAPI, Query
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()


class Model(BaseModel):
    param: str

    model_config = {"extra": "allow"}


@app.get("/")
async def model_with_extra(data: Model = Query()):
    return data


def test_pass_extra_list():
    client = TestClient(app)
    resp = client.get(
        "/",
        params={
            "param": "123",
            "param2": ["456", "789"],  # Pass a list of values as extra parameter
        },
    )
    assert resp.status_code == 200
    assert resp.json() == {
        "param": "123",
        "param2": ["456", "789"],
    }

# AssertionError: assert
# {'param': '123', 'param2': '789'} == {'param': '123', 'param2': ['456', '789']}
```

The reason is the same as with Form parameters. See #14303
There is also a note about implementation described in #14303. It's also relevant to this PR.

**As for Cookies:**
As far as I understand the spec, you can't pass multiple Cookie parameters with the same name (only last value will be used). The only way to pass a list of values is to pass them comma-separated, but it's not currently supported by Starlette
```
## Gold patch
```diff
--- a/fastapi/dependencies/utils.py
+++ b/fastapi/dependencies/utils.py
@@ -791,9 +791,16 @@ def request_params_to_args(
         processed_keys.add(alias or field.alias)
         processed_keys.add(field.name)
 
-    for key, value in received_params.items():
+    for key in received_params.keys():
         if key not in processed_keys:
-            params_to_process[key] = value
+            if hasattr(received_params, "getlist"):
+                value = received_params.getlist(key)
+                if isinstance(value, list) and (len(value) == 1):
+                    params_to_process[key] = value[0]
+                else:
+                    params_to_process[key] = value
+            else:
+                params_to_process[key] = received_params.get(key)
 
     if single_not_embedded_field:
         field_info = first_field.field_info
```
## Hidden-test expectations (added test_patch lines that pin exact behavior)
```text
assert resp.status_code == 200
assert resp.json() == {
assert resp.status_code == 200
assert resp.json() == {
assert resp.status_code == 200
assert resp_json["param2"] == ["456", "789"]
assert resp.status_code == 200
assert resp_json["param2"] == "456"
assert resp.status_code == 200
assert resp_json["param2"] == "789"  # Cookies only keep the last value
```
## Agent patch
```diff
diff --git a/fastapi/dependencies/utils.py b/fastapi/dependencies/utils.py
index 2b2e6c5a..3a71f589 100644
--- a/fastapi/dependencies/utils.py
+++ b/fastapi/dependencies/utils.py
@@ -791,9 +791,17 @@ def request_params_to_args(
         processed_keys.add(alias or field.alias)
         processed_keys.add(field.name)
 
-    for key, value in received_params.items():
+    items = received_params.multi_items() if hasattr(received_params, "multi_items") else received_params.items()
+    for key, value in items:
         if key not in processed_keys:
-            params_to_process[key] = value
+            if key in params_to_process:
+                existing_value = params_to_process[key]
+                if isinstance(existing_value, list):
+                    existing_value.append(value)
+                else:
+                    params_to_process[key] = [existing_value, value]
+            else:
+                params_to_process[key] = value
 
     if single_not_embedded_field:
         field_info = first_field.field_info

```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [9.616/1.3] 6970tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) r …[+509 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_791c3466-359_zankry1w/tmp/repro.py", line 40, in <module> raise e File "/tmp/swegemma_sandbox_791c3466-359_zankry1w/tmp/repro.py", line 36, in <module> test_pass_extra_list() ~~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_791c3466-359_zankry1w/tmp/repro.py", line 29, in test_pass_extra_list assert resp.json() == { ^^^^^^^^^^^^^^^^ ...<2 lines>... } ^ AssertionError [exit=1] Test failed: Traceback …[+27 chars]
- **1** t+10.9 [3.502/0.1] 7756tok {tool-error}
  - $ python3 -c "from fastapi import FastAPI, Query; from fastapi.testclient import TestClient; from pydantic import BaseModel; app = FastAPI(); class Model(BaseModel): param: str; model_config = {'extra': 'allow'}; @app.get('/')\nasync def model_with_extra(data: Model = Query()): return data; client = TestClient(app); resp = client.get('/', params={'param': '123', 'param2': ['456', …[+31 chars]
  - → error: CommandError: File "<string>", line 1 from fastapi import FastAPI, Query; from fastapi.testclient import TestClient; from pydantic import BaseModel; app = FastAPI(); class Model(BaseModel): param: str; model_config = {'extra': 'allow'}; @app.get('/')\nasync def model_with_extra(data: Model = Query()): return data; client = TestClient(app); resp = client.get('/', params={'param': '123', 'param2': ['456', '789']}); print(resp.json()) ^^^^^ SyntaxError: invalid syntax [exit=1] F …[+28 chars]
- **2** t+14.5 [1.493/0.7] 8233tok {undeclared-tool}
  - run_skill_script({"args": ["\"Query\"", "\"Header\"", "\"extra\"", "\"allow\""], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 53 source files, 423 test files (paths relative to the repo root); terms: allow, extra, header, query\nSource files (best first; similar scores = equally likely, compare …[+1926 chars]
- **3** t+16.7 [1.282/0.0] 9140tok
  - $ grep -rn "solve_dependencies" fastapi/dependencies/utils.py
  - → exit=0: 565:async def solve_dependencies( 616: solved_result = await solve_dependencies(
- **4** t+18.0 [3.657/0.0] 9231tok
  - thought: The issue is that when a `Query` or `Header` parameter is declared as a Pydantic model with `extra="allow"`, and multiple values are passed for an extra parameter, only the last value is preserved. The issue mentions that the reason is the same as with `Form` parameters, and refers to #14303. I suspect the problem is in how FastAPI extracts parameters from the request and passe …[+95 chars]
  - read fastapi/dependencies/utils.py L565-650
  - → ok: 86 lines
- **5** t+21.7 [5.542/0.0] 10472tok
  - thought: I need to find where `Query` and `Header` parameters are actually extracted from the request. `solve_dependencies` seems to be a recursive function that solves dependencies. I'll search for where `dependant.call` is handled for `Param` types. Wait, if `dependant.call` is a `Param` (like `Query`), it might be handled elsewhere. Let's look for where `Param` is used in `solve_depe …[+316 chars]
  - $ grep -n "Param" fastapi/dependencies/utils.py
  - → exit=0: 27: RequiredParam, 72: QueryParams, 197: inspect.Parameter( 336:class ParamDetails: 348:) -> ParamDetails: 371: params.Param, 372: temp_pydantic_v1_params.Param, 394: } or field_info.default in {RequiredParam, may_v1.RequiredParam}, ( 402: field_info.default = RequiredParam 452: default_value = value if value is not inspect.Signature.empty else RequiredParam 454: # We might check here that `default_value is RequiredParam`, but the fact is that the same 486: isinstance(field_i …[+97 chars]
- **6** t+27.2 [2.001/0.0] 11184tok
  - thought: Let's look at the code around line 749 and 800 in `fastapi/dependencies/utils.py`.
  - read fastapi/dependencies/utils.py L740-850
  - → ok: 111 lines
- **7** t+29.3 [8.261/0.0] 12519tok
  - thought: I see `request_params_to_args`. This looks like the place where parameters are converted to arguments for the dependency call. Specifically, this part: ```python for key, value in received_params.items(): if key not in processed_keys: params_to_process[key] = value ``` If `received_params` is a `QueryParams` or `Headers` (which are likely `MultiDict` or similar), `.items()` mig …[+623 chars]
  - $ grep -n "_get_multidict_value" fastapi/dependencies/utils.py
  - → exit=0: 723:def _get_multidict_value( 788: value = _get_multidict_value(field, received_params, alias=alias) 810: value = _get_multidict_value(field, received_params) 876: value = _get_multidict_value(field, received_body)
- **8** t+37.5 [1.457/0.0] 12963tok
  - thought: Let's read `_get_multidict_value`.
  - read fastapi/dependencies/utils.py L720-740
  - → ok: 21 lines
- **9** t+39.0 [25.664/0.0] 13304tok
  - thought: `_get_multidict_value` handles sequence fields correctly by using `getlist(alias)`. However, the issue is with *extra* parameters. Extra parameters are those that are not explicitly defined in the model fields but are allowed because `extra="allow"` is set in the model config. In `request_params_to_args`: ```python for field in fields_to_extract: # ... value = _get_multidict_va …[+3065 chars]
  - $ grep -n "request_params_to_args" fastapi/dependencies/utils.py
  - → exit=0: 652: path_values, path_errors = request_params_to_args( 655: query_values, query_errors = request_params_to_args( 658: header_values, header_errors = request_params_to_args( 661: cookie_values, cookie_errors = request_params_to_args( 747:def request_params_to_args(
- **10** t+64.7 [6.127/0.0] 14533tok
  - thought: It's called for path, query, header, and cookie. For cookies, the issue says: "As for Cookies: As far as I understand the spec, you can't pass multiple Cookie parameters with the same name (only last value will be used). The only way to pass a list of values is to pass them comma-separated, but it's not currently supported by Starlette" So for cookies, `received_params` might n …[+343 chars]
  - read fastapi/dependencies/utils.py L640-670
  - → ok: 31 lines
  ── compaction-summary-request @call 11
     summary the model will continue from: The conversation focuses on debugging a bug in the `fastapi/fastapi` repository where extra non-body parameters (like `Query` or `Header`) declared as a Pydantic model with `extra="allow"` only retain the last value when multiple values are provided. **Key Information:** - **Problem:** When a `Query` or `Header` parameter is a Pydantic model allowing extra fields, passing multiple values for an extra field results in only the last value being passed to the model validator. - **Root Cause Hypothesis:** The AI agent suspects that in `fastapi/dependencies/utils.py`, specifically within the `request_params_to_args` function, the code iterates over `received_params` (which are …[+655 chars]
  ── context-reset (post-compaction) @call 12
- **12** t+87.2 [36.217/0.0] 6370tok
  - thought: `request.path_params` is a `dict`. `request.query_params` is `QueryParams` (MultiDict). `request.headers` is `Headers` (MultiDict). `request.cookies` is `Cookies` (MultiDict). So `received_params` can be a `dict` or a `MultiDict`. If I use `getattr(received_params, "multi_items", None)`, I can check if it's a `MultiDict`. Wait, there is a simpler way to handle this if it's a `M …[+4347 chars]
  - read fastapi/dependencies/utils.py L730-746
  - → ok: 17 lines
- **13** t+123.5 [2.31/0.0] 8120tok
  - thought: Wait, I read the wrong part of the file. I need to find where `request_params_to_args` is defined and where the `items()` loop is. I saw it at line 747 in the `grep` output.
  - read fastapi/dependencies/utils.py L747-770
  - → ok: 24 lines
- **14** t+125.8 [1.35/0.0] 8584tok
  - thought: I need to read further down.
  - read fastapi/dependencies/utils.py L771-810
  - → ok: 40 lines
- **15** t+127.2 [26.639/0.7] 9156tok {tool-error}
  - thought: Okay, the loop is here: ```python for key, value in received_params.items(): if key not in processed_keys: params_to_process[key] = value ``` This is at lines 802-804. I will now implement the fix. Wait, I should check if `received_params` can be `None`. The type hint is `Union[Mapping[str, Any], QueryParams, Headers]`. `Mapping` does not have `multi_items`. If `received_params …[+2371 chars]
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) r …[+509 chars]
  - → error: CommandError: Test failed: [exit=1] Test failed:
- **16** t+154.5 [8.07/0.0] 10386tok
  - thought: The repro failed as expected. Now I will apply the fix. Wait, I should make sure I'm using the correct lines. Lines 802-804: ```python for key, value in received_params.items(): if key not in processed_keys: params_to_process[key] = value ``` I will replace them with: ```python items = received_params.multi_items() if hasattr(received_params, "multi_items") else received_params …[+633 chars]
  - $ grep -n ".items():" fastapi/dependencies/utils.py
  - → exit=0: 257: for param_name, param in signature_params.items(): 794: for key, value in received_params.items():
- **17** t+162.5 [10.62/0.1] 10804tok
  - thought: Only one other `.items()` loop, and it's for `signature_params`, which is not related to request parameters. So this is the only place. Wait, I should check if `received_params` could be something that doesn't have `.items()`. The type hint is `Union[Mapping[str, Any], QueryParams, Headers]`. All of these have `.items()`. Let's apply the fix.
  - $ cat > /tmp/old.txt <<'OLD_EOF' for key, value in received_params.items(): if key not in processed_keys: params_to_process[key] = value OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' items = received_params.multi_items() if hasattr(received_params, "multi_items") else received_params.items() for key, value in items: if key not in processed_keys: …[+750 chars]
  - → exit=0: edited, compiles
- **18** t+173.2 [1.246/0.7] 11305tok
  - thought: Now let's verify the fix with the repro script.
  - $ python3 /tmp/repro.py
  - → exit=0: Test passed!
- **19** t+175.2 [1.587/4.3] 11385tok {undeclared-tool}
  - thought: The repro script passed! Now I should run the verification script to make sure I didn't break anything else.
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: fastapi/dependencies/utils.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nTest passed!\nTests: tests/test_compat.py, tests/test_tutorial/test_header_param_models/test_tuto …[+528 chars]
- **20** t+181.0 [3.659/0.0] 11731tok
  - thought: The verification script mentioned "possible missed sites". Let's check them. `fastapi/dependencies/utils.py:776` `fastapi/dependencies/utils.py:788` `fastapi/dependencies/utils.py:794` (Wait, 794 was the old line number of the loop I replaced) `fastapi/dependencies/utils.py:818` Let's check these lines.
  - read fastapi/dependencies/utils.py L770-830
  - → ok: 61 lines
- **21** t+184.7 [5.066/0.0] 12651tok
  - thought: The "missed sites" are just usages of `received_params`. Line 776: `if isinstance(received_params, Headers):` - This is just a type check. Line 788: `value = _get_multidict_value(field, received_params, alias=alias)` - This calls `_get_multidict_value`, which already handles `getlist` for sequence fields. Line 794 (now shifted): The loop I replaced. Line 818 (now shifted): `val …[+217 chars]
  - submit_patch()
  - → ok: {'patch_size': 1041, 'files_changed': 1}
- **22** t+189.8 [4.967/None] 12882tok fin=stop {no-tool-call}
  - thought: The issue was that extra parameters (those not explicitly defined in a Pydantic model but allowed via `extra="allow"`) were only capturing the last value when multiple values were provided in the request (e.g., in query parameters or headers). This happened because `request_params_to_args` in `fastapi/dependencies/utils.py` used `.items()` on `received_params`, which for Starle …[+522 chars]
  - (no tool call)
  - → text: 
