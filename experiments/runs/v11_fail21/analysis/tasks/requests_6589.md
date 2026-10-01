# requests_6589 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail), undeclared-tool-call
- budget: tool calls counted 20 / emitted 21 (malformed 0) · LLM calls 22 · wall 209.0s (LLM 101.4s, tools 68.2s)
- context: max prompt 14342 tok · max completion 848 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 17 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 4 · scratch scripts written before the first edit 2
- thinking: 15/22 model calls carried thoughts · 3871 completion tokens on those calls
- visible reasoning in 15/22 responses · agent tool results with env errors: 0
- command mix: read_file=7, view=4, search=2, run-script=2, write-scratch=2, run_skill_script=1, edit=1, test=1, submit_patch=1
- files: gold ['src/requests/utils.py'] (+3/-0) · agent ['src/requests/utils.py'] (+3/-1)
  - `src/requests/utils.py`: first seen call 1, read 1, edited 17, in patch True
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
- **0** t+0.0 [3.052/0.2] 4934tok {undeclared-tool}
  - run_skill_script({"args": ["`super_len`"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 19 source files, 15 test files (paths relative to the repo root); terms: len, super, super_len\nSource files (best first; similar scores = equally likely, compare them):\ …[+1698 chars]
- **1** t+3.3 [1.211/0.0] 5711tok
  - $ sed -n '130,140p' src/requests/utils.py
  - → exit=0: return d def super_len(o): total_length = None current_position = 0 if hasattr(o, "__len__"): total_length = len(o) elif hasattr(o, "len"):
- **2** t+4.5 [0.985/0.0] 5851tok
  - read src/requests/utils.py L133-150
  - → ok: 18 lines
- **3** t+5.5 [1.065/0.0] 6135tok
  - read src/requests/utils.py L151-165
  - → ok: 15 lines
- **4** t+6.6 [0.986/0.0] 6422tok
  - read src/requests/utils.py L166-175
  - → ok: 10 lines
- **5** t+7.6 [1.024/0.0] 6625tok
  - read src/requests/utils.py L176-185
  - → ok: 10 lines
- **6** t+8.6 [0.947/0.0] 6833tok
  - read src/requests/utils.py L186-195
  - → ok: 10 lines
- **7** t+9.6 [4.165/0.0] 7012tok
  - thought: The issue is to enhance `super_len` to count encoded bytes for `str`. Currently, `super_len` does: ```python if hasattr(o, "__len__"): total_length = len(o) ``` For a string, `len(o)` returns the number of characters, not the number of bytes. For a request body, we usually need the number of bytes. If `o` is a string, we should probably encode it (e.g., to UTF-8) and then take  …[+145 chars]
  - $ grep -rn "super_len" src/requests/
  - → exit=0: src/requests/utils.py:133:def super_len(o): src/requests/models.py:65: super_len, src/requests/models.py:526: length = super_len(data) src/requests/models.py:575: length = super_len(body)
- **8** t+13.8 [1.868/0.0] 7315tok
  - thought: It's used in `src/requests/models.py`. Let's look at `src/requests/models.py` around line 526 and 575.
  - $ sed -n '520,530p' src/requests/models.py
  - → exit=0: not isinstance(data, (basestring, list, tuple, Mapping)), ] ) if is_stream: try: length = super_len(data) except (TypeError, AttributeError, UnsupportedOperation): length = None body = data
- **9** t+15.6 [1.183/0.0] 7502tok
  - thought: Wait, `basestring`? This looks like Python 2 code. Let me check the Python version of the environment.
  - $ python3 --version
  - → exit=0: Python 3.13.15
- **10** t+16.8 [3.332/0.0] 7596tok
  - thought: Okay, it's Python 3. `basestring` is not defined in Python 3. Let me check `src/requests/compat.py` to see if `basestring` is defined there. Actually, let's look at the code again. ```python not isinstance(data, (basestring, list, tuple, Mapping)), ``` If this is in `src/requests/models.py`, it must be using something imported. Let's check imports in `src/requests/models.py`.
  - $ head -n 100 src/requests/models.py
  - → exit=0: """ requests.models ~~~~~~~~~~~~~~~ This module contains the primary objects that power Requests. """ import datetime # Import encoding now, to avoid implicit import later. # Implicit import within threads may cause LookupError when standard library is in a ZIP, # such as in Embedded Python. See https://github.com/psf/requests/issues/3578. import encodings.idna # noqa: F401 from io import UnsupportedOperation from urllib3.exceptions import ( DecodeError, LocationParseError, P …[+188 chars]
- **11** t+20.2 [11.08/0.3] 8546tok
  - thought: Yes, `basestring` is imported from `.compat`. Now let's go back to `super_len` in `src/requests/utils.py`. ```python def super_len(o): total_length = None current_position = 0 if hasattr(o, "__len__"): total_length = len(o) ``` If `o` is a string, `len(o)` is the number of characters. We want the number of bytes. If we change it to: ```python if isinstance(o, str): total_length …[+711 chars]
  - $ cat > /tmp/repro.py <<'EOF' from requests.utils import super_len s = "hello world" print(f"Length of 'hello world': {super_len(s)}") s_unicode = "hello 🌍" # 'hello 🌍' has 7 characters. '🌍' is 4 bytes in UTF-8. # Total bytes: 6 + 4 = 10. print(f"Length of 'hello 🌍': {super_len(s_unicode)}") EOF python3 /tmp/repro.py
  - → exit=0: Length of 'hello world': 11 Length of 'hello 🌍': 7
- **12** t+31.6 [3.962/0.0] 9078tok
  - thought: Yes, for "hello 🌍", it returns 7 (the number of characters), but it should be 10 (the number of bytes in UTF-8). So we need to modify `super_len` to handle strings by encoding them. Wait, should we always use UTF-8? Or should we check if there's a way to know the encoding? In `super_len`, we only have the object `o`. If `o` is a string, it's likely that the user wants it encode …[+71 chars]
  - $ sed -n '500,600p' src/requests/models.py
  - → exit=0: # Nottin' on you. body = None content_type = None if not data and json is not None: # urllib3 requires a bytes-like body. Python 2's json.dumps # provides this natively, but Python 3 gives a Unicode string. content_type = "application/json" try: body = complexjson.dumps(json, allow_nan=False) except ValueError as ve: raise InvalidJSONError(ve, request=self) if not isinstance(body, bytes): body = body.encode("utf-8") is_stream = all( [ hasattr(data, "__iter__"), not isinstance …[+3045 chars]
- **13** t+35.5 [4.914/0.0] 10235tok
  - thought: In `prepare_content_length`: ```python def prepare_content_length(self, body): """Prepare Content-Length header based on request method and body""" if body is not None: length = super_len(body) if length: # If length exists, set it. Otherwise, we fallback # to Transfer-Encoding: chunked. self.headers["Content-Length"] = builtin_str(length) ``` And `body` is prepared before this …[+104 chars]
  - $ grep -n "def _encode_params" src/requests/models.py
  - → exit=0: 107: def _encode_params(data):
- **14** t+40.5 [1.298/0.0] 10471tok
  - thought: Let's read `_encode_params`.
  - read src/requests/models.py L107-130
  - → ok: 24 lines
- **15** t+41.8 [19.626/0.0] 10842tok
  - thought: Wait, if `data` is a string, `_encode_params` returns it as is: ```python if isinstance(data, (str, bytes)): return data ``` Then `prepare_content_length(body)` is called, which calls `super_len(body)`. If `body` is a string, `super_len` returns `len(body)`, which is the number of characters. This is definitely wrong for `Content-Length`. So we should modify `super_len` to enco …[+2171 chars]
  - read src/requests/compat.py
  - → ok: 79 lines
- **16** t+61.4 [13.064/0.2] 12230tok {tool-error}
  - thought: `basestring = (str, bytes)`. If I use `isinstance(o, str)`, it will only match unicode strings in Python 3. If `o` is `bytes`, it will go to `hasattr(o, "__len__")` and `len(o)` will be correct. So: ```python if isinstance(o, str): total_length = len(o.encode('utf-8')) elif hasattr(o, "__len__"): total_length = len(o) ``` This seems correct. Let's check if `super_len` is used a …[+221 chars]
  - $ cat > /tmp/repro.py <<'EOF' from requests.utils import super_len def test_super_len(): # Test ASCII string s1 = "hello world" assert super_len(s1) == 11, f"Expected 11, got {super_len(s1)}" # Test Unicode string s2 = "hello 🌍" # 'hello 🌍' is 7 chars, 10 bytes in UTF-8 assert super_len(s2) == 10, f"Expected 10, got {super_len(s2)}" # Test bytes …[+406 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_4b4418d1-4a6_0mjbqit0/tmp/repro.py", line 27, in <module> test_super_len() ~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_4b4418d1-4a6_0mjbqit0/tmp/repro.py", line 11, in test_super_len assert super_len(s2) == 10, f"Expected 10, got {super_len(s2)}" ^^^^^^^^^^^^^^^^^^^ AssertionError: Expected 10, got 7 [exit=1] Traceback (most recent call last): File "/tmp/swegemma_sandbox_4b4418d1-4a6_0mjbqit0/tmp/re …[+27 chars]
- **17** t+74.7 [14.924/0.1] 13185tok
  - thought: Reproduction successful. Now I will apply the fix to `src/requests/utils.py`. ```python def super_len(o): total_length = None current_position = 0 if hasattr(o, "__len__"): total_length = len(o) ``` I will change it to: ```python def super_len(o): total_length = None current_position = 0 if isinstance(o, str): total_length = len(o.encode('utf-8')) elif hasattr(o, "__len__"): to …[+513 chars]
  - $ cat > /tmp/old.txt <<'OLD_EOF' def super_len(o): total_length = None current_position = 0 if hasattr(o, "__len__"): total_length = len(o) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' def super_len(o): total_length = None current_position = 0 if isinstance(o, str): total_length = len(o.encode('utf-8')) elif hasattr(o, "__len__"): t …[+409 chars]
  - → exit=0: edited, compiles
- **18** t+89.7 [1.197/0.2] 13844tok
  - thought: Now I will verify the fix with the repro script.
  - $ python3 /tmp/repro.py
  - → exit=0: All tests passed!
- **19** t+91.1 [1.765/67.2] 13923tok {undeclared-tool}
  - thought: The repro script passed. Now I should run `verify.py` to make sure I didn't break anything else and to check for other occurrences.
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: src/requests/utils.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nAll tests passed!\nTests: tests/test_utils.py, tests/test_requests.py -> 1 failed, 522 passed, 13 skipped …[+463 chars]
- **20** t+160.0 [1.443/0.0] 14258tok
  - thought: The `verify.py` script says OK. One test already failed before my change, and no new failures were introduced. I'm confident with the fix.
  - submit_patch()
  - → ok: {'patch_size': 439, 'files_changed': 1}
- **21** t+161.5 [8.261/None] 14342tok fin=stop {no-tool-call}
  - thought: The patch has been submitted. I have: 1. Located the `super_len` function in `src/requests/utils.py`. 2. Identified that it was counting characters instead of bytes for strings. 3. Created a reproduction script that failed on the original code and passed on the fixed code. 4. Modified `super_len` to encode strings to UTF-8 before calculating their length. 5. Verified the fix us …[+971 chars]
  - (no tool call)
  - → text: 
