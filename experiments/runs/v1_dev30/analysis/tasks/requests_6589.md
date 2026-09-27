# requests_6589 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail)
- budget: tool calls counted 9 / emitted 11 (malformed 0) · LLM calls 12 · wall 61.0s (LLM 19.9s, tools 2.1s)
- context: max prompt 6278 tok · max completion 211 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 5 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- visible reasoning in 1/12 responses · agent tool results with env errors: 0
- command mix: read_file=3, search=2, write-scratch=1, edit_file=1, compile=1, test=1, get_status=1, submit_patch=1
- files: gold ['src/requests/utils.py'] (+3/-0) · agent ['src/requests/utils.py'] (+3/-1)
  - `src/requests/utils.py`: first seen call 0, read 1, edited 5, in patch True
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
- **0** t+0.0 [2.068/0.0] 3566tok
  - $ grep -rn "super_len" src/requests | head -20
  - → exit=0: src/requests/utils.py:133:def super_len(o): src/requests/models.py:65: super_len, src/requests/models.py:526: length = super_len(data) src/requests/models.py:575: length = super_len(body)
- **1** t+2.1 [0.942/0.0] 3715tok
  - read src/requests/utils.py L130-145
  - → ok: 16 lines
- **2** t+3.0 [0.977/0.0] 3945tok
  - read src/requests/utils.py L130-160
  - → ok: 31 lines
- **3** t+4.0 [3.429/0.2] 4364tok
  - $ cat > /tmp/repro.py <<'EOF' from requests.utils import super_len s = "hello" print(f"Length of 'hello': {super_len(s)}") s_unicode = "你好" print(f"Length of '你好' (chars): {len(s_unicode)}") print(f"Length of '你好' (super_len): {super_len(s_unicode)}") print(f"Length of '你好' (encoded bytes): {len(s_unicode.encode('utf-8'))}") EOF python /tmp/repro.py
  - → exit=0: Length of 'hello': 5 Length of '你好' (chars): 2 Length of '你好' (super_len): 2 Length of '你好' (encoded bytes): 6
- **4** t+7.7 [1.014/0.0] 4634tok
  - read src/requests/utils.py L130-180
  - → ok: 51 lines
- **5** t+8.7 [3.553/0.0] 5283tok
  - edit src/requests/utils.py old=6L/128c new=8L/203c
  - → ok: occurrences=1 strategy=exact
- **6** t+12.3 [0.97/0.3] 5636tok
  - $ python -m py_compile src/requests/utils.py && python /tmp/repro.py
  - → exit=0: Length of 'hello': 5 Length of '你好' (chars): 2 Length of '你好' (super_len): 6 Length of '你好' (encoded bytes): 6
- **7** t+13.5 [0.704/0.0] 5791tok
  - $ grep -rln "super_len" tests | head -5
  - → exit=0: tests/test_utils.py
- **8** t+14.2 [0.936/1.6] 5869tok
  - $ timeout 100 python -m pytest tests/test_utils.py -x -q -p no:cacheprovider
  - → exit=0: ..s..................................................................... [ 33%] ........................................................................ [ 66%] .......................................................sssssssssss..... [100%] 203 passed, 12 skipped in 0.27s [stderr] [2026-09-27 11:37:01,879] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json.
- **9** t+16.7 [0.321/0.0] 6065tok
  - get_status()
  - → ok: {'tool_calls_used': 9, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 31, 'max_tool_calls': 40, 'time_seconds_remaining': 342.9570335950002, 'max_time_minutes': 6, 'agent_elapsed_seconds': 17.042967235000106, 'max_turns': 60, 'command_timeout_seconds': 120}
- **10** t+17.0 [0.324/0.0] 6228tok
  - submit_patch()
  - → ok: {'patch_size': 439, 'files_changed': 1}
- **11** t+17.4 [4.614/None] 6278tok fin=stop {no-tool-call}
  - thought: The `super_len` function in `src/requests/utils.py` was previously using `len(o)` for strings, which returns the number of characters rather than the number of encoded bytes. This can lead to incorrect `Content-Length` headers when sending requests with non-ASCII characters in the body. I have updated `super_len` to explicitly check if the object is a string and, if so, return  …[+355 chars]
  - (no tool call)
  - → text: 
