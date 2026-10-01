# fastapi_14356 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, late-first-edit (call 27), compacted x1, undeclared-tool-call
- budget: tool calls counted 29 / emitted 30 (malformed 0) · LLM calls 32 · wall 160.6s (LLM 125.6s, tools 9.4s)
- context: max prompt 14580 tok · max completion 841 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 27 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 5 · scratch scripts written before the first edit 1
- compaction summaries built from agent history: 1/1
- thinking: 25/32 model calls carried thoughts · 4382 completion tokens on those calls
- visible reasoning in 25/31 responses · agent tool results with env errors: 0
- command mix: search=10, run-script=8, view=7, write-scratch=1, run_skill_script=1, edit=1, test=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+9/-2) · agent ['fastapi/dependencies/utils.py'] (+8/-1)
  - `fastapi/dependencies/utils.py`: first seen call 3, read 3, edited 27, in patch True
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
index 2b2e6c5a..be4b8c8c 100644
--- a/fastapi/dependencies/utils.py
+++ b/fastapi/dependencies/utils.py
@@ -793,7 +793,14 @@ def request_params_to_args(
 
     for key, value in received_params.items():
         if key not in processed_keys:
-            params_to_process[key] = value
+            if isinstance(received_params, (ImmutableMultiDict, Headers)):
+                param_values = received_params.getlist(key)
+                if len(param_values) == 1:
+                    params_to_process[key] = value
+                else:
+                    params_to_process[key] = param_values
+            else:
+                params_to_process[key] = value
 
     if single_not_embedded_field:
         field_info = first_field.field_info

```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [9.695/1.3] 7009tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI, Query from fastapi.testclient import TestClient from pydantic import BaseModel app = FastAPI() class Model(BaseModel): param: str model_config = {"extra": "allow"} @app.get("/") async def model_with_extra(data: Model = Query()): return data def test_pass_extra_list(): client = TestClient(app) r …[+509 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_8ad27c99-b96_yj0fhwoj/tmp/repro.py", line 40, in <module> raise e File "/tmp/swegemma_sandbox_8ad27c99-b96_yj0fhwoj/tmp/repro.py", line 36, in <module> test_pass_extra_list() ~~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_8ad27c99-b96_yj0fhwoj/tmp/repro.py", line 29, in test_pass_extra_list assert resp.json() == { ^^^^^^^^^^^^^^^^ ...<2 lines>... } ^ AssertionError [exit=1] Test failed: Traceback …[+27 chars]
- **1** t+11.0 [3.492/0.1] 7789tok {tool-error}
  - $ python3 -c "from fastapi.testclient import TestClient; from fastapi import FastAPI, Query; from pydantic import BaseModel; app = FastAPI(); class Model(BaseModel): param: str; model_config = {'extra': 'allow'}; @app.get('/')\nasync def model_with_extra(data: Model = Query()): return data; client = TestClient(app); resp = client.get('/', params={'param': '123', 'param2': ['456', …[+31 chars]
  - → error: CommandError: File "<string>", line 1 from fastapi.testclient import TestClient; from fastapi import FastAPI, Query; from pydantic import BaseModel; app = FastAPI(); class Model(BaseModel): param: str; model_config = {'extra': 'allow'}; @app.get('/')\nasync def model_with_extra(data: Model = Query()): return data; client = TestClient(app); resp = client.get('/', params={'param': '123', 'param2': ['456', '789']}); print(resp.json()) ^^^^^ SyntaxError: invalid syntax [exit=1] F …[+28 chars]
- **2** t+14.6 [1.562/0.7] 8266tok {undeclared-tool}
  - run_skill_script({"args": ["\"Query\"", "\"Header\"", "\"extra\"", "\"allow\"", "\"parsing\""], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 53 source files, 423 test files (paths relative to the repo root); terms: allow, extra, header, parsing, query\nSource files (best first; similar scores = equally likely, …[+1840 chars]
- **3** t+16.9 [1.381/0.0] 9152tok
  - $ sed -n '560,650p' fastapi/dependencies/utils.py
  - → exit=0: background_tasks: Optional[StarletteBackgroundTasks] response: Response dependency_cache: Dict[DependencyCacheKey, Any] async def solve_dependencies( *, request: Union[Request, WebSocket], dependant: Dependant, body: Optional[Union[Dict[str, Any], FormData]] = None, background_tasks: Optional[StarletteBackgroundTasks] = None, response: Optional[Response] = None, dependency_overrides_provider: Optional[Any] = None, dependency_cache: Optional[Dict[DependencyCacheKey, Any]] = No …[+164 chars]
- **4** t+18.3 [1.448/0.0] 10270tok
  - $ grep -rn "solve_dependencies" fastapi/dependencies/utils.py
  - → exit=0: 565:async def solve_dependencies( 616: solved_result = await solve_dependencies(
- **5** t+19.7 [0.976/0.0] 10361tok
  - $ grep -rn "solve_dependencies" fastapi/dependencies/utils.py | head -n 20
  - → exit=0: 565:async def solve_dependencies( 616: solved_result = await solve_dependencies(
- **6** t+20.7 [4.343/0.0] 10459tok {tool-error}
  - thought: Okay, the issue is that when a `Query` or `Header` parameter is a Pydantic model with `extra="allow"`, and multiple values are passed for an extra parameter, only the last value is kept. This is similar to an issue with `Form` parameters. I need to find where `Query` and `Header` parameters are parsed and passed to the model. The `solve_dependencies` function in `fastapi/depend …[+248 chars]
  - $ grep -rn "get_query_params" fastapi/
  - → error: CommandError: [exit=1]
- **7** t+25.1 [1.073/0.0] 10700tok
  - thought: Maybe "query_params" or "header".
  - $ grep -rn "request.query_params" fastapi/
  - → exit=0: fastapi/security/api_key.py:142: api_key = request.query_params.get(self.model.name) fastapi/dependencies/utils.py:656: dependant.query_params, request.query_params
- **8** t+26.2 [2.076/0.0] 10840tok
  - thought: In `fastapi/dependencies/utils.py:656`, there is a call with `dependant.query_params, request.query_params`. Let's see what's around there.
  - $ sed -n '650,700p' fastapi/dependencies/utils.py
  - → exit=0: if sub_dependant.cache_key not in dependency_cache: dependency_cache[sub_dependant.cache_key] = solved path_values, path_errors = request_params_to_args( dependant.path_params, request.path_params ) query_values, query_errors = request_params_to_args( dependant.query_params, request.query_params ) header_values, header_errors = request_params_to_args( dependant.header_params, request.headers ) cookie_values, cookie_errors = request_params_to_args( dependant.cookie_params, req …[+123 chars]
- **9** t+28.3 [1.691/0.0] 11553tok
  - thought: It uses `request_params_to_args`. Let's find where that is defined.
  - $ grep -rn "def request_params_to_args" fastapi/
  - → exit=0: fastapi/dependencies/utils.py:747:def request_params_to_args(
- **10** t+30.0 [1.609/0.0] 11666tok
  - thought: Let's examine `request_params_to_args` in `fastapi/dependencies/utils.py`.
  - $ sed -n '747,850p' fastapi/dependencies/utils.py
  - → exit=0: def request_params_to_args( fields: Sequence[ModelField], received_params: Union[Mapping[str, Any], QueryParams, Headers], ) -> Tuple[Dict[str, Any], List[Any]]: values: Dict[str, Any] = {} errors: List[Dict[str, Any]] = [] if not fields: return values, errors first_field = fields[0] fields_to_extract = fields single_not_embedded_field = False default_convert_underscores = True if len(fields) == 1 and lenient_issubclass(first_field.type_, BaseModel): fields_to_extract = get_c …[+141 chars]
- **11** t+31.6 [10.274/0.0] 12923tok
  - thought: I see the logic here: ```python for field in fields_to_extract: alias = None if isinstance(received_params, Headers): # ... if convert_underscores: alias = ( field.alias if field.alias != field.name else field.name.replace("_", "-") ) value = _get_multidict_value(field, received_params, alias=alias) if value is not None: params_to_process[field.name] = value processed_keys.add( …[+795 chars]
  - $ grep -rn "def _get_multidict_value" fastapi/dependencies/utils.py
  - → exit=0: 723:def _get_multidict_value(
- **12** t+41.9 [1.357/0.0] 13382tok
  - thought: Let's see `_get_multidict_value`.
  - $ sed -n '723,745p' fastapi/dependencies/utils.py
  - → exit=0: def _get_multidict_value( field: ModelField, values: Mapping[str, Any], alias: Union[str, None] = None ) -> Any: alias = alias or field.alias if is_sequence_field(field) and isinstance(values, (ImmutableMultiDict, Headers)): value = values.getlist(alias) else: value = values.get(alias, None) if ( value is None or ( isinstance(field.field_info, (params.Form, temp_pydantic_v1_params.Form)) and isinstance(value, str) # For type checks and value == "" ) or (is_sequence_field(fiel …[+71 chars]
- **13** t+43.3 [19.856/0.0] 13698tok
  - thought: `_get_multidict_value` handles the case where the field is a sequence field by calling `getlist`. But for the extra parameters, it's doing this: ```python for key, value in received_params.items(): if key not in processed_keys: params_to_process[key] = value ``` If `received_params` is a `QueryParams` or `Headers`, `received_params.items()` only returns the last value for each  …[+2325 chars]
  - $ head -n 100 fastapi/dependencies/utils.py | grep "ImmutableMultiDict"
  - → exit=0: ImmutableMultiDict,
- **14** t+63.1 [2.578/0.5] 14580tok
  - thought: It's imported. Let's verify if `QueryParams` is an `ImmutableMultiDict`. I'll run a small script.
  - $ python3 -c "from starlette.datastructures import QueryParams; from fastapi.dependencies.utils import ImmutableMultiDict; q = QueryParams({'a': '1', 'b': '2'}); print(isinstance(q, ImmutableMultiDict))"
  - → exit=0: True
  ── compaction-summary-request @call 15
     summary the model will continue from: The conversation focuses on fixing a bug in `fastapi/fastapi` where `Query` or `Header` parameters declared as Pydantic models with `extra="allow"` only capture the last value when multiple values are passed for an extra parameter. **Key Findings:** * **Root Cause:** The agent identified that in `fastapi/dependencies/utils.py`, the `request_params_to_args` function iterates over `received_params.items()`. Since `received_params` (such as `request.query_params` or `Headers`) are multidicts, `.items()` only yields the last value for any given key, causing extra parameters with multiple values to lose data. * **Proposed Logic:** The agent suggested using the `.getlist()` met …[+369 chars]
  ── context-reset (post-compaction) @call 16
- **16** t+80.6 [11.432/0.1] 5434tok {tool-error}
  - thought: Yes, it is. So the proposed fix is: ```python for key, value in received_params.items(): if key not in processed_keys: if isinstance(received_params, (ImmutableMultiDict, Headers)): values_list = received_params.getlist(key) if len(values_list) > 1: params_to_process[key] = values_list else: params_to_process[key] = value else: params_to_process[key] = value ``` Wait, if `len(v …[+621 chars]
  - $ python3 -c "from starlette.forms import FormData; from fastapi.dependencies.utils import ImmutableMultiDict; f = FormData(); print(isinstance(f, ImmutableMultiMultiDict))" 2>/dev/null || python3 -c "from starlette.forms import FormData; from fastapi.dependencies.utils import ImmutableMultiDict; f = FormData(); print(isinstance(f, ImmutableMultiDict))"
  - → error: CommandError: Traceback (most recent call last): File "<string>", line 1, in <module> from starlette.forms import FormData; from fastapi.dependencies.utils import ImmutableMultiDict; f = FormData(); print(isinstance(f, ImmutableMultiDict)) ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ModuleNotFoundError: No module named 'starlette.forms' [exit=1] Traceback (most recent call last): File "<string>", line 1, in <module> from starlette.forms import FormData; from fastapi.dependencies.uti …[+28 chars]
- **17** t+92.1 [2.82/0.0] 6092tok
  - thought: Ah, `starlette.forms` might not be the right place. Let me check where `FormData` is from. Actually, I can just check what `received_params` is when it's a form. In `fastapi/dependencies/utils.py`, `request_params_to_args` is used. Let's see where `request_params_to_args` is called.
  - $ grep -rn "request_params_to_args" fastapi/
  - → exit=0: fastapi/dependencies/utils.py:652: path_values, path_errors = request_params_to_args( fastapi/dependencies/utils.py:655: query_values, query_errors = request_params_to_args( fastapi/dependencies/utils.py:658: header_values, header_errors = request_params_to_args( fastapi/dependencies/utils.py:661: cookie_values, cookie_errors = request_params_to_args( fastapi/dependencies/utils.py:747:def request_params_to_args( [stderr] grep: fastapi/dependencies/__pycache__/utils.cpython-31 …[+26 chars]
- **18** t+95.0 [1.922/0.0] 6423tok
  - thought: Wait, it's only called for path, query, header, and cookie. Not for form? Let me check `fastapi/dependencies/utils.py` around line 650.
  - $ sed -n '640,670p' fastapi/dependencies/utils.py
  - → exit=0: dependant=use_sub_dependant, stack=use_astack, sub_values=solved_result.values, ) elif use_sub_dependant.is_coroutine_callable: solved = await call(**solved_result.values) else: solved = await run_in_threadpool(call, **solved_result.values) if sub_dependant.name is not None: values[sub_dependant.name] = solved if sub_dependant.cache_key not in dependency_cache: dependency_cache[sub_dependant.cache_key] = solved path_values, path_errors = request_params_to_args( dependant.path …[+70 chars]
- **19** t+96.9 [2.016/0.0] 6905tok
  - thought: Indeed, it's not called for body params here. Wait, where are form params handled? Let's search for `Form` in `fastapi/dependencies/utils.py`.
  - $ grep -rn "Form" fastapi/dependencies/utils.py | head -n 20
  - → exit=0: 69: FormData, 83: 'Form data requires "python-multipart" to be installed. \n' 88: 'Form data requires "python-multipart" to be installed. ' 495: if isinstance(field_info, (params.Form, temp_pydantic_v1_params.Form)): 569: body: Optional[Union[Dict[str, Any], FormData]] = None, 734: isinstance(field.field_info, (params.Form, temp_pydantic_v1_params.Form)) 858: # If it's a Form (or File) field, it has to be a BaseModel (or a union of BaseModels) to be top level 861: isinstance( …[+168 chars]
- **20** t+99.0 [3.675/0.0] 7434tok
  - thought: It seems form params are handled in a different function. The issue says: "The reason is the same as with Form parameters. See #14303". If I fix `request_params_to_args`, I fix it for Query and Header. Let's see if there's another function that does something similar for Form. Looking at the `grep` output, line 871 and 918 mention `received_body: FormData`. Let's look at the fu …[+27 chars]
  - $ sed -n '910,950p' fastapi/dependencies/utils.py
  - → exit=0: values[key] = param_values[0] else: values[key] = param_values return values async def request_body_to_args( body_fields: List[ModelField], received_body: Optional[Union[Dict[str, Any], FormData]], embed_body_fields: bool, ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]: values: Dict[str, Any] = {} errors: List[Dict[str, Any]] = [] assert body_fields, "request_body_to_args() should be called with fields" single_not_embedded_field = len(body_fields) == 1 and not embed_body_fi …[+134 chars]
- **21** t+102.7 [1.477/0.0] 8097tok
  - thought: And `_extract_form_body` is probably where the logic is.
  - $ grep -n "_extract_form_body" fastapi/dependencies/utils.py
  - → exit=0: 869:async def _extract_form_body( 938: body_to_process = await _extract_form_body(fields_to_extract, received_body)
- **22** t+104.1 [1.302/0.0] 8229tok
  - thought: Let's look at `_extract_form_body`.
  - $ sed -n '869,937p' fastapi/dependencies/utils.py
  - → exit=0: async def _extract_form_body( body_fields: List[ModelField], received_body: FormData, ) -> Dict[str, Any]: values = {} for field in body_fields: value = _get_multidict_value(field, received_body) field_info = field.field_info if ( isinstance(field_info, (params.File, temp_pydantic_v1_params.File)) and is_bytes_field(field) and isinstance(value, UploadFile) ): value = await value.read() elif ( is_bytes_sequence_field(field) and isinstance(field_info, (params.File, temp_pydanti …[+65 chars]
- **23** t+105.5 [12.313/0.1] 9084tok
  - thought: In `_extract_form_body`, it already does this: ```python for key in received_body.keys(): if key not in field_aliases: param_values = received_body.getlist(key) if len(param_values) == 1: values[key] = param_values[0] else: values[key] = param_values ``` This is exactly what we want for `request_params_to_args`! So let's implement this in `request_params_to_args`. ```python def …[+950 chars]
  - $ python3 -c "from starlette.datastructures import Headers; h = Headers({'a': '1', 'a': '2'}); print(h.getlist('a'))"
  - → exit=0: ['2']
- **24** t+117.9 [2.401/0.1] 9651tok {tool-error}
  - thought: Wait, `Headers({'a': '1', 'a': '2'})` only keeps the last one because it's a dict. I should use a list of tuples or something.
  - $ python3 -c "from starlette.datastructures import Headers; h = Headers([('a', '1'), ('a', '2')]); print(h.getlist('a'))"
  - → error: CommandError: Traceback (most recent call last): File "<string>", line 1, in <module> from starlette.datastructures import Headers; h = Headers([('a', '1'), ('a', '2')]); print(h.getlist('a')) ~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^ File "/tmp/swegemma_sandbox_8ad27c99-b96_yj0fhwoj/venv/lib/python3.13/site-packages/starlette/datastructures.py", line 517, in __init__ self._list = [(key.lower().encode("latin-1"), value.encode("latin-1")) for key, value in headers.items()] ^^^^^^^^^^^ …[+28 chars]
- **25** t+120.4 [4.016/0.1] 10208tok
  - thought: Ah, `Headers` in Starlette is not exactly a multidict in the same way `QueryParams` is. Wait, `_get_multidict_value` uses `isinstance(values, (ImmutableMultiDict, Headers))`. ```python if is_sequence_field(field) and isinstance(values, (ImmutableMultiDict, Headers)): value = values.getlist(alias) ``` So `Headers` MUST have `getlist`. Let's check.
  - $ python3 -c "from starlette.datastructures import Headers; h = Headers({'a': '1'}); print(hasattr(h, 'getlist'))"
  - → exit=0: True
- **26** t+124.6 [6.535/0.1] 10407tok
  - thought: Yes, it has `getlist`. Now let's apply the fix to `request_params_to_args`. ```python for key, value in received_params.items(): if key not in processed_keys: params_to_process[key] = value ``` I will replace it with: ```python for key, value in received_params.items(): if key not in processed_keys: if isinstance(received_params, (ImmutableMultiDict, Headers)): param_values = r …[+316 chars]
  - $ python3 -c "from starlette.datastructures import Headers; h = Headers({'a': '1'}); print(list(h.items()))"
  - → exit=0: [('a', '1')]
- **27** t+131.2 [8.22/0.1] 10734tok
  - thought: Yes. Let's apply the fix.
  - $ cat > /tmp/old.txt <<'OLD_EOF' for key, value in received_params.items(): if key not in processed_keys: params_to_process[key] = value OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' for key, value in received_params.items(): if key not in processed_keys: if isinstance(received_params, (ImmutableMultiDict, Headers)): param_ …[+673 chars]
  - → exit=0: edited, compiles
- **28** t+139.6 [1.245/0.6] 11129tok
  - thought: Now let's verify with the repro script.
  - $ timeout 20 python /tmp/repro.py
  - → exit=0: Test passed!
- **29** t+141.4 [1.683/5.6] 11210tok {undeclared-tool}
  - thought: The repro test passed! Now I should run the `verify.py` script to make sure I didn't break anything.
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: fastapi/dependencies/utils.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nTest passed!\nTests: tests/test_compat.py, tests/test_multipart_installation.py, tests/test_depen …[+517 chars]
- **30** t+148.8 [0.835/0.0] 11553tok
  - thought: Everything looks good. I'll submit the patch.
  - submit_patch()
  - → ok: {'patch_size': 825, 'files_changed': 1}
- **31** t+149.6 [0.263/None] 11614tok fin=stop {no-tool-call}
  - thought: Done.
  - (no tool call)
  - → text: 
