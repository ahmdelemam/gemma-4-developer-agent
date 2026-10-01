# requests_6589 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail)
- budget: tool calls counted 12 / emitted 14 (malformed 0) · LLM calls 15 · wall 71.5s (LLM 29.5s, tools 2.6s)
- context: max prompt 7361 tok · max completion 241 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 7 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 1 · scratch scripts written before the first edit 3
- visible reasoning in 1/15 responses · agent tool results with env errors: 0
- command mix: read_file=3, write-scratch=3, search=2, edit=1, compile=1, run-script=1, test=1, get_status=1, submit_patch=1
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
- **0** t+0.0 [2.21/0.0] 3908tok
  - $ grep -rn "super_len" src/requests | head -30
  - → exit=0: src/requests/utils.py:133:def super_len(o): src/requests/models.py:65: super_len, src/requests/models.py:526: length = super_len(data) src/requests/models.py:575: length = super_len(body)
- **1** t+2.2 [0.943/0.0] 4057tok
  - read src/requests/utils.py L130-145
  - → ok: 16 lines
- **2** t+3.2 [0.988/0.0] 4287tok
  - read src/requests/utils.py L130-160
  - → ok: 31 lines
- **3** t+4.2 [3.113/0.3] 4706tok
  - $ cat > /tmp/repro.py <<'EOF' from requests.utils import super_len s = "hello" print(f"len('hello'): {len(s)}, super_len('hello'): {super_len(s)}") s_unicode = "你好" # 2 characters, but 6 bytes in UTF-8 print(f"len('你好'): {len(s_unicode)}, super_len('你好'): {super_len(s_unicode)}") EOF python3 /tmp/repro.py
  - → exit=0: len('hello'): 5, super_len('hello'): 5 len('你好'): 2, super_len('你好'): 2
- **4** t+7.6 [2.717/0.2] 4935tok
  - $ cat > /tmp/repro.py <<'EOF' from requests.utils import super_len s_unicode = "你好" print(f"len('你好'): {len(s_unicode)}, super_len('你好'): {super_len(s_unicode)}") # Expected super_len to return bytes length if it's a string # UTF-8 encoding of '你好' is 6 bytes. EOF python3 /tmp/repro.py
  - → exit=0: len('你好'): 2, super_len('你好'): 2
- **5** t+10.5 [0.989/0.0] 5132tok
  - read src/requests/utils.py L130-175
  - → ok: 46 lines
- **6** t+11.5 [4.946/0.2] 5728tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from requests.utils import super_len def test_super_len(): # Test simple string assert super_len("hello") == 5 # Test unicode string - should be encoded length (UTF-8) # '你好' is 6 bytes in UTF-8 assert super_len("你好") == 6 # Test bytes assert super_len(b"hello") == 5 assert super_len(b"\xe4\xbd\xa0\xe5\xa5\xbd") == 6 …[+198 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_a4fd4cf7-9c7_xq8t4uy8/tmp/repro.py", line 19, in <module> raise e File "/tmp/swegemma_sandbox_a4fd4cf7-9c7_xq8t4uy8/tmp/repro.py", line 15, in <module> test_super_len() ~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_a4fd4cf7-9c7_xq8t4uy8/tmp/repro.py", line 8, in test_super_len assert super_len("你好") == 6 ^^^^^^^^^^^^^^^^^^^^^^ AssertionError [exit=1] Test failed! Traceback (most recent call last): Fil …[+28 chars]
- **7** t+16.6 [5.564/0.1] 6450tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' if hasattr(o, "__len__"): total_length = len(o) OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if isinstance(o, str): total_length = len(o.encode("utf-8")) elif hasattr(o, "__len__"): total_length = len(o) NEW_EOF python3 - <<'PY_EOF' import pathlib; p = pathlib.Path("src/requests/utils.py"); s = p.read_text() o = open( …[+209 chars]
  - → exit=0: edited
- **8** t+22.3 [0.767/0.1] 6731tok
  - $ python -m py_compile src/requests/utils.py
  - → exit=0: 
- **9** t+23.1 [0.57/0.2] 6799tok
  - $ python3 /tmp/repro.py
  - → exit=0: Tests passed!
- **10** t+23.9 [0.679/0.0] 6868tok
  - $ grep -rln "super_len" tests | head -3
  - → exit=0: tests/test_utils.py
- **11** t+24.6 [1.063/1.5] 6946tok
  - $ timeout 100 sh -c 'python -m pytest tests/test_utils.py -x -q -p no:cacheprovider'
  - → exit=0: ..s..................................................................... [ 33%] ........................................................................ [ 66%] .......................................................sssssssssss..... [100%] 203 passed, 12 skipped in 0.27s [stderr] [2026-09-30 16:07:50,821] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json.
- **12** t+27.1 [0.328/0.0] 7147tok
  - get_status()
  - → ok: {'tool_calls_used': 12, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 28, 'max_tool_calls': 40, 'time_seconds_remaining': 332.5425627059999, 'max_time_minutes': 6, 'agent_elapsed_seconds': 27.457438264000302, 'max_turns': 60, 'command_timeout_seconds': 120}
- **13** t+27.5 [0.333/0.0] 7311tok
  - submit_patch()
  - → ok: {'patch_size': 439, 'files_changed': 1}
- **14** t+27.8 [4.326/None] 7361tok fin=stop {no-tool-call}
  - thought: I have enhanced the `super_len` function in `src/requests/utils.py` to correctly count the encoded bytes for string objects instead of just returning the number of characters. This ensures that `Content-Length` calculations for string data are accurate when encoded as UTF-8. I verified the fix with a reproduction script that checks both ASCII and multi-byte Unicode characters,  …[+304 chars]
  - (no tool call)
  - → text: 
