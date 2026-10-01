# requests_6589 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail), compacted x1, undeclared-tool-call
- budget: tool calls counted 15 / emitted 16 (malformed 0) · LLM calls 18 · wall 218.4s (LLM 131.0s, tools 36.8s)
- context: max prompt 15185 tok · max completion 1453 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 12 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 2 · scratch scripts written before the first edit 1
- compaction summaries built from agent history: 1/1
- thinking: 17/18 model calls carried thoughts · 5366 completion tokens on those calls
- visible reasoning in 17/17 responses · agent tool results with env errors: 0
- command mix: view=6, read_file=2, search=2, run_skill_script=1, write-scratch=1, edit=1, run-script=1, test=1, submit_patch=1
- files: gold ['src/requests/utils.py'] (+3/-0) · agent ['src/requests/utils.py'] (+3/-1)
  - `src/requests/utils.py`: first seen call 1, read 1, edited 12, in patch True
- hidden tests: {'failed': 1, 'passed': 321, 'skipped': 1} · target tests (added by test_patch): 4 · failed target 0 · failed other 1
  - FAILED `tests/test_requests.py::TestPreparingURLs::test_redirecting_to_bad_url[http://localhost:-1-InvalidURL]`

## Issue
```text
Enhance `super_len` to count encoded bytes for str

This is a possible fix for issue #6586.

I am not at all confident that this is an appropriate change for Requests. All of the unit tests pass locally for me (specifically `make ci`).
```
## Gold patch
```diff
--- a/src/requests/utils.py
+++ b/src/requests/utils.py
@@ -134,6 +134,9 @@ def super_len(o):
     total_length = None
     current_position = 0
 
+    if isinstance(o, str):
+        o = o.encode("utf-8")
+
     if hasattr(o, "__len__"):
         total_length = len(o)
 
```
## Hidden-test expectations (added test_patch lines that pin exact behavior)
```text
assert p.headers["Content-Length"] == length
assert p.headers["Content-Length"] == length
```
## Agent patch
```diff
diff --git a/src/requests/utils.py b/src/requests/utils.py
index c3b123ea..f5b97b6d 100644
--- a/src/requests/utils.py
+++ b/src/requests/utils.py
@@ -134,7 +134,9 @@ def super_len(o):
     total_length = None
     current_position = 0
 
-    if hasattr(o, "__len__"):
+    if isinstance(o, str):
+        total_length = len(o.encode('utf-8'))
+    elif hasattr(o, "__len__"):
         total_length = len(o)
 
     elif hasattr(o, "len"):

```
## Hidden-test failure excerpt
```text
>       with pytest.raises(exception):
E       Failed: DID NOT RAISE <class 'requests.exceptions.InvalidURL'>
tests/test_requests.py:2724: Failed
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [4.093/0.2] 4895tok {undeclared-tool}
  - thought: The user wants to enhance `super_len` to count encoded bytes for `str`. I need to find where `super_len` is defined and how it's currently implemented. Phase 1: Locate `super_len`.
  - run_skill_script({"args": ["\"super_len\""], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 19 source files, 15 test files (paths relative to the repo root); terms: len, super, super_len\nSource files (best first; similar scores = equally likely, compare them):\ …[+1698 chars]
- **1** t+4.3 [2.027/0.0] 5727tok
  - thought: `super_len` is defined in `src/requests/utils.py` at line 133. Let's examine the implementation of `super_len`.
  - $ sed -n '133,140p' src/requests/utils.py
  - → exit=0: def super_len(o): total_length = None current_position = 0 if hasattr(o, "__len__"): total_length = len(o) elif hasattr(o, "len"):
- **2** t+6.4 [1.004/0.0] 5901tok
  - thought: I need to see the whole function.
  - read src/requests/utils.py L133-
  - → ok: 150 lines TRUNCATED
- **3** t+7.4 [9.253/0.0] 7548tok
  - thought: The current implementation of `super_len` is: ```python def super_len(o): total_length = None current_position = 0 if hasattr(o, "__len__"): total_length = len(o) elif hasattr(o, "len"): total_length = o.len # ... (rest of the function handles files and file-like objects) ``` If `o` is a `str`, `hasattr(o, "__len__")` is true, and `len(o)` returns the number of characters, not  …[+768 chars]
  - $ grep -rn "super_len" src/requests/
  - → exit=0: src/requests/utils.py:133:def super_len(o): src/requests/models.py:65: super_len, src/requests/models.py:526: length = super_len(data) src/requests/models.py:575: length = super_len(body)
