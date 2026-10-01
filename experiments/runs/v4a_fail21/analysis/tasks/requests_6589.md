# requests_6589 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail)
- budget: tool calls counted 11 / emitted 13 (malformed 0) · LLM calls 14 · wall 72.7s (LLM 30.5s, tools 2.6s)
- context: max prompt 9417 tok · max completion 237 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 7 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 0 · scratch scripts written before the first edit 3
- visible reasoning in 1/14 responses · agent tool results with env errors: 0
- command mix: write-scratch=3, search=2, read_file=2, edit=1, compile=1, run-script=1, test=1, get_status=1, submit_patch=1
- files: gold ['src/requests/utils.py'] (+3/-0) · agent ['src/requests/utils.py'] (+3/-1)
  - `src/requests/utils.py`: first seen call 0, read 1, edited 7, in patch True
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
- **0** t+0.0 [2.273/0.0] 3835tok
  - $ grep -rn "super_len" src/requests | head -20
  - → exit=0: src/requests/utils.py:133:def super_len(o): src/requests/models.py:65: super_len, src/requests/models.py:526: length = super_len(data) src/requests/models.py:575: length = super_len(body)
- **1** t+2.3 [0.783/0.0] 3984tok
  - read src/requests/utils.py L133-
  - → ok: 150 lines TRUNCATED
- **2** t+3.1 [4.131/0.3] 5696tok
  - $ cat > /tmp/repro.py <<'EOF' from requests.utils import super_len s = "hello" print(f"Length of 'hello': {super_len(s)}") s_unicode = "你好" print(f"Length of '你好' (chars): {len(s_unicode)}") print(f"Length of '你好' (super_len): {super_len(s_unicode)}") print(f"Length of '你好' (encoded bytes): {len(s_unicode.encode('utf-8'))}") EOF python3 /tmp/repro.py
  - → exit=0: Length of 'hello': 5 Length of '你好' (chars): 2 Length of '你好' (super_len): 2 Length of '你好' (encoded bytes): 6
- **3** t+7.5 [4.028/0.2] 5967tok
  - $ cat > /tmp/repro_2.py <<'EOF' from requests.utils import super_len # Test with bytes b = b"hello" print(f"Length of b'hello': {super_len(b)}") # Test with string (ASCII) s = "hello" print(f"Length of 'hello': {super_len(s)}") # Test with string (Unicode) s_unicode = "你好" print(f"Length of '你好' (super_len): {super_len(s_unicode)}") print(f"Expected encoded bytes: {len(s_unico …[+51 chars]
  - → exit=0: Length of b'hello': 5 Length of 'hello': 5 Length of '你好' (super_len): 2 Expected encoded bytes: 6
- **4** t+11.7 [0.868/0.0] 6236tok
  - $ grep -r "super_len" tests | head -20
  - → exit=0: tests/test_utils.py: super_len, tests/test_utils.py: assert super_len(stream()) == 0 tests/test_utils.py: assert super_len(stream(value)) == 4 tests/test_utils.py: def test_super_len_correctly_calculates_len_of_partially_read_file(self): tests/test_utils.py: assert super_len(s) == 0 tests/test_utils.py: def test_super_len_handles_files_raising_weird_errors_in_tell(self, error): tests/test_utils.py: assert super_len(BoomFile()) == 0 tests/test_utils.py: def test_super_len_tell …[+160 chars]
- **5** t+12.6 [0.778/0.0] 6790tok
  - read tests/test_utils.py
  - → ok: 150 lines TRUNCATED
- **6** t+13.4 [3.86/0.2] 8348tok
  - $ cat > /tmp/repro_3.py <<'EOF' from requests.utils import super_len # Test with string (ASCII) s = "Test" print(f"Length of 'Test': {super_len(s)}") # Expected 4 # Test with string (Unicode) s_unicode = "你好" print(f"Length of '你好' (super_len): {super_len(s_unicode)}") # Expected 6 (encoded bytes) EOF python3 /tmp/repro_3.py
  - → exit=0: Length of 'Test': 4 Length of '你好' (super_len): 2
- **7** t+17.4 [5.365/0.1] 8558tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' if hasattr(o, "__len__"): total_length = len(o) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if isinstance(o, str): total_length = len(o.encode('utf-8')) elif hasattr(o, "__len__"): total_length = len(o) NEW_EOF python3 - <<'PY_EOF' import pathlib; p = pathlib.Path("src/requests/utils.py"); s = p.read_text() o = open( …[+209 chars]
  - → exit=0: edited
- **8** t+22.9 [0.721/0.1] 8839tok
  - $ python3 -m py_compile src/requests/utils.py
  - → exit=0: 
- **9** t+23.7 [0.639/0.2] 8908tok
  - $ python3 /tmp/repro_3.py
  - → exit=0: Length of 'Test': 4 Length of '你好' (super_len): 6
- **10** t+24.5 [0.997/1.5] 9007tok
  - $ timeout 100 python -m pytest tests/test_utils.py -x -q -p no:cacheprovider
  - → exit=0: ..s..................................................................... [ 33%] ........................................................................ [ 66%] .......................................................sssssssssss..... [100%] 203 passed, 12 skipped in 0.26s [stderr] [2026-09-28 13:02:51,964] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json.
- **11** t+27.0 [0.351/0.0] 9203tok
  - get_status()
  - → ok: {'tool_calls_used': 11, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 29, 'max_tool_calls': 40, 'time_seconds_remaining': 332.6284941599997, 'max_time_minutes': 6, 'agent_elapsed_seconds': 27.371506733000388, 'max_turns': 60, 'command_timeout_seconds': 120}
- **12** t+27.4 [0.355/0.0] 9367tok
  - submit_patch()
  - → ok: {'patch_size': 439, 'files_changed': 1}
- **13** t+27.7 [5.4/None] 9417tok fin=stop {no-tool-call}
  - thought: The `super_len` function in `src/requests/utils.py` was previously using `len(o)` for strings, which returns the number of characters rather than the number of encoded bytes. This can lead to incorrect `Content-Length` headers when the string contains non-ASCII characters. I have modified `super_len` to explicitly check if the object is a string and, if so, return the length of …[+455 chars]
  - (no tool call)
  - → text: 
