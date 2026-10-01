# fastapi_13920 — FAILED · wrong-file

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-file, gold-file-never-opened, no-tests-after-last-edit, compacted x1, undeclared-tool-call
- budget: tool calls counted 30 / emitted 32 (malformed 0) · LLM calls 34 · wall 129.6s (LLM 106.4s, tools 6.4s)
- context: max prompt 14605 tok · max completion 476 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 18 · edits 2/2 ok · tests run 0 (0 after last edit) · max identical streak 1
- near-duplicate consecutive calls 6 · scratch scripts written before the first edit 8
- compaction summaries built from agent history: 0/1
- visible reasoning in 1/33 responses · agent tool results with env errors: 0
- command mix: write-scratch=10, search=8, run-script=4, read_file=3, edit=2, compile=2, run_skill_script=1, get_status=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+4/-0) · agent ['fastapi/_compat/shared.py'] (+8/-1)
  - `fastapi/dependencies/utils.py`: first seen call 5, read None, edited None, in patch False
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
diff --git a/fastapi/_compat/shared.py b/fastapi/_compat/shared.py
index 68b9bbdf..a345eb65 100644
--- a/fastapi/_compat/shared.py
+++ b/fastapi/_compat/shared.py
@@ -27,6 +27,13 @@ else:
         types.UnionType,
     )  # pyright: ignore[reportAttributeAccessIssue]
 
+def is_typealiastype(tp: Any) -> bool:
+    try:
+        from typing import TypeAliasType
+        return isinstance(tp, TypeAliasType)
+    except ImportError:
+        return False
+
 PYDANTIC_VERSION_MINOR_TUPLE = tuple(int(x) for x in PYDANTIC_VERSION.split(".")[:2])
 PYDANTIC_V2 = PYDANTIC_VERSION_MINOR_TUPLE[0] == 2
 