- **4** t+16.6 [1.896/0.0] 8047tok
  - thought: It's used in `src/requests/models.py`. Let's look at `src/requests/models.py` around line 526 and 575.
  - $ sed -n '520,530p' src/requests/models.py
  - → exit=0: not isinstance(data, (basestring, list, tuple, Mapping)), ] ) if is_stream: try: length = super_len(data) except (TypeError, AttributeError, UnsupportedOperation): length = None body = data
- **5** t+18.6 [1.604/0.0] 8234tok
  - thought: Wait, line 526 is inside `if is_stream:`. Let's see line 575.
  - $ sed -n '570,580p' src/requests/models.py
  - → exit=0: self.body = body def prepare_content_length(self, body): """Prepare Content-Length header based on request method and body""" if body is not None: length = super_len(body) if length: # If length exists, set it. Otherwise, we fallback # to Transfer-Encoding: chunked. self.headers["Content-Length"] = builtin_str(length) elif (
- **6** t+20.2 [10.51/0.0] 8448tok
  - thought: In `prepare_content_length`, `super_len(body)` is called. If `body` is a `str`, `super_len` currently returns the number of characters. If I change `super_len` to encode `str` to bytes, it should work. But what encoding should I use? In Python 3, `str` is unicode. `bytes` is bytes. If `o` is a `str`, I should probably encode it to UTF-8. Let's check if `requests` has a default  …[+961 chars]
  - read src/requests/compat.py
  - → ok: 79 lines
- **7** t+30.7 [9.191/0.0] 9454tok
  - thought: In `src/requests/compat.py`: ```python builtin_str = str str = str bytes = bytes basestring = (str, bytes) ``` So `basestring` is a tuple of `(str, bytes)`. If `o` is a `str`, we want to encode it. If it's `bytes`, `len(o)` is already correct. So in `super_len`: ```python def super_len(o): total_length = None current_position = 0 if isinstance(o, str): total_length = len(o.enco …[+580 chars]
  - $ head -n 50 src/requests/utils.py
  - → exit=0: """ requests.utils ~~~~~~~~~~~~~~ This module provides utility functions that are used within Requests that are also useful for external consumption. """ import codecs import contextlib import io import os import re import socket import struct import sys import tempfile import warnings import zipfile from collections import OrderedDict from urllib3.util import make_headers, parse_url from . import certs from .__version__ import __version__ # to_native_string is unused here, b …[+192 chars]
- **8** t+39.9 [16.036/0.3] 10191tok
  - thought: Yes, `str` is imported from `.compat`. ```python from .compat import ( proxy_bypass, proxy_bypass_environment, quote, str, unquote, urlparse, urlunparse, ) ``` And in `compat.py`: ```python builtin_str = str str = str bytes = bytes basestring = (str, bytes) ``` So if I use `isinstance(o, str)`, it will be `True` for `str` objects. Wait, if `o` is a `str` (unicode in Py3), `len( …[+1117 chars]
  - $ cat > /tmp/repro.py <<'EOF' from requests.utils import super_len # Test with bytes b = b"hello" print(f"Bytes 'hello': expected {len(b)}, got {super_len(b)}") # Test with str (ASCII) s_ascii = "hello" print(f"Str 'hello': expected {len(s_ascii.encode('utf-8')),} got {super_len(s_ascii)}") # Test with str (Non-ASCII) s_unicode = "你好" print(f"Str '你好': expected {len(s_unicode. …[+74 chars]
  - → exit=0: Bytes 'hello': expected 5, got 5 Str 'hello': expected (5,) got 5 Str '你好': expected (6,) got 2
- **9** t+56.2 [27.576/0.0] 10958tok
  - thought: Confirmed. For "你好", `super_len` returns 2 (number of characters), but it should return 6 (number of bytes in UTF-8). Now I will modify `super_len` in `src/requests/utils.py`. I should check if `o` is a `str` and encode it. ```python def super_len(o): total_length = None current_position = 0 if isinstance(o, str): total_length = len(o.encode('utf-8')) elif hasattr(o, "__len__") …[+3002 chars]
  - $ grep -rn "unicode" src/requests/
  - → exit=0: src/requests/utils.py:233: # used for Python 3.2, which doesn't support unicode literals. src/requests/utils.py:559:def stream_decode_response_unicode(iterator, r): src/requests/utils.py:586:def get_unicode_from_response(r): src/requests/utils.py:587: """Returns the requested content back in unicode. src/requests/utils.py:589: :param r: Response object to get unicode content from. src/requests/utils.py:594: 2. fall back and replace all unicode characters src/requests/utils.py …[+188 chars]
