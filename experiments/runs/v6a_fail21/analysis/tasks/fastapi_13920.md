# fastapi_13920 — FAILED · wrong-fix (target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix (target tests fail), late-first-edit (call 34), no-tests-after-last-edit
- budget: tool calls counted 38 / emitted 39 (malformed 0) · LLM calls 40 · wall 86.7s (LLM 68.3s, tools 7.4s)
- context: max prompt 13531 tok · max completion 361 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 34 · edits 1/1 ok · tests run 0 (0 after last edit) · max identical streak 1
- near-duplicate consecutive calls 10 · scratch scripts written before the first edit 14
- visible reasoning in 1/40 responses · agent tool results with env errors: 0
- command mix: search=16, write-scratch=15, run-script=3, read_file=2, edit=1, compile=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+4/-0) · agent ['fastapi/dependencies/utils.py'] (+6/-0)
  - `fastapi/dependencies/utils.py`: first seen call 3, read 8, edited 34, in patch True
- hidden tests: {'failed': 1} · target tests (added by test_patch): 1 · failed target 1 · failed other 0
  - FAILED `tests/test_dependency_pep695.py::test_pep695_type_dependencies` (target)

## Issue
```text
✨ Add support for PEP695 `TypeAliasType`

This is a continuation of #11140 with the comment by @Viicos fixed by vendoring a copy of `is_typealiastype` from [`typing-inspection`](https://github.com/pydantic/typing-inspection).
```
## Gold patch
```diff
--- a/fastapi/dependencies/utils.py
+++ b/fastapi/dependencies/utils.py
@@ -66,6 +66,7 @@
 from starlette.responses import Response
 from starlette.websockets import WebSocket
 from typing_extensions import Literal, get_args, get_origin
+from typing_inspection.typing_objects import is_typealiastype
 
 multipart_not_installed_error = (
     'Form data requires "python-multipart" to be installed. \n'
@@ -370,6 +371,9 @@ def analyze_param(
     depends = None
     type_annotation: Any = Any
     use_annotation: Any = Any
+    if is_typealiastype(annotation):
+        # unpack in case PEP 695 type syntax is used
+        annotation = annotation.__value__
     if annotation is not inspect.Signature.empty:
         use_annotation = annotation
         type_annotation = annotation
```
## Hidden-test expectations (added test_patch lines that pin exact behavior)
```text
assert response.status_code == 200
assert response.text == '"value: 123"'
```
## Agent patch
```diff
diff --git a/fastapi/dependencies/utils.py b/fastapi/dependencies/utils.py
index 3037b233..790678c4 100644
--- a/fastapi/dependencies/utils.py
+++ b/fastapi/dependencies/utils.py
@@ -238,6 +238,12 @@ def get_typed_annotation(annotation: Any, globalns: dict[str, Any]) -> Any:
         annotation = evaluate_forwardref(annotation, globalns, globalns)
         if annotation is type(None):
             return None
+    try:
+        from typing import TypeAliasType
+        if isinstance(annotation, TypeAliasType):
+            return annotation.__value__
+    except ImportError:
+        pass
     return annotation
 
 

```
## Hidden-test failure excerpt
```text
________________________ test_pep695_type_dependencies _________________________
>       assert response.status_code == 200
E       assert 422 == 200
E        +  where 422 = <Response [422 Unprocessable Entity]>.status_code
tests/test_dependency_pep695.py:26: AssertionError
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [2.987/0.2] 5536tok
  - $ grep -rn "TypeAliasType" . | head -20
  - → exit=0: 
- **1** t+3.2 [0.799/0.2] 5601tok
  - $ grep -rn "is_typealiastype" . | head -20
  - → exit=0: 
- **2** t+4.2 [0.736/0.2] 5672tok
  - $ grep -rn "TypeAlias" . | head -20
  - → exit=0: 
- **3** t+5.2 [0.81/0.0] 5740tok
  - $ grep -rn "typing" fastapi/utils.py | head -20
  - → exit=0: 4:from typing import ( 26:from typing_extensions import Literal
- **4** t+6.0 [0.919/0.0] 5830tok
  - $ find fastapi -name "*.py" | xargs grep -l "typing" | head -20
  - → exit=0: fastapi/datastructures.py fastapi/applications.py fastapi/utils.py fastapi/openapi/utils.py fastapi/openapi/models.py fastapi/openapi/docs.py fastapi/security/open_id_connect_url.py fastapi/security/api_key.py fastapi/security/utils.py fastapi/security/oauth2.py fastapi/security/http.py fastapi/params.py fastapi/types.py fastapi/encoders.py fastapi/concurrency.py fastapi/param_functions.py fastapi/background.py fastapi/dependencies/utils.py fastapi/dependencies/models.py fast …[+21 chars]
- **5** t+6.9 [0.898/0.2] 6101tok
  - $ grep -rn "get_type_hints" . | head -20
  - → exit=0: 
- **6** t+8.0 [0.836/0.0] 6172tok
  - $ grep -rn "get_type_hints" fastapi/ | head -20
  - → exit=0: 
- **7** t+8.9 [0.775/0.2] 6244tok
  - $ grep -rn "get_type" . | head -20
  - → exit=0: ./fastapi/dependencies/utils.py:218:def get_typed_signature(call: Callable[..., Any]) -> inspect.Signature: ./fastapi/dependencies/utils.py:227: annotation=get_typed_annotation(param.annotation, globalns), ./fastapi/dependencies/utils.py:235:def get_typed_annotation(annotation: Any, globalns: dict[str, Any]) -> Any: ./fastapi/dependencies/utils.py:244:def get_typed_return_annotation(call: Callable[..., Any]) -> Any: ./fastapi/dependencies/utils.py:253: return get_typed_annota …[+193 chars]
- **8** t+9.9 [1.091/0.0] 6555tok
  - read fastapi/dependencies/utils.py L235-277
  - → ok: 43 lines
- **9** t+11.0 [0.971/0.2] 7103tok
  - $ grep -rn "get_typed_annotation" . | head -20
  - → exit=0: ./fastapi/dependencies/utils.py:227: annotation=get_typed_annotation(param.annotation, globalns), ./fastapi/dependencies/utils.py:235:def get_typed_annotation(annotation: Any, globalns: dict[str, Any]) -> Any: ./fastapi/dependencies/utils.py:253: return get_typed_annotation(annotation, globalns)
- **10** t+12.2 [5.525/0.9] 7271tok
  - $ cat > /tmp/repro.py <<'EOF' import inspect from typing import Any, Callable, ForwardRef, Union, Literal, Optional from fastapi.dependencies.utils import get_typed_annotation # Mocking evaluate_forwardref since it's likely imported in the real file def evaluate_forwardref(ref, globalns, localns): return ref._evaluate(globalns, localns) # PEP 695 Type Alias # In Python 3.12 …[+421 chars]
  - → exit=0: TypeAliasType not available in this Python version
- **11** t+18.5 [0.675/0.0] 7566tok
  - $ python3 --version
  - → exit=0: Python 3.13.15
- **12** t+19.2 [1.758/0.1] 7636tok
  - $ cat > /tmp/repro.py <<'EOF' try: from types import TypeAliasType print("TypeAliasType is available") except ImportError: print("TypeAliasType is NOT available") EOF python3 /tmp/repro.py
  - → exit=0: TypeAliasType is NOT available
- **13** t+21.1 [1.282/0.1] 7761tok
  - $ cat > /tmp/repro.py <<'EOF' import sys print(sys.version) EOF python3 /tmp/repro.py
  - → exit=0: 3.13.15 (main, Aug 6 2026, 11:06:22) [GCC 13.3.0]
- **14** t+22.4 [1.316/0.1] 7892tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from types import TypeAliasType print(TypeAliasType) EOF python3 /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_23b4b4fe-6bb_ksc_7c6p/tmp/repro.py", line 1, in <module> from types import TypeAliasType ImportError: cannot import name 'TypeAliasType' from 'types' (/usr/lib/python3.13/types.py) [exit=1] Traceback (most recent call last): File "/tmp/swegemma_sandbox_23b4b4fe-6bb_ksc_7c6p/tmp/repro.py", line 1, in <module> from types import TypeAliasType ImportError: cannot import name 'TypeAliasType' from 'types'  …[+30 chars]
- **15** t+23.8 [1.082/0.1] 8207tok {tool-error}
  - $ python3 -c "import types; print(dir(types))" | grep "TypeAliasType"
  - → error: CommandError: [exit=1]
- **16** t+25.0 [0.871/0.2] 8304tok {repeat#2}
  - $ grep -rn "is_typealiastype" . | head -20
  - → exit=0: 
- **17** t+26.0 [0.81/0.2] 8375tok
  - $ grep -rn "is_type" . | head -20
  - → exit=0: 
- **18** t+27.1 [0.702/0.2] 8444tok {repeat#2}
  - $ grep -rn "TypeAlias" . | head -20
  - → exit=0: 
- **19** t+28.0 [0.778/0.2] 8512tok
  - $ grep -rn "ForwardRef" . | head -20
  - → exit=0: ./fastapi/dependencies/utils.py:12: ForwardRef, ./fastapi/dependencies/utils.py:237: annotation = ForwardRef(annotation) ./tests/forward_reference_type.py:4:def forwardref_method(input: "ForwardRefModel") -> "ForwardRefModel": ./tests/forward_reference_type.py:5: return ForwardRefModel(x=input.x + 1) ./tests/forward_reference_type.py:8:class ForwardRefModel(BaseModel): [stderr] grep: ./fastapi/dependencies/__pycache__/utils.cpython-313.pyc: binary file matches
- **20** t+29.0 [1.001/0.0] 8739tok
  - read fastapi/dependencies/utils.py L1-250
  - → ok: 150 lines TRUNCATED
- **21** t+30.0 [2.031/0.1] 10273tok
  - $ cat > /tmp/repro.py <<'EOF' import types print(dir(types)) EOF python3 /tmp/repro.py
  - → exit=0: ['AsyncGeneratorType', 'BuiltinFunctionType', 'BuiltinMethodType', 'CellType', 'ClassMethodDescriptorType', 'CodeType', 'CoroutineType', 'DynamicClassAttribute', 'EllipsisType', 'FrameType', 'FunctionType', 'GeneratorType', 'GenericAlias', 'GetSetDescriptorType', 'LambdaType', 'MappingProxyType', 'MemberDescriptorType', 'MethodDescriptorType', 'MethodType', 'MethodWrapperType', 'ModuleType', 'NoneType', 'NotImplementedType', 'SimpleNamespace', 'TracebackType', 'UnionType', 'W …[+213 chars]
- **22** t+32.1 [0.973/0.2] 10568tok {repeat#3}
  - $ grep -rn "is_typealiastype" . | head -20
  - → exit=0: 
- **23** t+33.3 [1.018/0.4] 10639tok
  - $ grep -rn "is_typealiastype" /usr/lib/python3.13/ | head -20
  - → exit=0: 
- **24** t+34.7 [0.973/0.1] 10720tok
  - $ grep -rn "TypeAliasType" /usr/lib/python3.13/ | head -20
  - → exit=0: /usr/lib/python3.13/pydoc_data/topics.py:3308: return typing.TypeAliasType("ListOrSet", VALUE_OF_ListOrSet(), type_params=(T,)) /usr/lib/python3.13/typing.py:39: TypeAliasType, /usr/lib/python3.13/typing.py:159: 'TypeAliasType', [stderr] grep: /usr/lib/python3.13/pydoc_data/__pycache__/topics.cpython-313.pyc: binary file matches grep: /usr/lib/python3.13/__pycache__/typing.cpython-313.pyc: binary file matches grep: /usr/lib/python3.13/config-3.13-x86_64-linux-gnu/libpython3.1 …[+120 chars]
- **25** t+35.8 [1.455/0.1] 11070tok
  - $ cat > /tmp/repro.py <<'EOF' from typing import TypeAliasType print(TypeAliasType) EOF python3 /tmp/repro.py
  - → exit=0: <class 'typing.TypeAliasType'>
- **26** t+37.4 [2.002/0.1] 11176tok
  - $ cat > /tmp/repro.py <<'EOF' from typing import TypeAliasType Alias = TypeAliasType("Alias", int) print(f"Alias: {Alias}") print(f"Alias value: {Alias.__value__}") EOF python3 /tmp/repro.py
  - → exit=0: Alias: Alias Alias value: <class 'int'>
- **27** t+39.4 [2.322/0.5] 11314tok
  - $ cat > /tmp/repro.py <<'EOF' from typing import TypeAliasType from fastapi.dependencies.utils import get_typed_annotation Alias = TypeAliasType("Alias", int) print(f"Result of get_typed_annotation: {get_typed_annotation(Alias, {})}") EOF python3 /tmp/repro.py
  - → exit=0: Result of get_typed_annotation: Alias
- **28** t+42.3 [2.473/0.5] 11461tok
  - $ cat > /tmp/repro.py <<'EOF' from typing import TypeAliasType from fastapi.dependencies.utils import get_typed_annotation Alias = TypeAliasType("Alias", int) print(f"Result of get_typed_annotation: {get_typed_annotation(Alias, {})}") # Expected: <class 'int'> EOF python3 /tmp/repro.py
  - → exit=0: Result of get_typed_annotation: Alias
- **29** t+45.2 [2.462/0.5] 11617tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from typing import TypeAliasType from fastapi.dependencies.utils import get_typed_annotation Alias = TypeAliasType("Alias", int) result = get_typed_annotation(Alias, {}) print(f"Result: {result}") assert result is int EOF python3 /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_23b4b4fe-6bb_ksc_7c6p/tmp/repro.py", line 7, in <module> assert result is int ^^^^^^^^^^^^^ AssertionError [exit=1] Result: Alias Traceback (most recent call last): File "/tmp/swegemma_sandbox_23b4b4fe-6bb_ksc_7c6p/tmp/repro.py", line 7, in <module> assert result is int ^^^^^^^^^^^^^ AssertionError
- **30** t+48.2 [2.384/0.5] 11973tok
  - $ cat > /tmp/repro.py <<'EOF' from typing import TypeAliasType from fastapi.dependencies.utils import get_typed_annotation Alias = TypeAliasType("Alias", int) result = get_typed_annotation(Alias, {}) print(f"Result: {result}") EOF python3 /tmp/repro.py
  - → exit=0: Result: Alias
- **31** t+51.0 [1.54/0.1] 12147tok
  - $ cat > /tmp/repro.py <<'EOF' from typing import TypeAliasType print(f"TypeAliasType: {TypeAliasType}") EOF python3 /tmp/repro.py
  - → exit=0: TypeAliasType: <class 'typing.TypeAliasType'>
- **32** t+52.7 [2.083/0.1] 12299tok
  - $ cat > /tmp/repro.py <<'EOF' from typing import TypeAliasType Alias = TypeAliasType("Alias", int) print(f"Alias: {Alias}") print(f"Alias.__value__: {Alias.__value__}") EOF python3 /tmp/repro.py
  - → exit=0: Alias: Alias Alias.__value__: <class 'int'>
- **33** t+54.8 [2.016/0.1] 12474tok
  - $ cat > /tmp/repro.py <<'EOF' from typing import TypeAliasType Alias = TypeAliasType("Alias", int) print(f"isinstance(Alias, TypeAliasType): {isinstance(Alias, TypeAliasType)}") EOF python3 /tmp/repro.py
  - → exit=0: isinstance(Alias, TypeAliasType): True
- **34** t+56.9 [8.489/0.1] 12644tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' def get_typed_annotation(annotation: Any, globalns: dict[str, Any]) -> Any: if isinstance(annotation, str): annotation = ForwardRef(annotation) annotation = evaluate_forwardref(annotation, globalns, globalns) if annotation is type(None): return None return annotation OLD_EOF cat > /tmp/new.txt <<'NEW_EOF …[+823 chars]
  - → exit=0: edited
- **35** t+65.5 [0.671/0.1] 13084tok
  - $ python3 /tmp/repro.py
  - → exit=0: isinstance(Alias, TypeAliasType): True
- **36** t+66.2 [2.463/0.5] 13195tok {repeat#2}
  - $ cat > /tmp/repro.py <<'EOF' from typing import TypeAliasType from fastapi.dependencies.utils import get_typed_annotation Alias = TypeAliasType("Alias", int) result = get_typed_annotation(Alias, {}) print(f"Result: {result}") assert result is int EOF python3 /tmp/repro.py
  - → exit=0: Result: <class 'int'>
- **37** t+69.2 [0.768/0.1] 13378tok
  - $ python -m py_compile fastapi/dependencies/utils.py
  - → exit=0: 
- **38** t+70.0 [0.383/0.0] 13481tok
  - submit_patch()
  - → ok: {'patch_size': 623, 'files_changed': 1}
- **39** t+70.5 [5.214/None] 13531tok fin=stop {no-tool-call}
  - thought: The issue was that `get_typed_annotation` in `fastapi/dependencies/utils.py` did not handle PEP 695 `TypeAliasType`, which was introduced in Python 3.12. When a type alias created with this new syntax was passed, it was returned as the `TypeAliasType` object itself rather than the underlying type it aliases. I have updated `get_typed_annotation` to check if the annotation is an …[+493 chars]
  - (no tool call)
  - → text: 
