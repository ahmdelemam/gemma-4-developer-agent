# fastapi_13920 — FAILED · wrong-file

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-file, gold-file-never-opened, late-first-edit (call 28), compacted x1, undeclared-tool-call
- budget: tool calls counted 30 / emitted 31 (malformed 0) · LLM calls 33 · wall 177.2s (LLM 148.5s, tools 13.7s)
- context: max prompt 14457 tok · max completion 590 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 28 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 13 · scratch scripts written before the first edit 17
- compaction summaries built from agent history: 1/1
- visible reasoning in 2/32 responses · agent tool results with env errors: 0
- command mix: write-scratch=18, search=5, run_skill_script=2, view=2, read_file=1, edit=1, test=1, submit_patch=1
- files: gold ['fastapi/dependencies/utils.py'] (+4/-0) · agent ['fastapi/_compat/shared.py'] (+11/-0)
  - `fastapi/dependencies/utils.py`: first seen call 2, read None, edited None, in patch False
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
index 68b9bbdf..c6a31bdd 100644
--- a/fastapi/_compat/shared.py
+++ b/fastapi/_compat/shared.py
@@ -87,7 +87,18 @@ def _annotation_is_complex(annotation: Union[type[Any], None]) -> bool:
     )
 
 
+def is_typealiastype(tp: Any) -> bool:
+    try:
+        from typing import TypeAliasType
+        return isinstance(tp, TypeAliasType)
+    except ImportError:
+        return False
+
+
 def field_annotation_is_complex(annotation: Union[type[Any], None]) -> bool:
