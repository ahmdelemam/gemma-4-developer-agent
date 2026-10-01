# requests_6629 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail), undeclared-tool-call
- budget: tool calls counted 10 / emitted 12 (malformed 0) · LLM calls 13 · wall 104.4s (LLM 30.7s, tools 34.1s)
- context: max prompt 10495 tok · max completion 332 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 5 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 1 · scratch scripts written before the first edit 1
- visible reasoning in 1/13 responses · agent tool results with env errors: 0
- command mix: read_file=3, run_skill_script=1, write-scratch=1, edit=1, run-script=1, compile=1, search=1, test=1, get_status=1, submit_patch=1
- files: gold ['src/requests/exceptions.py'] (+10/-0) · agent ['src/requests/exceptions.py'] (+2/-0)
  - `src/requests/exceptions.py`: first seen call 2, read 2, edited 5, in patch True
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
index e1cedf88..476ed776 100644
--- a/src/requests/exceptions.py
+++ b/src/requests/exceptions.py
@@ -31,6 +31,8 @@ class InvalidJSONError(RequestException):
 class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError):
     """Couldn't decode the text into json"""
 
+    __reduce__ = CompatJSONDecodeError.__reduce__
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
- **0** t+0.0 [3.184/0.2] 5196tok {undeclared-tool}
  - run_skill_script({"args": ["requests.exceptions.JSONDecodeError"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': 'Your edits so far: none\nfind_code: 19 source files, 15 test files (paths relative to the repo root); terms: decode, error, exceptions, json, jsondecodeerror, requests\nSource files (best first):\n1. src/re …[+2194 chars]
- **1** t+3.4 [7.614/0.3] 6156tok
  - $ cat > /tmp/repro.py <<'EOF' import pickle import json from requests.exceptions import JSONDecodeError try: # Trigger a JSONDecodeError json.loads("invalid json") except json.JSONDecodeError as e: # We need a requests.exceptions.JSONDecodeError. # In requests, it's often raised by Response.json() # But let's try to instantiate it directly or see if we can w …[+764 chars]
  - → exit=0: Pickling... Unpickling... Failed: JSONDecodeError.__init__() missing 2 required positional arguments: 'doc' and 'pos' [stderr] Traceback (most recent call last): File "/tmp/swegemma_sandbox_3de5f8a5-758_01p_lh0_/tmp/repro.py", line 7, in <module> json.loads("invalid json") ~~~~~~~~~~^^^^^^^^^^^^^^^^ File "/usr/lib/python3.13/json/__init__.py", line 352, in loads return _default_decoder.decode(s) ~~~~~~~~~~~~~~~~~~~~~~~^^^ File "/usr/lib/python3.13/json/decoder.py", line 345,  …[+163 chars]
- **2** t+11.3 [1.298/0.0] 7007tok
  - read src/requests/exceptions.py L20-50
  - → ok: 31 lines
- **3** t+12.6 [1.077/0.0] 7401tok
  - read src/requests/exceptions.py L1-40
  - → ok: 40 lines
- **4** t+13.7 [0.83/0.0] 7858tok
  - read src/requests/compat.py
  - → ok: 79 lines
- **5** t+14.5 [6.317/0.1] 8419tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): """Couldn't decode the text into json""" def __init__(self, *args, **kwargs): OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): """Couldn't decode the text into json""" __reduce__ = CompatJSONDecodeError.__reduce__ …[+372 chars]
  - → exit=0: edited
- **6** t+20.9 [0.743/0.2] 8722tok
  - $ python3 /tmp/repro.py
  - → exit=0: Pickling... Unpickling... Success!
- **7** t+21.9 [0.71/0.1] 8793tok
  - $ python -m py_compile src/requests/exceptions.py
  - → exit=0: 
- **8** t+22.7 [0.731/0.0] 8855tok
  - $ grep -rln "JSONDecodeError" tests | head -3
  - → exit=0: tests/test_requests.py tests/test_lowlevel.py
- **9** t+23.4 [1.507/33.2] 8938tok {tool-error}
  - $ timeout 100 sh -c 'python /tmp/repro.py; python -m pytest tests/test_requests.py tests/test_lowlevel.py -x -q -p no:cacheprovider'
  - → error: CommandError: [2026-10-01 10:08:15,655] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json. 127.0.0.1 - - [01/Oct/2026 10:08:16] "GET /relative-redirect/45 HTTP/1.1" 302 0 [exit=1] Pickling... Unpickling... Success! ........................................................................ [ 21%] ...............................................spytest-httpbin server hit an exception serving request: [SSL: T …[+29 chars]
- **10** t+58.1 [1.1/0.0] 10292tok
  - get_status()
  - → ok: {'tool_calls_used': 10, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 30, 'max_tool_calls': 40, 'time_seconds_remaining': 300.7566145740002, 'max_time_minutes': 6, 'agent_elapsed_seconds': 59.24338656100008, 'max_turns': 60, 'command_timeout_seconds': 120}
- **11** t+59.2 [0.457/0.0] 10450tok
  - submit_patch()
  - → ok: {'patch_size': 511, 'files_changed': 1}
- **12** t+59.7 [5.145/None] 10495tok fin=stop {no-tool-call}
  - thought: The issue was that `requests.exceptions.JSONDecodeError` was not correctly serializable using `pickle` because its Method Resolution Order (MRO) caused it to use an incorrect `__reduce__` method. This resulted in missing arguments during deserialization, leading to a `TypeError`. I fixed this by explicitly setting `__reduce__ = CompatJSONDecodeError.__reduce__` in the `JSONDeco …[+551 chars]
  - (no tool call)
  - → text: 
