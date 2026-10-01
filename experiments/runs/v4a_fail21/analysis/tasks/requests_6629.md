# requests_6629 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail)
- budget: tool calls counted 16 / emitted 18 (malformed 0) · LLM calls 19 · wall 143.0s (LLM 45.4s, tools 58.2s)
- context: max prompt 11120 tok · max completion 269 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 8 · edits 1/1 ok · tests run 4 (4 after last edit) · max identical streak 1
- near-duplicate consecutive calls 3 · scratch scripts written before the first edit 5
- visible reasoning in 1/19 responses · agent tool results with env errors: 0
- command mix: write-scratch=5, test=4, search=2, read_file=2, edit=1, compile=1, run-script=1, get_status=1, submit_patch=1
- files: gold ['src/requests/exceptions.py'] (+10/-0) · agent ['src/requests/exceptions.py'] (+2/-0)
  - `src/requests/exceptions.py`: first seen call 0, read 1, edited 8, in patch True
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
- **0** t+0.0 [2.404/0.0] 4125tok
  - $ grep -rn "JSONDecodeError" src/requests/exceptions.py
  - → exit=0: 9:from .compat import JSONDecodeError as CompatJSONDecodeError 31:class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): 36: Construct the JSONDecodeError instance first with all 39: and the error message from JSONDecodeError is preserved. 41: CompatJSONDecodeError.__init__(self, *args)
- **1** t+2.4 [0.895/0.0] 4274tok
  - read src/requests/exceptions.py L1-50
  - → ok: 50 lines
- **2** t+3.3 [5.148/0.3] 4886tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import pickle import requests from requests.exceptions import JSONDecodeError try: # We need to trigger a JSONDecodeError. # JSONDecodeError usually takes (msg, doc, pos) # We can instantiate it directly. exc = JSONDecodeError("Expecting value", "invalid json", 0) print(f"Original exception: {exc}") pickled = pickle.dum …[+332 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_f8b001aa-a5d_v_qh1fkm/tmp/repro.py", line 13, in <module> unpickled = pickle.loads(pickled) File "/tmp/swegemma_sandbox_f8b001aa-a5d_v_qh1fkm/workspace/src/requests/exceptions.py", line 41, in __init__ CompatJSONDecodeError.__init__(self, *args) ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^ TypeError: JSONDecodeError.__init__() missing 2 required positional arguments: 'doc' and 'pos' [exit=1] Original  …[+28 chars]
- **3** t+8.8 [0.895/0.0] 5571tok
  - read src/requests/compat.py
  - → ok: 79 lines
- **4** t+9.7 [2.349/0.2] 6149tok
  - $ cat > /tmp/repro_mro.py <<'EOF' import requests from requests.exceptions import JSONDecodeError from requests.compat import JSONDecodeError as CompatJSONDecodeError print(f"JSONDecodeError MRO: {JSONDecodeError.__mro__}") EOF python3 /tmp/repro_mro.py
  - → exit=0: JSONDecodeError MRO: (<class 'requests.exceptions.JSONDecodeError'>, <class 'requests.exceptions.InvalidJSONError'>, <class 'requests.exceptions.RequestException'>, <class 'OSError'>, <class 'simplejson.errors.JSONDecodeError'>, <class 'ValueError'>, <class 'Exception'>, <class 'BaseException'>, <class 'object'>)
- **5** t+12.2 [4.789/0.2] 6368tok
  - $ cat > /tmp/repro_reduce.py <<'EOF' import pickle import requests from requests.exceptions import JSONDecodeError from requests.compat import JSONDecodeError as CompatJSONDecodeError exc = JSONDecodeError("Expecting value", "invalid json", 0) print(f"Original: {exc}") # Check which __reduce__ is being used print(f"__reduce__ method: {exc.__reduce__}") pickled = pickle.dumps(e …[+259 chars]
  - → exit=0: Original: Expecting value: line 1 column 1 (char 0) __reduce__ method: <built-in method __reduce__ of JSONDecodeError object at 0x7c0f309df410> Pickled bytes: b'\x80\x04\x95\xe1\x00\x00\x00\x00\x00\x00\x00\x8c\x13requests.exceptions\x94\x8c\x0fJSONDecodeError\x94\x93\x94\x8c)Expecting value: line 1 column 1 (char 0)\x94\x85\x94R\x94}\x94(\x8c\x03msg\x94\x8c\x0fExpecting value\x94\x8c\x03doc\x94\x8c\x0cinvalid json\x94\x8c\x03pos\x94K\x00\x8c\x03end\x94N\x8c\x06lineno\x94K\x01 …[+214 chars]