- **10** t+83.8 [3.157/0.0] 12895tok
  - thought: It seems they still use the word "unicode" in comments and function names. If I look at `src/requests/_internal_utils.py`: ```python def unicode_is_ascii(u_string): """Determine if unicode string only contains ASCII characters. ``` Let's see how `unicode_is_ascii` is implemented.
  - $ sed -n '38,45p' src/requests/_internal_utils.py
  - → exit=0: def unicode_is_ascii(u_string): """Determine if unicode string only contains ASCII characters. :param str u_string: unicode string to check. Must be unicode and not Python 2 `str`. :rtype: bool """ assert isinstance(u_string, str)
- **11** t+87.0 [4.042/0.0] 13126tok
  - thought: It asserts `isinstance(u_string, str)`. Since `_internal_utils.py` probably doesn't import `str` from `compat.py` (let's check), it uses the builtin `str`. In Py3, `str` is unicode. In Py2, `str` is bytes. So `unicode_is_ascii` in Py2 would assert that `u_string` is bytes, which contradicts the docstring "Must be unicode and not Python 2 `str`". Wait, let's check imports in `sr …[+31 chars]
  - $ head -n 30 src/requests/_internal_utils.py
  - → exit=0: """ requests._internal_utils ~~~~~~~~~~~~~~ Provides utility functions that are consumed internally by Requests which depend on extremely few external helpers (such as compat) """ import re from .compat import builtin_str _VALID_HEADER_NAME_RE_BYTE = re.compile(rb"^[^:\s][^:\r\n]*$") _VALID_HEADER_NAME_RE_STR = re.compile(r"^[^:\s][^:\r\n]*$") _VALID_HEADER_VALUE_RE_BYTE = re.compile(rb"^\S[^\r\n]*$|^$") _VALID_HEADER_VALUE_RE_STR = re.compile(r"^\S[^\r\n]*$|^$") _HEADER_VALI …[+206 chars]
- **12** t+91.1 [34.294/0.1] 13692tok
  - thought: It doesn't import `str` from `compat.py`, so it uses the builtin `str`. Anyway, for the purpose of `super_len`, if I'm in Py3, `isinstance(o, str)` is exactly what I want to detect unicode strings. If the codebase is primarily Py3 now, then `isinstance(o, str)` is correct. Let's check `src/requests/utils.py` again. It imports `str` from `.compat`. ```python from .compat import  …[+2930 chars]
  - $ cat > /tmp/old.txt <<'OLD_EOF' if hasattr(o, "__len__"): total_length = len(o) elif hasattr(o, "len"): OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if isinstance(o, str): total_length = len(o.encode('utf-8')) elif hasattr(o, "__len__"): total_length = len(o) elif hasattr(o, "len"): NEW_EOF python3 - <<'PY_EOF' import pathlib, py_compile; …[+331 chars]
  - → exit=0: edited, compiles
- **13** t+125.4 [1.229/0.2] 15185tok
  - thought: Now I will verify the fix with the repro script.
  - $ python3 /tmp/repro.py
  - → exit=0: Bytes 'hello': expected 5, got 5 Str 'hello': expected (5,) got 5 Str '你好': expected (6,) got 6
  ── compaction-summary-request @call 14
     summary the model will continue from: The conversation details an AI agent's attempt to resolve an issue in the `psf/requests` repository where the `super_len` utility function incorrectly counts the number of characters instead of the number of encoded bytes when the input is a string (`str`). **Key Information & Analysis:** - **Location:** The `super_len` function is defined in `src/requests/utils.py` and is used in `src/requests/models.py` (specifically within `prepare_content_length`) to determine the `Content-Length` of the request body. - **Problem:** For `str` inputs in Python 3, `len(o)` returns the character count. For HTTP `Content-Length`, the count must be in bytes. - **Reproduction:** The agent c …[+811 chars]
  ── context-reset (post-compaction) @call 15
- **15** t+137.9 [3.92/36.0] 6001tok {undeclared-tool}
  - thought: The repro script passed! Now I will run the verification script to make sure I didn't break anything.
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': "Changed files: src/requests/utils.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nBytes 'hello': expected 5, got 5\nStr 'hello': expected (5,) got 5\nStr '你好': expected (6,) got 6\nTests: …[+375 chars]
- **16** t+177.8 [0.812/0.0] 6312tok
  - thought: The verification script returned OK. I'm ready to submit.
  - submit_patch()
  - → ok: {'patch_size': 439, 'files_changed': 1}
- **17** t+178.6 [0.32/None] 6375tok fin=stop {no-tool-call}
  - thought: The patch has been submitted.
  - (no tool call)
  - → text: 
