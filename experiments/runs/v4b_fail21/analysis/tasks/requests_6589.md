# requests_6589 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail)
- budget: tool calls counted 9 / emitted 11 (malformed 0) · LLM calls 12 · wall 65.6s (LLM 23.7s, tools 2.3s)
- context: max prompt 7459 tok · max completion 242 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 4 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 0 · scratch scripts written before the first edit 1
- visible reasoning in 1/12 responses · agent tool results with env errors: 0
- command mix: search=2, read_file=2, write-scratch=1, edit=1, compile=1, run-script=1, test=1, get_status=1, submit_patch=1
- files: gold ['src/requests/utils.py'] (+3/-0) · agent ['src/requests/utils.py'] (+3/-1)
  - `src/requests/utils.py`: first seen call 0, read 1, edited 4, in patch True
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
- **0** t+0.0 [2.216/0.0] 3835tok
  - $ grep -rn "super_len" src/requests | head -30
  - → exit=0: src/requests/utils.py:133:def super_len(o): src/requests/models.py:65: super_len, src/requests/models.py:526: length = super_len(data) src/requests/models.py:575: length = super_len(body)
- **1** t+2.2 [0.785/0.0] 3984tok
  - read src/requests/utils.py L133-
  - → ok: 150 lines TRUNCATED
- **2** t+3.0 [5.032/0.3] 5696tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from requests.utils import super_len s = "hello" print(f"Length of 'hello': {super_len(s)}") # For ASCII, len(s) == len(s.encode('utf-8')) s_unicode = "你好" print(f"Length of '你好': {super_len(s_unicode)}") print(f"Encoded length of '你好': {len(s_unicode.encode('utf-8'))}") assert super_len(s_unicode) == len(s_unicode.encode('utf-8')), f"Expected {le …[+85 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_6620bbb6-474_2j78rjen/tmp/repro.py", line 11, in <module> assert super_len(s_unicode) == len(s_unicode.encode('utf-8')), f"Expected {len(s_unicode.encode('utf-8'))}, got {super_len(s_unicode)}" ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ AssertionError: Expected 6, got 2 [exit=1] Length of 'hello': 5 Length of '你好': 2 Encoded length of '你好': 6 Traceback (most recent call last): File "/tmp/ …[+28 chars]
- **3** t+8.4 [1.195/0.0] 6285tok
  - read src/requests/utils.py L133-145
  - → ok: 13 lines
- **4** t+9.6 [5.345/0.1] 6507tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' if hasattr(o, "__len__"): total_length = len(o) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if isinstance(o, str): total_length = len(o.encode('utf-8')) elif hasattr(o, "__len__"): total_length = len(o) NEW_EOF python3 - <<'PY_EOF' import pathlib; p = pathlib.Path("src/requests/utils.py"); s = p.read_text() o = open( …[+209 chars]
  - → exit=0: edited
- **5** t+15.0 [0.791/0.1] 6788tok
  - $ python3 -m py_compile src/requests/utils.py
  - → exit=0: 
- **6** t+15.9 [0.585/0.2] 6857tok
  - $ python3 /tmp/repro.py
  - → exit=0: Length of 'hello': 5 Length of '你好': 6 Encoded length of '你好': 6
- **7** t+16.6 [0.783/0.0] 6969tok
  - $ grep -rln "super_len" tests | head -n 20
  - → exit=0: tests/test_utils.py
- **8** t+17.4 [0.956/1.6] 7050tok
  - $ timeout 100 python -m pytest tests/test_utils.py -x -q -p no:cacheprovider
  - → exit=0: ..s..................................................................... [ 33%] ........................................................................ [ 66%] .......................................................sssssssssss..... [100%] 203 passed, 12 skipped in 0.27s [stderr] [2026-09-28 13:48:10,330] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json.
- **9** t+19.9 [0.33/0.0] 7246tok
  - get_status()
  - → ok: {'tool_calls_used': 9, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 31, 'max_tool_calls': 40, 'time_seconds_remaining': 339.7116093760005, 'max_time_minutes': 6, 'agent_elapsed_seconds': 20.288391651999518, 'max_turns': 60, 'command_timeout_seconds': 120}
- **10** t+20.3 [0.336/0.0] 7409tok
  - submit_patch()
  - → ok: {'patch_size': 439, 'files_changed': 1}
- **11** t+20.6 [5.38/None] 7459tok fin=stop {no-tool-call}
  - thought: The `super_len` function in `src/requests/utils.py` was previously using `len(o)` for strings, which returns the number of characters rather than the number of bytes. This can lead to incorrect `Content-Length` headers when the string contains multi-byte characters (e.g., UTF-8 encoded non-ASCII characters). I have updated `super_len` to explicitly encode strings as UTF-8 and c …[+486 chars]
  - (no tool call)
  - → text: 