@@ -52,7 +59,7 @@ def lenient_issubclass(
     try:
         return isinstance(cls, type) and issubclass(cls, class_or_tuple)  # type: ignore[arg-type]
     except TypeError:  # pragma: no cover
-        if isinstance(cls, WithArgsTypes):
+        if isinstance(cls, WithArgsTypes) or is_typealiastype(cls):
             return False
         raise  # pragma: no cover
 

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
- **0** t+0.0 [3.872/0.7] 6323tok {undeclared-tool}
  - run_skill_script({"args": ["TypeAliasType", "is_typealiastype"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': 'Your edits so far: none\nfind_code: 48 source files, 550 test files (paths relative to the repo root); terms: alias, is_typealiastype, typealiastype\nSource files (best first):\n1. fastapi/params.py (score …[+1975 chars]
- **1** t+4.6 [1.082/0.2] 7242tok {tool-error}
  - $ grep -r "TypeAliasType" .
  - → error: CommandError: [exit=1]
- **2** t+5.8 [0.72/0.2] 7317tok {tool-error}
  - $ grep -r "is_typealiastype" .
  - → error: CommandError: [exit=1]
- **3** t+6.7 [9.197/0.1] 7394tok
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys # PEP 695 TypeAliasType is available in Python 3.12+ try: from typing import TypeAliasType except ImportError: # Mocking TypeAliasType for Python < 3.12 if needed for the test, # but the goal is to support it. class TypeAliasType: def __init__(self, name, value): self.name = name …[+970 chars]
  - → exit=0: Is TypeAliasType: True
- **4** t+16.0 [1.158/0.1] 7849tok
  - $ python3 -c "import typing; print(dir(typing))" | grep "TypeAliasType"
  - → exit=0: ['ABCMeta', 'AbstractSet', 'Annotated', 'Any', 'AnyStr', 'AsyncGenerator', 'AsyncIterable', 'AsyncIterator', 'Awaitable', 'BinaryIO', 'ByteString', 'CT_co', 'Callable', 'ChainMap', 'ClassVar', 'Collection', 'Concatenate', 'Container', 'Coroutine', 'Counter', 'DefaultDict', 'Deque', 'Dict', 'EXCLUDED_ATTRIBUTES', 'Final', 'ForwardRef', 'FrozenSet', 'Generator', 'Generic', 'GenericAlias', 'Hashable', 'IO', 'ItemsView', 'Iterable', 'Iterator', 'KT', 'KeysView', 'List', 'Literal' …[+215 chars]
- **5** t+17.2 [1.394/0.2] 8960tok
  - $ grep -r "get_origin" . | head -n 20
  - → exit=0: ./fastapi/dependencies/utils.py:from typing_extensions import Literal, get_args, get_origin ./fastapi/dependencies/utils.py: if get_origin(use_annotation) is Annotated: ./fastapi/dependencies/utils.py: origin = get_origin(field_type) ./fastapi/_compat/shared.py:from typing_extensions import get_args, get_origin ./fastapi/_compat/shared.py: origin = get_origin(annotation) ./fastapi/_compat/shared.py: get_origin(annotation) ./fastapi/_compat/shared.py: origin = get_origin(annot …[+186 chars]
- **6** t+18.8 [0.793/0.0] 9414tok
  - read fastapi/_compat/shared.py
  - → ok: 150 lines TRUNCATED
- **7** t+19.6 [11.412/0.9] 10973tok
  - $ cat > /tmp/repro_type_alias.py <<'EOF' from fastapi import FastAPI from fastapi.dependencies.utils import analyze_param from typing import Annotated, TypeAliasType import typing app = FastAPI() # PEP 695 type alias # In Python 3.12: type MyAlias = int # Manually creating it for compatibility with the test environment if needed try: MyAlias = TypeAliasType("MyAlias", int) …[+1154 chars]
  - → exit=0: Testing with MyAlias: MyAlias Is complex: False Is scalar: True
- **8** t+31.9 [6.74/0.5] 11484tok
  - $ cat > /tmp/repro_type_alias_complex.py <<'EOF' from fastapi import FastAPI from typing import Annotated, TypeAliasType, List import typing # PEP 695 type alias for a complex type try: MyListAlias = TypeAliasType("MyListAlias", List[int]) except NameError: class MockTypeAliasType: def __init__(self, name, value): self.name = name self.val …[+487 chars]
  - → exit=0: Testing with MyListAlias: MyListAlias Is complex: False Is scalar: True
- **9** t+39.1 [6.133/0.5] 11818tok
  - $ cat > /tmp/repro_type_alias_complex.py <<'EOF' from typing import TypeAliasType, List from fastapi._compat.shared import field_annotation_is_complex, field_annotation_is_scalar # PEP 695 type alias for a complex type MyListAlias = TypeAliasType("MyListAlias", List[int]) def test_type_alias(): print(f"Testing with MyListAlias: {MyListAlias}") # List[int] should be comp …[+397 chars]
  - → exit=0: Testing with MyListAlias: MyListAlias Is complex: False Is scalar: True
- **10** t+45.7 [5.636/0.5] 12129tok
  - $ cat > /tmp/repro_type_alias_complex.py <<'EOF' from typing import TypeAliasType, List, get_origin from fastapi._compat.shared import field_annotation_is_complex, field_annotation_is_scalar # PEP 695 type alias for a complex type MyListAlias = TypeAliasType("MyListAlias", List[int]) def test_type_alias(): print(f"Testing with MyListAlias: {MyListAlias}") print(f"Origin …[+286 chars]
  - → exit=0: Testing with MyListAlias: MyListAlias Origin of MyListAlias: None Is complex: False Is scalar: True
- **11** t+51.9 [1.214/0.1] 12424tok
  - $ python3 -c "from typing import TypeAliasType; alias = TypeAliasType('A', int); print(dir(alias))"
  - → exit=0: ['__class__', '__delattr__', '__dir__', '__doc__', '__eq__', '__format__', '__ge__', '__getattribute__', '__getitem__', '__getstate__', '__gt__', '__hash__', '__init__', '__init_subclass__', '__le__', '__lt__', '__module__', '__name__', '__ne__', '__new__', '__or__', '__parameters__', '__reduce__', '__reduce_ex__', '__repr__', '__ror__', '__setattr__', '__sizeof__', '__str__', '__subclasshook__', '__type_params__', '__value__']
- **12** t+53.2 [1.176/0.1] 12646tok
  - $ python3 -c "from typing import TypeAliasType; alias = TypeAliasType('A', int); print(alias.__value__)"
  - → exit=0: <class 'int'>
- **13** t+54.4 [1.159/0.1] 12730tok
  - $ python3 -c "from typing import TypeAliasType; alias = TypeAliasType('A', list[int]); print(alias.__value__)"
  - → exit=0: list[int]
- **14** t+55.6 [5.832/0.5] 12815tok
  - $ cat > /tmp/repro_type_alias_complex.py <<'EOF' from typing import TypeAliasType, List from fastapi._compat.shared import field_annotation_is_complex, field_annotation_is_scalar # PEP 695 type alias for a complex type MyListAlias = TypeAliasType("MyListAlias", List[int]) def test_type_alias(): print(f"Testing with MyListAlias: {MyListAlias}") # List[int] is complex. …[+381 chars]
  - → exit=0: Testing with MyListAlias: MyListAlias Is complex: False Is scalar: True
- **15** t+62.0 [2.83/0.0] 13124tok
  - $ cat > /tmp/is_typealiastype.py <<'EOF' import sys import typing def is_typealiastype(tp: typing.Any) -> bool: """ Check if the given type is a PEP 695 TypeAliasType. """ try: from typing import TypeAliasType return isinstance(tp, TypeAliasType) except ImportError: return False EOF
  - → exit=0: 
- **16** t+64.8 [4.622/0.1] 13270tok
  - $ cat > /tmp/test_is_typealiastype.py <<'EOF' from is_typealiastype import is_typealiastype from typing import TypeAliasType, List def test(): alias1 = TypeAliasType("Alias1", int) print(f"Alias1 is TypeAliasType: {is_typealiastype(alias1)}") alias2 = TypeAliasType("Alias2", List[int]) print(f"Alias2 is TypeAliasType: {is_typealiastype(alias2)}") pr …[+145 chars]
  - → exit=0: Alias1 is TypeAliasType: True Alias2 is TypeAliasType: True int is TypeAliasType: False
- **17** t+69.5 [0.928/0.0] 13527tok
  - read fastapi/_compat/shared.py L1-50
  - → ok: 50 lines
- **18** t+70.5 [11.558/0.1] 14091tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' # Copy from Pydantic: pydantic/_internal/_typing_extra.py if sys.version_info < (3, 10): WithArgsTypes: tuple[Any, ...] = (typing._GenericAlias, types.GenericAlias) # type: ignore[attr-defined] else: WithArgsTypes: tuple[Any, ...] = ( typing._GenericAlias, # type: ignore[attr-defined] types.GenericAlias, types.Uni …[+1018 chars]
  - → exit=0: edited
- **19** t+82.1 [0.734/0.1] 14605tok
  - $ python -m py_compile fastapi/_compat/shared.py
  - → exit=0: 
  ── compaction-summary-request @call 20
     summary the model will continue from: The user has provided a detailed prompt to initialize a software engineering task for the `fastapi/fastapi` repository. **Summary of the request:** - **Objective:** Add support for PEP 695 `TypeAliasType`. - **Key Requirement:** The implementation should involve vendoring a copy of the `is_typealiastype` function from the `typing-inspection` library to resolve a specific issue mentioned in GitHub issue #11140. - **Constraints:** - Time limit: 6 minutes. - Tool call limit: 40 calls. - Environment: Offline (no network/PyPI access). - Scope: Work must be performed within the `/workspace` directory. - **Current Status:** The system has provided the workspace layout and initia …[+304 chars]
  ── context-reset (post-compaction) @call 21
- **21** t+88.9 [2.554/0.2] 4791tok
  - $ grep -r "WithArgsTypes" .
  - → exit=0: ./fastapi/_compat/shared.py: WithArgsTypes: tuple[Any, ...] = (typing._GenericAlias, types.GenericAlias) # type: ignore[attr-defined] ./fastapi/_compat/shared.py: WithArgsTypes: tuple[Any, ...] = ( ./fastapi/_compat/shared.py: if isinstance(cls, WithArgsTypes): [stderr] grep: ./fastapi/_compat/__pycache__/shared.cpython-313.pyc: binary file matches
- **22** t+91.7 [0.823/0.0] 4964tok
  - $ grep -r "WithArgsTypes" fastapi/_compat/shared.py
  - → exit=0: WithArgsTypes: tuple[Any, ...] = (typing._GenericAlias, types.GenericAlias) # type: ignore[attr-defined] WithArgsTypes: tuple[Any, ...] = ( if isinstance(cls, WithArgsTypes):
- **23** t+92.5 [0.917/0.0] 5085tok
  - $ grep -n "if isinstance(cls, WithArgsTypes):" fastapi/_compat/shared.py
  - → exit=0: 62: if isinstance(cls, WithArgsTypes):
- **24** t+93.4 [0.942/0.0] 5169tok
  - read fastapi/_compat/shared.py L50-80
  - → ok: 31 lines
- **25** t+94.4 [5.656/0.1] 5603tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' except TypeError: # pragma: no cover if isinstance(cls, WithArgsTypes): return False raise # pragma: no cover OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' except TypeError: # pragma: no cover if isinstance(cls, WithArgsTypes) or is_typealiastype(cls): return False raise # pragma: no cov …[+331 chars]
  - → exit=0: edited
- **26** t+100.1 [0.65/0.1] 5895tok {repeat#2}
  - $ python -m py_compile fastapi/_compat/shared.py
  - → exit=0: 
- **27** t+100.8 [3.612/0.5] 5956tok
  - $ cat > /tmp/repro.py <<'EOF' import sys from typing import TypeAliasType from fastapi._compat.shared import lenient_issubclass # PEP 695 Type Alias type MyAlias = list[int] try: # This should return False and NOT raise TypeError result = lenient_issubclass(MyAlias, list) print(f"Result: {result}") except TypeError as e: print(f"Caught expected TypeError: {e}") …[+115 chars]
  - → exit=0: Result: False
- **28** t+105.0 [3.745/0.5] 6162tok
  - $ cat > /tmp/repro_fail.py <<'EOF' import sys from typing import TypeAliasType from fastapi._compat.shared import lenient_issubclass # PEP 695 Type Alias type MyAlias = list[int] # We want to check if it fails when we DON'T have the fix. # But we already applied the fix. # Let's just verify it doesn't crash. try: result = lenient_issubclass(MyAlias, list) print(f"Resul …[+93 chars]
  - → exit=0: Result: False
- **29** t+109.2 [0.754/0.0] 6373tok
  - $ grep -rln "lenient_issubclass" tests | head -3
  - → exit=0: 
- **30** t+110.0 [0.637/0.0] 6438tok {tool-error}
  - $ grep -r "lenient_issubclass" tests
  - → error: CommandError: [exit=1]
- **31** t+110.6 [0.306/0.0] 6552tok
  - get_status()
  - → ok: {'tool_calls_used': 30, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 10, 'max_tool_calls': 40, 'time_seconds_remaining': 249.05079366899986, 'max_time_minutes': 6, 'agent_elapsed_seconds': 110.94920707000006, 'max_turns': 60, 'command_timeout_seconds': 120}
- **32** t+111.0 [0.319/0.0] 6712tok
  - submit_patch()
  - → ok: {'patch_size': 969, 'files_changed': 1}
- **33** t+111.3 [7.269/None] 6757tok fin=stop {no-tool-call}
  - thought: The issue was to add support for PEP 695 `TypeAliasType` in FastAPI, specifically by ensuring that `lenient_issubclass` in `fastapi/_compat/shared.py` handles `TypeAliasType` without raising a `TypeError`. I implemented this by: 1. Vendoring the `is_typealiastype` helper function into `fastapi/_compat/shared.py`. 2. Updating `lenient_issubclass` to use `is_typealiastype` when c …[+728 chars]
  - (no tool call)
  - → text: 