- **6** t+17.2 [4.847/0.2] 7194tok {tool-error}
  - $ cat > /tmp/repro_fix.py <<'EOF' import pickle import requests from requests.exceptions import JSONDecodeError def test_pickle(): try: exc = JSONDecodeError("Expecting value", "invalid json", 0) print(f"Original: {exc}") pickled = pickle.dumps(exc) unpickled = pickle.loads(pickled) print(f"Unpickled: {unpickled}") assert str(e …[+221 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_f8b001aa-a5d_v_qh1fkm/tmp/repro_fix.py", line 10, in test_pickle unpickled = pickle.loads(pickled) File "/tmp/swegemma_sandbox_f8b001aa-a5d_v_qh1fkm/workspace/src/requests/exceptions.py", line 41, in __init__ CompatJSONDecodeError.__init__(self, *args) ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^ TypeError: JSONDecodeError.__init__() missing 2 required positional arguments: 'doc' and 'pos' [exit=1] Or …[+28 chars]
- **7** t+22.2 [3.643/0.2] 7853tok
  - $ cat > /tmp/repro_reduce_compat.py <<'EOF' import pickle from requests.compat import JSONDecodeError as CompatJSONDecodeError exc = CompatJSONDecodeError("Expecting value", "invalid json", 0) print(f"CompatJSONDecodeError __reduce__: {exc.__reduce__}") pickled = pickle.dumps(exc) print(f"Pickled: {pickled}") unpickled = pickle.loads(pickled) print(f"Unpickled: {unpickled}") EOF …[+36 chars]
  - → exit=0: CompatJSONDecodeError __reduce__: <bound method JSONDecodeError.__reduce__ of JSONDecodeError('Expecting value: line 1 column 1 (char 0)')> Pickled: b'\x80\x04\x95R\x00\x00\x00\x00\x00\x00\x00\x8c\x11simplejson.errors\x94\x8c\x0fJSONDecodeError\x94\x93\x94(\x8c\x0fExpecting value\x94\x8c\x0cinvalid json\x94K\x00Nt\x94R\x94.' Unpickled: Expecting value: line 1 column 1 (char 0)
- **8** t+26.0 [6.136/0.1] 8232tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): """Couldn't decode the text into json""" def __init__(self, *args, **kwargs): OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): """Couldn't decode the text into json""" __reduce__ = CompatJSONDecodeError.__reduce__ …[+372 chars]
  - → exit=0: edited
- **9** t+32.2 [0.827/0.1] 8541tok
  - $ python3 -m py_compile src/requests/exceptions.py
  - → exit=0: 
- **10** t+33.2 [0.649/0.2] 8610tok
  - $ python3 /tmp/repro_fix.py
  - → exit=0: Original: Expecting value: line 1 column 1 (char 0) Unpickled: Expecting value: line 1 column 1 (char 0) Success!
- **11** t+34.0 [0.809/0.0] 8718tok
  - $ grep -rln "JSONDecodeError" tests | head -n 10
  - → exit=0: tests/test_requests.py tests/test_lowlevel.py
- **12** t+34.8 [0.991/33.0] 8809tok {tool-error}
  - $ timeout 100 python -m pytest tests/test_requests.py -x -q -p no:cacheprovider
  - → error: CommandError: [2026-09-28 13:00:39,095] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json. [exit=1] ........................................................................ [ 22%] ...............................................spytest-httpbin server hit an exception serving request: [SSL: TLSV1_ALERT_UNKNOWN_CA] tlsv1 alert unknown ca (_ssl.c:1032) attempting to ignore so the rest of the tests can run . …[+29 chars]
- **13** t+68.8 [1.698/1.1] 10061tok {tool-error}
  - $ timeout 100 python -m pytest tests/test_requests.py -x -q -p no:cacheprovider --lf
  - → error: CommandError: [2026-09-28 13:01:13,747] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json. ERROR: usage: __main__.py [options] [file_or_dir] [file_or_dir] [...] __main__.py: error: unrecognized arguments: --lf inifile: /tmp/swegemma_sandbox_f8b001aa-a5d_v_qh1fkm/workspace/pytest.ini rootdir: /tmp/swegemma_sandbox_f8b001aa-a5d_v_qh1fkm/workspace [exit=4] [2026-09-28 13:01:13,747] WARNING in core: flasgge …[+28 chars]
- **14** t+71.6 [1.344/1.3] 10512tok {tool-error}
  - $ timeout 100 python -m pytest tests/test_requests.py -k "JSONDecodeError" -x -q -p no:cacheprovider
  - → error: CommandError: [2026-09-28 13:01:16,194] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json. [exit=5] 322 deselected in 0.07s [2026-09-28 13:01:16,194] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json.
- **15** t+74.2 [1.133/21.3] 10746tok
  - $ timeout 100 python -m pytest tests/test_lowlevel.py -x -q -p no:cacheprovider
  - → exit=0: .................... [100%] 20 passed in 20.10s [stderr] [2026-09-28 13:01:18,614] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json.
- **16** t+96.7 [0.376/0.0] 10907tok
  - get_status()
  - → ok: {'tool_calls_used': 16, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 24, 'max_tool_calls': 40, 'time_seconds_remaining': 262.9637902249997, 'max_time_minutes': 6, 'agent_elapsed_seconds': 97.03621072000033, 'max_turns': 60, 'command_timeout_seconds': 120}
- **17** t+97.0 [0.348/0.0] 11070tok
  - submit_patch()
  - → ok: {'patch_size': 511, 'files_changed': 1}
- **18** t+97.4 [6.12/None] 11120tok fin=stop {no-tool-call}
  - thought: The issue was that `requests.exceptions.JSONDecodeError` was not correctly deserializable when using `pickle`. This happened because it inherited from both `InvalidJSONError` and `CompatJSONDecodeError` (which is `json.JSONDecodeError` or `simplejson.errors.JSONDecodeError`). Due to the Method Resolution Order (MRO), the `__reduce__` method used during pickling was not the one  …[+674 chars]
  - (no tool call)
  - → text: 
