# requests_6589 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail), undeclared-tool-call
- budget: tool calls counted 14 / emitted 15 (malformed 0) · LLM calls 16 · wall 76.8s (LLM 34.2s, tools 2.9s)
- context: max prompt 8694 tok · max completion 282 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 11 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 6 · scratch scripts written before the first edit 3
- visible reasoning in 1/16 responses · agent tool results with env errors: 0
- command mix: read_file=6, write-scratch=3, run_skill_script=1, view=1, edit=1, run-script=1, test=1, submit_patch=1
- files: gold ['src/requests/utils.py'] (+3/-0) · agent ['src/requests/utils.py'] (+3/-1)
  - `src/requests/utils.py`: first seen call 1, read 1, edited 11, in patch True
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
index c3b123ea..509fc340 100644
--- a/src/requests/utils.py
+++ b/src/requests/utils.py
@@ -134,7 +134,9 @@ def super_len(o):
     total_length = None
     current_position = 0
 
-    if hasattr(o, "__len__"):
+    if isinstance(o, str):
+        total_length = len(o.encode("utf-8"))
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
- **0** t+0.0 [3.086/0.2] 4918tok {undeclared-tool}
  - run_skill_script({"args": ["`super_len`"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 19 source files, 15 test files (paths relative to the repo root); terms: len, super, super_len\nSource files (best first; similar scores = equally likely, compare them):\ …[+1698 chars]
- **1** t+3.3 [1.216/0.0] 5691tok
  - $ sed -n '130,140p' src/requests/utils.py
  - → exit=0: return d def super_len(o): total_length = None current_position = 0 if hasattr(o, "__len__"): total_length = len(o) elif hasattr(o, "len"):
- **2** t+4.5 [0.991/0.0] 5831tok
  - read src/requests/utils.py L133-150
  - → ok: 18 lines
- **3** t+5.5 [1.054/0.0] 6115tok
  - read src/requests/utils.py L151-165
  - → ok: 15 lines
- **4** t+6.6 [1.063/0.0] 6402tok
  - read src/requests/utils.py L166-175
  - → ok: 10 lines
- **5** t+7.7 [1.022/0.0] 6605tok
  - read src/requests/utils.py L176-185
  - → ok: 10 lines
- **6** t+8.7 [0.956/0.0] 6813tok
  - read src/requests/utils.py L186-195
  - → ok: 10 lines
- **7** t+9.7 [0.922/0.0] 6992tok
  - read src/requests/utils.py L196-200
  - → ok: 5 lines
- **8** t+10.6 [3.17/0.3] 7155tok
  - $ cat > /tmp/repro.py <<'EOF' from src.requests.utils import super_len s = "hello" print(f"len('hello'): {len(s)}, super_len('hello'): {super_len(s)}") s_unicode = "你好" # 2 chars, but 6 bytes in UTF-8 print(f"len('你好'): {len(s_unicode)}, super_len('你好'): {super_len(s_unicode)}") EOF python3 /tmp/repro.py
  - → exit=0: len('hello'): 5, super_len('hello'): 5 len('你好'): 2, super_len('你好'): 2
- **9** t+14.1 [3.611/0.2] 7360tok
  - $ cat > /tmp/repro.py <<'EOF' from src.requests.utils import super_len s = "hello" print(f"len('hello'): {len(s)}, super_len('hello'): {super_len(s)}") s_unicode = "你好" # 2 chars, but 6 bytes in UTF-8 print(f"len('你好'): {len(s_unicode)}, super_len('你好'): {super_len(s_unicode)}") # Expected super_len('你好') to be 6 if it counts encoded bytes EOF python3 /tmp/repro.py
  - → exit=0: len('hello'): 5, super_len('hello'): 5 len('你好'): 2, super_len('你好'): 2
- **10** t+17.9 [3.469/0.2] 7583tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from src.requests.utils import super_len s_unicode = "你好" # In UTF-8, '你好' is 6 bytes. # len('你好') is 2. # super_len('你好') currently returns 2. print(f"super_len('你好'): {super_len(s_unicode)}") assert super_len(s_unicode) == 6, f"Expected 6, got {super_len(s_unicode)}" EOF python3 /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_266e2b18-362_s6a22gn8/tmp/repro.py", line 8, in <module> assert super_len(s_unicode) == 6, f"Expected 6, got {super_len(s_unicode)}" ^^^^^^^^^^^^^^^^^^^^^^^^^ AssertionError: Expected 6, got 2 [exit=1] super_len('你好'): 2 Traceback (most recent call last): File "/tmp/swegemma_sandbox_266e2b18-362_s6a22gn8/tmp/repro.py", line 8, in <module> assert super_len(s_unicode) == 6, f"Expected 6, got {super_len …[+26 chars]
- **11** t+21.5 [6.515/0.1] 8017tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' if hasattr(o, "__len__"): total_length = len(o) elif hasattr(o, "len"): OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if isinstance(o, str): total_length = len(o.encode("utf-8")) elif hasattr(o, "__len__"): total_length = len(o) elif hasattr(o, "len"): NEW_EOF python3 - <<'PY_EOF' import pathlib, py_compile; …[+331 chars]
  - → exit=0: edited, compiles
- **12** t+28.1 [0.746/0.2] 8335tok
  - $ python3 /tmp/repro.py
  - → exit=0: super_len('你好'): 6
- **13** t+29.1 [1.082/1.7] 8403tok {undeclared-tool}
  - run_skill_script({"args": ["src/requests/utils.py"], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': "Changed files: src/requests/utils.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nsuper_len('你好'): 6\nTests: src/requests/utils.py -> no tests ran in 0.01s\n[2026-10-01 13:40:17,930] WARN …[+243 chars]
- **14** t+31.9 [0.438/0.0] 8649tok
  - submit_patch()
  - → ok: {'patch_size': 439, 'files_changed': 1}
- **15** t+32.4 [4.82/None] 8694tok fin=stop {no-tool-call}
  - thought: The `super_len` function in `src/requests/utils.py` was previously using `len()` for strings, which returns the number of characters rather than the number of encoded bytes. This is problematic for non-ASCII characters (e.g., UTF-8 encoded characters) where one character can be multiple bytes. I have updated `super_len` to explicitly encode strings as UTF-8 and count the result …[+329 chars]
  - (no tool call)
  - → text: 
