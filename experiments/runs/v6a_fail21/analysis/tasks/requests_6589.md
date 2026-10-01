# requests_6589 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail)
- budget: tool calls counted 9 / emitted 11 (malformed 0) · LLM calls 12 · wall 73.4s (LLM 30.9s, tools 2.6s)
- context: max prompt 8538 tok · max completion 260 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 6 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 0 · scratch scripts written before the first edit 2
- visible reasoning in 1/12 responses · agent tool results with env errors: 0
- command mix: read_file=2, write-scratch=2, search=1, run-script=1, edit=1, compile=1, test=1, get_status=1, submit_patch=1
- files: gold ['src/requests/utils.py'] (+3/-0) · agent ['src/requests/utils.py'] (+3/-1)
  - `src/requests/utils.py`: first seen call 0, read 1, edited 6, in patch True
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
- **0** t+0.0 [2.318/0.0] 4119tok
  - $ grep -rn "super_len" --include=*.py .
  - → exit=0: ./src/requests/utils.py:133:def super_len(o): ./src/requests/models.py:65: super_len, ./src/requests/models.py:526: length = super_len(data) ./src/requests/models.py:575: length = super_len(body) ./tests/test_utils.py:38: super_len, ./tests/test_utils.py:62: assert super_len(stream()) == 0 ./tests/test_utils.py:63: assert super_len(stream(value)) == 4 ./tests/test_utils.py:65: def test_super_len_correctly_calculates_len_of_partially_read_file(self): ./tests/test_utils.py:69:  …[+156 chars]
- **1** t+2.3 [1.103/0.0] 4954tok
  - read src/requests/utils.py L133-
  - → ok: 150 lines TRUNCATED
- **2** t+3.5 [6.493/0.3] 6666tok
  - $ cat > /tmp/repro.py <<'EOF' from requests.utils import super_len def test_super_len_str(): # ASCII string s_ascii = "hello" print(f"super_len('{s_ascii}') = {super_len(s_ascii)}, expected 5") assert super_len(s_ascii) == 5 # Non-ASCII string (UTF-8) # '🚀' is 4 bytes in UTF-8 s_utf8 = "🚀" print(f"super_len('{s_utf8}') = {super_len(s_utf8)}, expe …[+296 chars]
  - → exit=0: super_len('hello') = 5, expected 5 super_len('🚀') = 1, expected 4 Test passed!
- **3** t+10.2 [0.777/0.2] 7005tok
  - $ python /tmp/repro.py
  - → exit=0: super_len('hello') = 5, expected 5 super_len('🚀') = 1, expected 4 Test passed!
- **4** t+11.2 [5.581/0.2] 7110tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from requests.utils import super_len def test_super_len_str(): # ASCII string s_ascii = "hello" print(f"super_len('{s_ascii}') = {super_len(s_ascii)}, expected 5") assert super_len(s_ascii) == 5 # Non-ASCII string (UTF-8) # '🚀' is 4 bytes in UTF-8 s_utf8 = "🚀" actual = super_len(s_utf8) print(f"super_len('{s_utf8 …[+255 chars]
  - → error: CommandError: super_len('hello') = 5, expected 5 super_len('🚀') = 1, expected 4 Test failed: [exit=1] super_len('hello') = 5, expected 5 super_len('🚀') = 1, expected 4 Test failed:
- **5** t+17.0 [1.139/0.0] 7502tok
  - read src/requests/utils.py L133-145
  - → ok: 13 lines
- **6** t+18.1 [5.467/0.1] 7724tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' if hasattr(o, "__len__"): total_length = len(o) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if isinstance(o, str): total_length = len(o.encode('utf-8')) elif hasattr(o, "__len__"): total_length = len(o) NEW_EOF python3 - <<'PY_EOF' import pathlib; p = pathlib.Path("src/requests/utils.py"); s = p.read_text() o = open( …[+209 chars]
  - → exit=0: edited
- **7** t+23.7 [0.788/0.1] 8005tok
  - $ python -m py_compile src/requests/utils.py
  - → exit=0: 
- **8** t+24.5 [1.281/1.7] 8073tok
  - $ timeout 100 sh -c 'python /tmp/repro.py; python -m pytest tests/test_utils.py -x -q -p no:cacheprovider'
  - → exit=0: super_len('hello') = 5, expected 5 super_len('🚀') = 4, expected 4 Test passed! ..s..................................................................... [ 33%] ........................................................................ [ 66%] .......................................................sssssssssss..... [100%] 203 passed, 12 skipped in 0.26s [stderr] [2026-09-30 18:39:02,307] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping t …[+29 chars]
- **9** t+27.5 [0.404/0.0] 8325tok
  - get_status()
  - → ok: {'tool_calls_used': 9, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 31, 'max_tool_calls': 40, 'time_seconds_remaining': 332.0690899069996, 'max_time_minutes': 6, 'agent_elapsed_seconds': 27.930910857000526, 'max_turns': 60, 'command_timeout_seconds': 120}
- **10** t+27.9 [0.344/0.0] 8488tok
  - submit_patch()
  - → ok: {'patch_size': 439, 'files_changed': 1}
- **11** t+28.3 [5.156/None] 8538tok fin=stop {no-tool-call}
  - thought: The issue was that `super_len` in `src/requests/utils.py` used `len(o)` for strings, which returns the number of characters rather than the number of bytes. For non-ASCII characters, this results in an incorrect `Content-Length` header. I have updated `super_len` to explicitly check if the object is a string and, if so, return the length of its UTF-8 encoded bytes. ```python #  …[+383 chars]
  - (no tool call)
  - → text: 
