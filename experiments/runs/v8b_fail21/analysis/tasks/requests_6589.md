# requests_6589 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail), identical-call-streak x3, undeclared-tool-call
- budget: tool calls counted 15 / emitted 17 (malformed 0) · LLM calls 18 · wall 80.8s (LLM 38.5s, tools 2.9s)
- context: max prompt 9138 tok · max completion 287 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 10 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 3
  - streak ×3 from call 7, ended by self: $ cat > /tmp/repro.py <<'EOF' from requests.utils import super_len # Test with a string containing n …[+293 chars]
- near-duplicate consecutive calls 5 · scratch scripts written before the first edit 3
- visible reasoning in 1/18 responses · agent tool results with env errors: 0 · longest action cycle: period 1 × 3
- command mix: read_file=6, write-scratch=3, run_skill_script=1, edit=1, compile=1, run-script=1, search=1, test=1, get_status=1, submit_patch=1
- files: gold ['src/requests/utils.py'] (+3/-0) · agent ['src/requests/utils.py'] (+3/-1)
  - `src/requests/utils.py`: first seen call 1, read 1, edited 10, in patch True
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
- **0** t+0.0 [2.94/0.2] 4847tok {undeclared-tool}
  - run_skill_script({"args": ["super_len"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': 'find_code: 20 source files, 15 test files (paths relative to the repo root); terms: len, super, super_len\nSource files (best first):\n1. .adk_exec_107daa8a.py (score 2.7)\n L8 def _materialize_and_run(): [ …[+1750 chars]
- **1** t+3.2 [1.277/0.0] 5644tok
  - read src/requests/utils.py L130-140
  - → ok: 11 lines
- **2** t+4.4 [1.003/0.0] 5834tok
  - read src/requests/utils.py L130-150
  - → ok: 21 lines
- **3** t+5.5 [1.06/0.0] 6140tok
  - read src/requests/utils.py L151-165
  - → ok: 15 lines
- **4** t+6.5 [1.0/0.0] 6446tok
  - read src/requests/utils.py L166-175
  - → ok: 10 lines
- **5** t+7.5 [0.939/0.0] 6657tok
  - read src/requests/utils.py L176-185
  - → ok: 10 lines
- **6** t+8.5 [0.934/0.0] 6872tok
  - read src/requests/utils.py L186-195
  - → ok: 10 lines
- **7** t+9.4 [4.521/0.3] 7057tok
  - $ cat > /tmp/repro.py <<'EOF' from requests.utils import super_len # Test with a string containing non-ASCII characters s = "hello world 😊" # len(s) is 13 (characters) # encoded as utf-8, it's 16 bytes print(f"String: {s}") print(f"len(s): {len(s)}") print(f"super_len(s): {super_len(s)}") # Test with a bytes object b = s.encode('utf-8') print(f"Bytes: {b}") print(f"len(b): {len …[+72 chars]
  - → exit=0: String: hello world 😊 len(s): 13 super_len(s): 13 Bytes: b'hello world \xf0\x9f\x98\x8a' len(b): 16 super_len(b): 16
  - ⟳ identical call and result repeated 2 more time(s): calls 8–9
- **10** t+23.9 [6.555/0.1] 8014tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' def super_len(o): total_length = None current_position = 0 if hasattr(o, "__len__"): total_length = len(o) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' def super_len(o): total_length = None current_position = 0 if isinstance(o, str): total_length = len(o.encode('utf-8')) elif hasattr(o, "__len__"): t …[+345 chars]
  - → exit=0: edited
- **11** t+30.5 [0.85/0.1] 8341tok
  - $ python -m py_compile src/requests/utils.py
  - → exit=0: 
- **12** t+31.5 [0.616/0.2] 8410tok
  - $ python3 /tmp/repro.py
  - → exit=0: String: hello world 😊 len(s): 13 super_len(s): 16 Bytes: b'hello world \xf0\x9f\x98\x8a' len(b): 16 super_len(b): 16
- **13** t+32.3 [0.774/0.0] 8555tok
  - $ grep -rln "super_len" tests | head -3
  - → exit=0: tests/test_utils.py
- **14** t+33.1 [1.304/1.6] 8634tok
  - $ timeout 100 sh -c 'python /tmp/repro.py; python -m pytest tests/test_utils.py -x -q -p no:cacheprovider'
  - → exit=0: String: hello world 😊 len(s): 13 super_len(s): 16 Bytes: b'hello world \xf0\x9f\x98\x8a' len(b): 16 super_len(b): 16 ..s..................................................................... [ 33%] ........................................................................ [ 66%] .......................................................sssssssssss..... [100%] 203 passed, 12 skipped in 0.26s [stderr] [2026-09-30 22:00:48,556] WARNING in core: flasgger is not installed; serving the s …[+67 chars]
- **15** t+36.0 [0.387/0.0] 8925tok
  - get_status()
  - → ok: {'tool_calls_used': 15, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 25, 'max_tool_calls': 40, 'time_seconds_remaining': 323.6018431829998, 'max_time_minutes': 6, 'agent_elapsed_seconds': 36.39815826400081, 'max_turns': 60, 'command_timeout_seconds': 120}
- **16** t+36.4 [0.34/0.0] 9088tok
  - submit_patch()
  - → ok: {'patch_size': 439, 'files_changed': 1}
- **17** t+36.8 [4.706/None] 9138tok fin=stop {no-tool-call}
  - thought: The `super_len` function in `src/requests/utils.py` was previously returning the character length of strings instead of the encoded byte length. This could lead to incorrect `Content-Length` headers when sending requests with non-ASCII characters in the body. I have updated `super_len` to explicitly handle strings by encoding them to UTF-8 and returning the length of the result …[+374 chars]
  - (no tool call)
  - → text: 
