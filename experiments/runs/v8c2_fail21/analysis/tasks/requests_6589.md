# requests_6589 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail), identical-call-streak x5, undeclared-tool-call
- budget: tool calls counted 19 / emitted 20 (malformed 0) · LLM calls 21 · wall 85.2s (LLM 42.1s, tools 3.6s)
- context: max prompt 9042 tok · max completion 241 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 14 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 5
  - streak ×5 from call 9, ended by self: $ cat > /tmp/repro.py <<'EOF' from requests.utils import super_len s = "hello" print(f"Length of 'he …[+151 chars]
- near-duplicate consecutive calls 6 · scratch scripts written before the first edit 6
- visible reasoning in 1/21 responses · agent tool results with env errors: 0 · longest action cycle: period 1 × 5
- command mix: read_file=7, write-scratch=6, run_skill_script=1, edit=1, compile=1, run-script=1, search=1, test=1, submit_patch=1
- files: gold ['src/requests/utils.py'] (+3/-0) · agent ['src/requests/utils.py'] (+3/-1)
  - `src/requests/utils.py`: first seen call 1, read 1, edited 14, in patch True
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
- **0** t+0.0 [2.964/0.2] 4906tok {undeclared-tool}
  - run_skill_script({"args": ["super_len"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': 'Your edits so far: none\nfind_code: 19 source files, 15 test files (paths relative to the repo root); terms: len, super, super_len\nSource files (best first):\n1. src/requests/models.py (score 3.1)\n L313 c …[+1759 chars]
- **1** t+3.2 [1.272/0.0] 5690tok
  - read src/requests/utils.py L130-140
  - → ok: 11 lines
- **2** t+4.5 [1.006/0.0] 5869tok
  - read src/requests/utils.py L130-150
  - → ok: 21 lines
- **3** t+5.5 [1.063/0.0] 6161tok
  - read src/requests/utils.py L150-165
  - → ok: 16 lines
- **4** t+6.6 [1.067/0.0] 6452tok
  - read src/requests/utils.py L165-175
  - → ok: 11 lines
- **5** t+7.6 [0.956/0.0] 6658tok
  - read src/requests/utils.py L175-180
  - → ok: 6 lines
- **6** t+8.6 [0.918/0.0] 6838tok
  - read src/requests/utils.py L180-190
  - → ok: 11 lines
- **7** t+9.5 [0.947/0.0] 7053tok
  - read src/requests/utils.py L190-200
  - → ok: 11 lines
- **8** t+10.5 [3.627/0.3] 7252tok
  - $ cat > /tmp/repro.py <<'EOF' from requests.utils import super_len s = "hello" print(f"Length of 'hello': {super_len(s)}") # For ASCII, len('hello') == len('hello'.encode('utf-8')) == 5 s_unicode = "你好" # 2 characters, but 6 bytes in UTF-8 print(f"Length of '你好': {super_len(s_unicode)}") # Expected: 6 (encoded bytes) # Actual: 2 (number of characters) EOF python3 /tmp/repro.py
  - → exit=0: Length of 'hello': 5 Length of '你好': 2
- **9** t+14.4 [2.7/0.2] 7461tok
  - $ cat > /tmp/repro.py <<'EOF' from requests.utils import super_len s = "hello" print(f"Length of 'hello': {super_len(s)}") s_unicode = "你好" # 2 characters, but 6 bytes in UTF-8 print(f"Length of '你好': {super_len(s_unicode)}") EOF python3 /tmp/repro.py
  - → exit=0: Length of 'hello': 5 Length of '你好': 2
  - ⟳ identical call and result repeated 4 more time(s): calls 10–13
- **14** t+28.8 [5.499/0.1] 8286tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' if hasattr(o, "__len__"): total_length = len(o) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if isinstance(o, str): total_length = len(o.encode("utf-8")) elif hasattr(o, "__len__"): total_length = len(o) NEW_EOF python3 - <<'PY_EOF' import pathlib; p = pathlib.Path("src/requests/utils.py"); s = p.read_text() o = open( …[+209 chars]
  - → exit=0: edited
- **15** t+34.4 [0.834/0.1] 8561tok
  - $ python -m py_compile src/requests/utils.py
  - → exit=0: 
- **16** t+35.3 [0.617/0.2] 8623tok
  - $ python3 /tmp/repro.py
  - → exit=0: Length of 'hello': 5 Length of '你好': 6
- **17** t+36.1 [0.738/0.0] 8700tok
  - $ grep -rln "super_len" tests | head -3
  - → exit=0: tests/test_utils.py
- **18** t+36.9 [1.356/1.7] 8773tok
  - $ timeout 100 sh -c 'python3 /tmp/repro.py; python -m pytest tests/test_utils.py -x -q -p no:cacheprovider'
  - → exit=0: Length of 'hello': 5 Length of '你好': 6 ..s..................................................................... [ 33%] ........................................................................ [ 66%] .......................................................sssssssssss..... [100%] 203 passed, 12 skipped in 0.28s [stderr] [2026-10-01 10:10:13,349] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json.
- **19** t+39.9 [0.492/0.0] 8997tok
  - submit_patch()
  - → ok: {'patch_size': 439, 'files_changed': 1}
- **20** t+40.4 [5.281/None] 9042tok fin=stop {no-tool-call}
  - thought: The `super_len` function in `src/requests/utils.py` was counting the number of characters in a string instead of the number of encoded bytes. This could lead to incorrect `Content-Length` headers when sending requests with non-ASCII characters in the body. I have updated `super_len` to specifically check if the object is a string and, if so, calculate its length after encoding  …[+368 chars]
  - (no tool call)
  - → text: 
