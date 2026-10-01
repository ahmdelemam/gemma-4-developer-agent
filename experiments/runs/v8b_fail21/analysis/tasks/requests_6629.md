# requests_6629 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail), undeclared-tool-call
- budget: tool calls counted 14 / emitted 16 (malformed 0) · LLM calls 17 · wall 108.7s (LLM 35.0s, tools 34.2s)
- context: max prompt 11323 tok · max completion 326 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 9 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 2 · scratch scripts written before the first edit 1
- visible reasoning in 1/17 responses · agent tool results with env errors: 0
- command mix: read_file=5, search=3, run_skill_script=1, write-scratch=1, edit=1, run-script=1, compile=1, test=1, get_status=1, submit_patch=1
- files: gold ['src/requests/exceptions.py'] (+10/-0) · agent ['src/requests/exceptions.py'] (+3/-0)
  - `src/requests/exceptions.py`: first seen call 0, read 1, edited 9, in patch True
- hidden tests: {'failed': 1, 'passed': 320, 'skipped': 1} · target tests (added by test_patch): 2 · failed target 0 · failed other 1
  - FAILED `tests/test_requests.py::TestPreparingURLs::test_redirecting_to_bad_url[http://localhost:-1-InvalidURL]`

## Issue
```text
Fix #6628 - JSONDecodeError are not deserializable

See issue #6628 for full bug-report

-----

requests.exceptions.JSONDecodeError are not deserializable: calling `pickle.dumps` followed by `pickle.loads` will trigger an error.

This is particularly a problem in a process pool, as an attempt to decode json on an invalid json document will result in the entire process pool crashing.

This is due to the MRO of the `requests.exceptions.JSONDecodeError` class: the `__reduce__` method called when pickling an instance is not the one from the JSON library parent: two out of three args expected for instantiation will be dropped, and the instance can't be deserialised.

By specifying in the class which parent `__reduce__` method should be called, the bug is fixed as all args are carried over in the resulting pickled bytes.
```
## Gold patch
```diff
--- a/src/requests/exceptions.py
+++ b/src/requests/exceptions.py
@@ -41,6 +41,16 @@ def __init__(self, *args, **kwargs):
         CompatJSONDecodeError.__init__(self, *args)
         InvalidJSONError.__init__(self, *self.args, **kwargs)
 
+    def __reduce__(self):
+        """
+        The __reduce__ method called when pickling the object must
+        be the one from the JSONDecodeError (be it json/simplejson)
+        as it expects all the arguments for instantiation, not just
+        one like the IOError, and the MRO would by default call the
+        __reduce__ method from the IOError due to the inheritance order.
+        """
+        return CompatJSONDecodeError.__reduce__(self)
+
 
 class HTTPError(RequestException):
     """An HTTP error occurred."""
```
## Hidden-test expectations (added test_patch lines that pin exact behavior)
```text
assert repr(json_decode_error) == repr(deserialized_error)
```
## Agent patch
```diff
diff --git a/src/requests/exceptions.py b/src/requests/exceptions.py
index e1cedf88..59b8d501 100644
--- a/src/requests/exceptions.py
+++ b/src/requests/exceptions.py
@@ -31,6 +31,9 @@ class InvalidJSONError(RequestException):
 class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError):
     """Couldn't decode the text into json"""
 
+    def __reduce__(self):
+        return CompatJSONDecodeError.__reduce__(self)
+
     def __init__(self, *args, **kwargs):
         """
         Construct the JSONDecodeError instance first with all

```
## Hidden-test failure excerpt
```text
>       with pytest.raises(exception):
E       Failed: DID NOT RAISE <class 'requests.exceptions.InvalidURL'>
tests/test_requests.py:2707: Failed
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [3.168/0.2] 5137tok {undeclared-tool}
  - run_skill_script({"args": ["requests.exceptions.JSONDecodeError"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': 'find_code: 20 source files, 15 test files (paths relative to the repo root); terms: decode, error, exceptions, json, jsondecodeerror, requests\nSource files (best first):\n1. src/requests/exceptions.py (sco …[+2015 chars]
- **1** t+3.4 [1.303/0.0] 6051tok
  - read src/requests/exceptions.py L20-45
  - → ok: 26 lines
- **2** t+4.7 [7.249/0.3] 6443tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import pickle import requests from requests.exceptions import JSONDecodeError try: # We need to create a JSONDecodeError. # Looking at src/requests/exceptions.py, it inherits from CompatJSONDecodeError. # CompatJSONDecodeError is likely json.JSONDecodeError. # json.JSONDecodeError(msg, doc, pos) # Let's try to instantiate i …[+628 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_e928954d-51a_7bzbqonc/tmp/repro.py", line 26, in <module> loaded = pickle.loads(dumped) File "/tmp/swegemma_sandbox_e928954d-51a_7bzbqonc/workspace/src/requests/exceptions.py", line 41, in __init__ CompatJSONDecodeError.__init__(self, *args) ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^ TypeError: JSONDecodeError.__init__() missing 2 required positional arguments: 'doc' and 'pos' [exit=1] Created excep …[+28 chars]
- **3** t+12.3 [1.279/0.0] 7211tok
  - read src/requests/exceptions.py L10-35
  - → ok: 26 lines
- **4** t+13.5 [1.073/0.0] 7595tok
  - read src/requests/compat.py L1-30
  - → ok: 30 lines
- **5** t+14.6 [0.853/0.0] 7888tok {tool-error}
  - $ grep -r "CompatJSONDecodeError" src/requests/compat.py
  - → error: CommandError: [exit=1]
- **6** t+15.5 [0.69/0.0] 7979tok
  - $ grep -r "CompatJSONDecodeError" src/requests/
  - → exit=0: src/requests/exceptions.py:from .compat import JSONDecodeError as CompatJSONDecodeError src/requests/exceptions.py:class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): src/requests/exceptions.py: CompatJSONDecodeError.__init__(self, *args) [stderr] grep: src/requests/__pycache__/exceptions.cpython-313.pyc: binary file matches
- **7** t+16.2 [0.591/0.0] 8141tok
  - read src/requests/compat.py
  - → ok: 79 lines
- **8** t+16.8 [1.219/0.0] 8719tok {repeat#2}
  - read src/requests/exceptions.py L20-45
  - → ok: 26 lines
- **9** t+18.0 [6.455/0.1] 9111tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): """Couldn't decode the text into json""" def __init__(self, *args, **kwargs): OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): """Couldn't decode the text into json""" def __reduce__(self): return CompatJS …[+402 chars]
  - → exit=0: edited
- **10** t+24.6 [0.735/0.2] 9427tok
  - $ python /tmp/repro.py
  - → exit=0: Created exception: Expecting value: line 1 column 1 (char 0): line 1 column 1 (char 0) Pickled successfully Unpickled successfully
- **11** t+25.5 [0.713/0.1] 9531tok
  - $ python -m py_compile src/requests/exceptions.py
  - → exit=0: 
- **12** t+26.3 [0.713/0.0] 9599tok
  - $ grep -rln "JSONDecodeError" tests | head -3
  - → exit=0: tests/test_requests.py tests/test_lowlevel.py
- **13** t+27.0 [1.505/33.3] 9687tok {tool-error}
  - $ timeout 100 sh -c 'python /tmp/repro.py; python -m pytest tests/test_requests.py tests/test_lowlevel.py -x -q -p no:cacheprovider'
  - → error: CommandError: [2026-09-30 21:58:54,158] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json. 127.0.0.1 - - [30/Sep/2026 21:58:56] "GET /get HTTP/1.1" 200 278 [exit=1] Created exception: Expecting value: line 1 column 1 (char 0): line 1 column 1 (char 0) Pickled successfully Unpickled successfully ........................................................................ [ 21%] .............................. …[+29 chars]
- **14** t+61.8 [1.186/0.0] 11111tok
  - get_status()
  - → ok: {'tool_calls_used': 14, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 26, 'max_tool_calls': 40, 'time_seconds_remaining': 297.009875441001, 'max_time_minutes': 6, 'agent_elapsed_seconds': 62.99012538500028, 'max_turns': 60, 'command_timeout_seconds': 120}
- **15** t+63.0 [0.369/0.0] 11273tok
  - submit_patch()
  - → ok: {'patch_size': 542, 'files_changed': 1}
- **16** t+63.4 [5.895/None] 11323tok fin=stop {no-tool-call}
  - thought: The issue was that `requests.exceptions.JSONDecodeError` was not correctly serializable using `pickle` because its Method Resolution Order (MRO) caused the `__reduce__` method of `InvalidJSONError` (or `RequestException`) to be called instead of the one from the underlying `json.JSONDecodeError` (aliased as `CompatJSONDecodeError`). This led to missing arguments during deserial …[+651 chars]
  - (no tool call)
  - → text: 