+    while is_typealiastype(annotation):
+        annotation = getattr(annotation, "__value__", annotation)
+
     origin = get_origin(annotation)
     if origin is Union or origin is UnionType:
         return any(field_annotation_is_complex(arg) for arg in get_args(annotation))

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
- **0** t+0.0 [3.958/0.8] 6335tok {undeclared-tool}
  - run_skill_script({"args": ["TypeAliasType", "is_typealiastype"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 48 source files, 550 test files (paths relative to the repo root); terms: alias, is_typealiastype, typealiastype\nNot found in any file: TypeAliasType, is_typealiastype ( …[+2040 chars]
- **1** t+4.8 [1.487/0.0] 7264tok
  - thought: <|channel>thought <channel|>
  - $ grep -rn "TypeAlias" fastapi/ || echo "NO MATCH: TypeAlias is not in the repo"
  - → exit=0: NO MATCH: TypeAlias is not in the repo
- **2** t+6.3 [0.806/0.0] 7348tok
  - $ grep -rn "typing" fastapi/ | head -n 20
  - → exit=0: fastapi/datastructures.py:2:from typing import ( fastapi/datastructures.py:39: from typing import Annotated fastapi/applications.py:3:from typing import ( fastapi/applications.py:43:from typing_extensions import deprecated fastapi/applications.py:4602: from typing import Awaitable, Callable fastapi/utils.py:4:from typing import ( fastapi/utils.py:26:from typing_extensions import Literal fastapi/openapi/utils.py:6:from typing import Any, Optional, Union, cast fastapi/openapi/u …[+203 chars]
- **3** t+7.1 [1.328/0.0] 7819tok
  - $ grep -rn "get_type_hints" fastapi/ || echo "NO MATCH: get_type_hints is not in the repo"
  - → exit=0: NO MATCH: get_type_hints is not in the repo
- **4** t+8.4 [1.041/0.0] 7912tok
  - $ grep -rn "get_args" fastapi/ || echo "NO MATCH: get_args is not in the repo"
  - → exit=0: fastapi/dependencies/utils.py:68:from typing_extensions import Literal, get_args, get_origin fastapi/dependencies/utils.py:378: annotated_args = get_args(annotation) fastapi/dependencies/utils.py:842: union_args = get_args(field_type) fastapi/_compat/shared.py:18:from typing_extensions import get_args, get_origin fastapi/_compat/shared.py:69: for arg in get_args(annotation): fastapi/_compat/shared.py:93: return any(field_annotation_is_complex(arg) for arg in get_args(annotati …[+176 chars]
- **5** t+9.5 [0.946/0.0] 8518tok
  - read fastapi/_compat/shared.py
  - → ok: 150 lines TRUNCATED
- **6** t+10.4 [6.435/0.9] 10077tok
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys from fastapi._compat.shared import field_annotation_is_complex # PEP 695 Type Alias try: # This syntax is only available in Python 3.12+ # For older versions, we can't easily create a TypeAliasType without the actual type # But we can check if it's handled if we are on 3.12 if sys.version_info >= (3, 12): …[+317 chars]
  - → exit=0: TypeAliasType: <class 'typing.TypeAliasType'> Is complex: False
- **7** t+17.7 [1.204/0.2] 10373tok
  - $ grep -rn "typing-inspection" . || echo "NO MATCH: typing-inspection is not in the repo"
  - → exit=0: ./uv.lock:2604: { name = "typing-inspection" }, ./uv.lock:3293: { name = "typing-inspection" }, ./uv.lock:3330: { name = "typing-inspection" }, ./uv.lock:3557: { name = "typing-inspection" }, ./uv.lock:3574: { name = "typing-inspection", marker = "python_full_version < '3.10'" }, ./uv.lock:3592: { name = "typing-inspection", marker = "python_full_version >= '3.10'" }, ./uv.lock:4852:name = "typing-inspection"
- **8** t+19.1 [4.538/0.5] 10627tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys from fastapi._compat.shared import field_annotation_is_complex if sys.version_info >= (3, 12): type MyAlias = list[int] print(f"TypeAliasType: {type(MyAlias)}") # A list[int] alias should be considered complex because it's a sequence print(f"Is complex: {field_annotation_is_complex(MyAlias)}") assert fiel …[+154 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_a2f06e83-982_26mhdzmn/tmp/repro.py", line 10, in <module> assert field_annotation_is_complex(MyAlias) is True ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ AssertionError [exit=1] TypeAliasType: <class 'typing.TypeAliasType'> Is complex: False Traceback (most recent call last): File "/tmp/swegemma_sandbox_a2f06e83-982_26mhdzmn/tmp/repro.py", line 10, in <module> assert field_annotation_is_complex(MyAl …[+27 chars]
- **9** t+24.2 [6.25/0.5] 11075tok
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys from fastapi._compat.shared import field_annotation_is_complex if sys.version_info >= (3, 12): # Case 1: Sequence alias type MyListAlias = list[int] print(f"MyListAlias complex: {field_annotation_is_complex(MyListAlias)}") # Case 2: Scalar alias type MyIntAlias = int print(f"MyIntAlias complex: { …[+376 chars]
  - → exit=0: MyListAlias complex: False MyIntAlias complex: False UserAlias complex: False
- **10** t+30.9 [6.907/0.5] 11388tok
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys from fastapi._compat.shared import field_annotation_is_complex if sys.version_info >= (3, 12): # Case 1: Sequence alias type MyListAlias = list[int] # We expect this to be complex because it's a list print(f"MyListAlias complex: {field_annotation_is_complex(MyListAlias)}") # Case 2: Scalar alias …[+525 chars]
  - → exit=0: MyListAlias complex: False MyIntAlias complex: False UserAlias complex: False
- **11** t+38.3 [4.637/0.1] 11740tok
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys def is_typealiastype(tp): try: from typing import TypeAliasType return isinstance(tp, TypeAliasType) except ImportError: return False if sys.version_info >= (3, 12): type MyListAlias = list[int] print(f"MyListAlias is TypeAliasType: {is_typealiastype(MyListAlias)}") type MyIn …[+163 chars]
  - → exit=0: MyListAlias is TypeAliasType: True MyIntAlias is TypeAliasType: True
- **12** t+43.0 [4.246/0.1] 11989tok
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys def is_typealiastype(tp): try: from typing import TypeAliasType return isinstance(tp, TypeAliasType) except ImportError: return False if sys.version_info >= (3, 12): type MyListAlias = list[int] # For TypeAliasType, we should probably look at its __value__ print(f"MyListAlias valu …[+124 chars]
  - → exit=0: MyListAlias value: list[int]
- **13** t+47.3 [4.826/0.1] 12211tok
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys def is_typealiastype(tp): try: from typing import TypeAliasType return isinstance(tp, TypeAliasType) except ImportError: return False if sys.version_info >= (3, 12): type MyListAlias = list[int] print(f"MyListAlias is TypeAliasType: {is_typealiastype(MyListAlias)}") # If we unwrap …[+198 chars]
  - → exit=0: MyListAlias is TypeAliasType: True Unwrapped: list[int]
- **14** t+52.2 [7.672/0.5] 12469tok
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys from fastapi._compat.shared import field_annotation_is_complex def is_typealiastype(tp): try: from typing import TypeAliasType return isinstance(tp, TypeAliasType) except ImportError: return False def field_annotation_is_complex_fixed(annotation): if is_typealiastype(annotation): …[+686 chars]
  - → exit=0: MyListAlias complex (fixed): True MyIntAlias complex (fixed): False UserAlias complex (fixed): True
- **15** t+60.4 [5.706/0.5] 12861tok
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys from fastapi._compat.shared import field_annotation_is_complex def is_typealiastype(tp): try: from typing import TypeAliasType return isinstance(tp, TypeAliasType) except ImportError: return False def field_annotation_is_complex_fixed(annotation): if is_typealiastype(annotation): …[+422 chars]
  - → exit=0: OuterAlias complex (fixed): False
- **16** t+66.6 [5.536/0.5] 13150tok
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys from fastapi._compat.shared import field_annotation_is_complex def is_typealiastype(tp): try: from typing import TypeAliasType return isinstance(tp, TypeAliasType) except ImportError: return False def field_annotation_is_complex_fixed(annotation): while is_typealiastype(annotation): …[+376 chars]
  - → exit=0: OuterAlias complex (fixed): True
- **17** t+72.6 [5.953/0.5] 13426tok
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys from fastapi._compat.shared import field_annotation_is_complex def is_typealiastype(tp): try: from typing import TypeAliasType return isinstance(tp, TypeAliasType) except ImportError: return False def field_annotation_is_complex_fixed(annotation): while is_typealiastype(annotation): …[+473 chars]
  - → exit=0: AnnotatedAlias complex (fixed): False
- **18** t+79.0 [6.954/0.5] 13726tok
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys from fastapi._compat.shared import field_annotation_is_complex def is_typealiastype(tp): try: from typing import TypeAliasType return isinstance(tp, TypeAliasType) except ImportError: return False def field_annotation_is_complex_fixed(annotation): # Handle TypeAliasType first while is …[+652 chars]
  - → exit=0: AnnotatedAlias complex (fixed): False
- **19** t+86.5 [8.238/0.5] 14066tok
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys from fastapi._compat.shared import field_annotation_is_complex def is_typealiastype(tp): try: from typing import TypeAliasType return isinstance(tp, TypeAliasType) except ImportError: return False def field_annotation_is_complex_fixed(annotation): # Unwrap TypeAliasType while is_typea …[+793 chars]
  - → exit=0: AnnotatedAlias complex (fixed): True
- **20** t+95.2 [5.638/0.5] 14457tok
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys from fastapi._compat.shared import field_annotation_is_complex def is_typealiastype(tp): try: from typing import TypeAliasType return isinstance(tp, TypeAliasType) except ImportError: return False def field_annotation_is_complex_fixed(annotation): # Unwrap TypeAliasType while is_typea …[+458 chars]
  - → exit=0: 
  ── compaction-summary-request @call 21
     summary the model will continue from: The user has provided a software engineering task for the `fastapi/fastapi` repository. **Goal:** Add support for PEP695 `TypeAliasType`. **Key Requirement:** The implementation should involve vendoring a copy of the `is_typealiastype` function from the `typing-inspection` library, as per a recommendation from a previous issue (#11140). **Constraints:** - **Time Limit:** 6 minutes. - **Resource Limits:** 40 tool calls, 60 loop iterations. - **Environment:** Offline (no PyPI/network access); source code is located in `/workspace`. No actions have been taken yet; the agent is currently initialized with the problem statement and the repository layout.
  ── context-reset (post-compaction) @call 22
- **22** t+105.8 [3.13/0.8] 4587tok {undeclared-tool}
  - run_skill_script({"args": ["\"field_annotation_is_complex\"", "\"TypeAliasType\""], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nEarlier searches in this task: TypeAliasType is_typealiastype\nfind_code: 48 source files, 550 test files (paths relative to the repo root); terms: alias, annotation, complex, field …[+2250 chars]
- **23** t+109.7 [1.202/0.0] 5568tok
  - $ sed -n '85,165p' fastapi/_compat/shared.py
  - → exit=0: or _annotation_is_sequence(annotation) or is_dataclass(annotation) ) def field_annotation_is_complex(annotation: Union[type[Any], None]) -> bool: origin = get_origin(annotation) if origin is Union or origin is UnionType: return any(field_annotation_is_complex(arg) for arg in get_args(annotation)) if origin is Annotated: return field_annotation_is_complex(get_args(annotation)[0]) return ( _annotation_is_complex(annotation) or _annotation_is_complex(origin) or hasattr(origin, " …[+129 chars]
- **24** t+110.9 [1.212/0.0] 6449tok
  - $ sed -n '1,85p' fastapi/_compat/shared.py
  - → exit=0: import sys import types import typing import warnings from collections import deque from collections.abc import Mapping, Sequence from dataclasses import is_dataclass from typing import ( Annotated, Any, Union, ) from fastapi.types import UnionType from pydantic import BaseModel from pydantic.version import VERSION as PYDANTIC_VERSION from starlette.datastructures import UploadFile from typing_extensions import get_args, get_origin # Copy from Pydantic: pydantic/_internal/_ty …[+192 chars]
- **25** t+112.1 [8.449/0.5] 7333tok
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys from fastapi._compat.shared import field_annotation_is_complex def is_typealiastype(tp): try: from typing import TypeAliasType return isinstance(tp, TypeAliasType) except ImportError: return False def field_annotation_is_complex_fixed(annotation): # Unwrap TypeAliasType while is_typea …[+840 chars]
  - → exit=0: AnnotatedAlias complex (fixed): True MyAlias complex (fixed): True
- **26** t+121.1 [6.276/0.5] 7751tok
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys from fastapi._compat.shared import field_annotation_is_complex def is_typealiastype(tp): try: from typing import TypeAliasType return isinstance(tp, TypeAliasType) except ImportError: return False def field_annotation_is_complex_fixed(annotation): # Unwrap TypeAliasType while is_typea …[+549 chars]
  - → exit=0: AnnotatedAlias complex (fixed): False MyAlias complex (fixed): True
- **27** t+127.8 [8.238/0.5] 8086tok {repeat#2}
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys from fastapi._compat.shared import field_annotation_is_complex def is_typealiastype(tp): try: from typing import TypeAliasType return isinstance(tp, TypeAliasType) except ImportError: return False def field_annotation_is_complex_fixed(annotation): # Unwrap TypeAliasType while is_typea …[+840 chars]
  - → exit=0: AnnotatedAlias complex (fixed): True MyAlias complex (fixed): True
- **28** t+136.5 [13.439/0.1] 8504tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' def field_annotation_is_complex(annotation: Union[type[Any], None]) -> bool: origin = get_origin(annotation) if origin is Union or origin is UnionType: return any(field_annotation_is_complex(arg) for arg in get_args(annotation)) if origin is Annotated: return field_annotation_is_complex(get_args(annotation)[0]) re …[+1492 chars]
  - → exit=0: edited, compiles
- **29** t+150.1 [4.218/0.5] 9130tok
  - $ cat > /tmp/repro.py <<'EOF' import typing import sys from fastapi._compat.shared import field_annotation_is_complex if sys.version_info >= (3, 12): type MyAlias = list[int] from typing import Annotated AnnotatedAlias = Annotated[MyAlias, "metadata"] print(f"AnnotatedAlias complex: {field_annotation_is_complex(AnnotatedAlias)}") print(f"MyAlias complex: {fie …[+113 chars]
  - → exit=0: AnnotatedAlias complex: True MyAlias complex: True
- **30** t+154.8 [0.911/3.6] 9350tok {undeclared-tool}
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: fastapi/_compat/shared.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nAnnotatedAlias complex: True\nMyAlias complex: True\nTests: tests/test_compat.py -> 8 passed in 0.51s …[+123 chars]
- **31** t+159.3 [0.396/0.0] 9537tok
  - submit_patch()
  - → ok: {'patch_size': 813, 'files_changed': 1}
- **32** t+159.7 [6.712/None] 9582tok fin=stop {no-tool-call}
  - thought: The issue was that PEP 695 `TypeAliasType` was not being handled in `field_annotation_is_complex`, which led to incorrect classification of complex types when they were wrapped in a type alias. I implemented the fix by: 1. Vendoring a simplified `is_typealiastype` helper function in `fastapi/_compat/shared.py`. 2. Modifying `field_annotation_is_complex` to recursively unwrap `T …[+726 chars]
  - (no tool call)
  - → text: 
