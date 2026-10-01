# requests_6589 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail)
- budget: tool calls counted 8 / emitted 10 (malformed 0) · LLM calls 11 · wall 69.5s (LLM 27.9s, tools 2.3s)
- context: max prompt 8303 tok · max completion 241 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 5 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 2
- near-duplicate consecutive calls 0 · scratch scripts written before the first edit 2
- visible reasoning in 1/11 responses · agent tool results with env errors: 0
- command mix: read_file=2, write-scratch=2, search=1, edit=1, run-script=1, test=1, get_status=1, submit_patch=1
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
- **0** t+0.0 [2.165/0.0] 4072tok
  - $ grep -rn "super_len" .
  - → exit=0: ./src/requests/utils.py:133:def super_len(o): ./src/requests/models.py:65: super_len, ./src/requests/models.py:526: length = super_len(data) ./src/requests/models.py:575: length = super_len(body) ./tests/test_utils.py:38: super_len, ./tests/test_utils.py:62: assert super_len(stream()) == 0 ./tests/test_utils.py:63: assert super_len(stream(value)) == 4 ./tests/test_utils.py:65: def test_super_len_correctly_calculates_len_of_partially_read_file(self): ./tests/test_utils.py:69:  …[+156 chars]
- **1** t+2.2 [1.096/0.0] 4902tok
  - read src/requests/utils.py L133-
  - → ok: 150 lines TRUNCATED
- **2** t+3.3 [6.007/0.3] 6614tok
  - $ cat > /tmp/repro.py <<'EOF' from requests.utils import super_len def test_super_len_str(): # ASCII string assert super_len("Hello") == 5 # Non-ASCII string (UTF-8) # '🚀' is 4 bytes in UTF-8 s = "🚀" print(f"String: {s}, len(): {len(s)}, super_len(): {super_len(s)}") # If super_len is enhanced to count bytes, it should be 4 # Currently it probably …[+245 chars]
  - → exit=0: String: 🚀, len(): 1, super_len(): 1 Test failed:
  - ⟳ identical call and result repeated 1 more time(s): calls 3–3
- **4** t+15.2 [1.085/0.0] 7226tok
  - read src/requests/utils.py L133-150
  - → ok: 18 lines
- **5** t+16.3 [5.479/0.1] 7524tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' if hasattr(o, "__len__"): total_length = len(o) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if isinstance(o, str): total_length = len(o.encode("utf-8")) elif hasattr(o, "__len__"): total_length = len(o) NEW_EOF python3 - <<'PY_EOF' import pathlib; p = pathlib.Path("src/requests/utils.py"); s = p.read_text() o = open( …[+209 chars]
  - → exit=0: edited
- **6** t+21.8 [0.697/0.2] 7805tok
  - $ python3 /tmp/repro.py
  - → exit=0: String: 🚀, len(): 1, super_len(): 4 Test passed!
- **7** t+22.7 [0.862/1.5] 7899tok
  - $ python -m pytest tests/test_utils.py -x -q -p no:cacheprovider
  - → exit=0: ..s..................................................................... [ 33%] ........................................................................ [ 66%] .......................................................sssssssssss..... [100%] 203 passed, 12 skipped in 0.26s [stderr] [2026-09-30 19:58:38,246] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json.
- **8** t+25.1 [0.34/0.0] 8090tok
  - get_status()
  - → ok: {'tool_calls_used': 8, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 32, 'max_tool_calls': 40, 'time_seconds_remaining': 334.58431407199987, 'max_time_minutes': 6, 'agent_elapsed_seconds': 25.41568680799992, 'max_turns': 60, 'command_timeout_seconds': 120}
- **9** t+25.4 [0.325/0.0] 8253tok
  - submit_patch()
  - → ok: {'patch_size': 439, 'files_changed': 1}
- **10** t+25.8 [4.445/None] 8303tok fin=stop {no-tool-call}
  - thought: The `super_len` function in `src/requests/utils.py` was previously using `len()` for strings, which counts characters rather than encoded bytes. This could lead to incorrect `Content-Length` headers for requests containing non-ASCII characters. I have updated `super_len` to explicitly encode strings to UTF-8 and count the resulting bytes. Verified the fix with a reproduction sc …[+277 chars]
  - (no tool call)
  - → text: 
