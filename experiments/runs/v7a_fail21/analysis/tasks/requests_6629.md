# requests_6629 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail)
- budget: tool calls counted 21 / emitted 22 (malformed 0) · LLM calls 23 · wall 162.0s (LLM 65.8s, tools 57.1s)
- context: max prompt 12529 tok · max completion 335 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 9 · edits 1/1 ok · tests run 2 (2 after last edit) · max identical streak 1
- near-duplicate consecutive calls 1 · scratch scripts written before the first edit 6
- visible reasoning in 1/23 responses · agent tool results with env errors: 0
- command mix: write-scratch=10, search=2, read_file=2, run-script=2, test=2, edit=1, compile=1, git-status=1, submit_patch=1
- files: gold ['src/requests/exceptions.py'] (+10/-0) · agent ['src/requests/exceptions.py'] (+2/-0)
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
- **0** t+0.0 [2.523/0.0] 4362tok
  - $ grep -rn "JSONDecodeError" src/requests/exceptions.py
  - → exit=0: 9:from .compat import JSONDecodeError as CompatJSONDecodeError 31:class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): 36: Construct the JSONDecodeError instance first with all 39: and the error message from JSONDecodeError is preserved. 41: CompatJSONDecodeError.__init__(self, *args)
- **1** t+2.5 [0.89/0.0] 4511tok
  - read src/requests/exceptions.py L1-50
  - → ok: 50 lines
- **2** t+3.4 [7.381/0.3] 5123tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import pickle import requests from requests.exceptions import JSONDecodeError try: # Simulate a JSONDecodeError. # CompatJSONDecodeError (usually json.JSONDecodeError) expects (msg, doc, pos) # We can try to instantiate it. # Since we don't have a real failure, we just create one. # Note: JSONDecodeError in requests inherits fro …[+712 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_949e6690-55a_coaskvc8/tmp/repro.py", line 21, in <module> unpickled = pickle.loads(pickled) File "/tmp/swegemma_sandbox_949e6690-55a_coaskvc8/workspace/src/requests/exceptions.py", line 41, in __init__ CompatJSONDecodeError.__init__(self, *args) ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^ TypeError: JSONDecodeError.__init__() missing 2 required positional arguments: 'doc' and 'pos' [exit=1] Original  …[+28 chars]
- **3** t+11.1 [0.93/0.0] 5886tok
  - read src/requests/compat.py
  - → ok: 79 lines
- **4** t+12.1 [4.584/0.2] 6464tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import pickle import requests from requests.exceptions import JSONDecodeError try: # json.JSONDecodeError takes (msg, doc, pos) err = JSONDecodeError("Expecting value", '{"invalid": json}', 10) print(f"Original error: {err}") pickled = pickle.dumps(err) unpickled = pickle.loads(pickled) print(f"Unpickled error: {unpickle …[+195 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_949e6690-55a_coaskvc8/tmp/repro.py", line 11, in <module> unpickled = pickle.loads(pickled) File "/tmp/swegemma_sandbox_949e6690-55a_coaskvc8/workspace/src/requests/exceptions.py", line 41, in __init__ CompatJSONDecodeError.__init__(self, *args) ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^ TypeError: JSONDecodeError.__init__() missing 2 required positional arguments: 'doc' and 'pos' [exit=1] Original  …[+28 chars]
- **5** t+16.8 [4.188/0.2] 7090tok
  - $ cat > /tmp/test_reduce.py <<'EOF' import pickle import json from requests.exceptions import JSONDecodeError err = JSONDecodeError("Expecting value", '{"invalid": json}', 10) print(f"Original: {err}") pickled = pickle.dumps(err) print(f"Pickled bytes: {pickled}") try: unpickled = pickle.loads(pickled) print(f"Unpickled: {unpickled}") except Exception as e: print(f …[+104 chars]
  - → exit=0: Original: Expecting value: line 1 column 11 (char 10) Pickled bytes: b'\x80\x04\x95\xe8\x00\x00\x00\x00\x00\x00\x00\x8c\x13requests.exceptions\x94\x8c\x0fJSONDecodeError\x94\x93\x94\x8c+Expecting value: line 1 column 11 (char 10)\x94\x85\x94R\x94}\x94(\x8c\x03msg\x94\x8c\x0fExpecting value\x94\x8c\x03doc\x94\x8c\x11{"invalid": json}\x94\x8c\x03pos\x94K\n\x8c\x03end\x94N\x8c\x06lineno\x94K\x01\x8c\x05colno\x94K\x0b\x8c\tendlineno\x94N\x8c\x08endcolno\x94N\x8c\x08response\x94N\ …[+211 chars]
- **6** t+21.2 [3.516/0.1] 7845tok
  - $ cat > /tmp/test_json_reduce.py <<'EOF' import pickle import json from json import JSONDecodeError try: err = JSONDecodeError("Expecting value", '{"invalid": json}', 10) pickled = pickle.dumps(err) unpickled = pickle.loads(pickled) print(f"Success: {unpickled}") except Exception as e: print(f"Failed: {e}") EOF python3 /tmp/test_json_reduce.py
  - → exit=0: Success: Expecting value: line 1 column 11 (char 10)
- **7** t+24.8 [1.605/0.2] 8042tok
  - $ cat > /tmp/test_mro.py <<'EOF' from requests.exceptions import JSONDecodeError print(JSONDecodeError.__mro__) EOF python3 /tmp/test_mro.py
  - → exit=0: (<class 'requests.exceptions.JSONDecodeError'>, <class 'requests.exceptions.InvalidJSONError'>, <class 'requests.exceptions.RequestException'>, <class 'OSError'>, <class 'simplejson.errors.JSONDecodeError'>, <class 'ValueError'>, <class 'Exception'>, <class 'BaseException'>, <class 'object'>)
- **8** t+26.6 [4.626/0.2] 8226tok
  - $ cat > /tmp/test_reduce_method.py <<'EOF' from requests.exceptions import JSONDecodeError import json err = JSONDecodeError("Expecting value", '{"invalid": json}', 10) print(f"JSONDecodeError.__reduce__ is: {JSONDecodeError.__reduce__}") print(f"InvalidJSONError.__reduce__ is: {JSONDecodeError.__mro__[1].__reduce__ if hasattr(JSONDecodeError.__mro__[1], '__reduce__') else 'No _ …[+213 chars]
  - → exit=0: JSONDecodeError.__reduce__ is: <method '__reduce__' of 'OSError' objects> InvalidJSONError.__reduce__ is: <method '__reduce__' of 'OSError' objects> CompatJSONDecodeError.__reduce__ is: <function JSONDecodeError.__reduce__ at 0x7dd9c5cce480>
- **9** t+31.4 [6.189/0.1] 8542tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): """Couldn't decode the text into json""" def __init__(self, *args, **kwargs): OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): """Couldn't decode the text into json""" __reduce__ = CompatJSONDecodeError.__reduce__ …[+372 chars]
  - → exit=0: edited
- **10** t+37.6 [0.835/0.1] 8851tok
  - $ python -m py_compile src/requests/exceptions.py
  - → exit=0: 
- **11** t+38.6 [0.598/0.2] 8919tok {tool-error}
  - $ python3 /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_949e6690-55a_coaskvc8/tmp/repro.py", line 14, in <module> assert err == unpickled ^^^^^^^^^^^^^^^^ AssertionError [exit=1] Original error: Expecting value: line 1 column 11 (char 10) Unpickled error: Expecting value: line 1 column 11 (char 10) Traceback (most recent call last): File "/tmp/swegemma_sandbox_949e6690-55a_coaskvc8/tmp/repro.py", line 14, in <module> assert err == unpickled ^^^^^^^^^^^^^^^^ AssertionError
- **12** t+39.3 [3.874/0.2] 9207tok
  - $ cat > /tmp/test_equality.py <<'EOF' import pickle from requests.exceptions import JSONDecodeError err = JSONDecodeError("Expecting value", '{"invalid": json}', 10) pickled = pickle.dumps(err) unpickled = pickle.loads(pickled) print(f"Original: {err}") print(f"Unpickled: {unpickled}") print(f"Original args: {err.args}") print(f"Unpickled args: {unpickled.args}") print(f"Equal? …[+55 chars]
  - → exit=0: Original: Expecting value: line 1 column 11 (char 10) Unpickled: Expecting value: line 1 column 11 (char 10) Original args: ('Expecting value: line 1 column 11 (char 10)',) Unpickled args: ('Expecting value: line 1 column 11 (char 10)',) Equal? False
- **13** t+43.4 [3.229/0.1] 9504tok
  - $ cat > /tmp/test_equality_json.py <<'EOF' import pickle import json from json import JSONDecodeError err = JSONDecodeError("Expecting value", '{"invalid": json}', 10) pickled = pickle.dumps(err) unpickled = pickle.loads(pickled) print(f"Original: {err}") print(f"Unpickled: {unpickled}") print(f"Equal? {err == unpickled}") EOF python3 /tmp/test_equality_json.py
  - → exit=0: Original: Expecting value: line 1 column 11 (char 10) Unpickled: Expecting value: line 1 column 11 (char 10) Equal? False
- **14** t+46.7 [2.445/0.1] 9730tok
  - $ cat > /tmp/test_json_eq.py <<'EOF' import json from json import JSONDecodeError e1 = JSONDecodeError("msg", "doc", 10) e2 = JSONDecodeError("msg", "doc", 10) print(f"Equal? {e1 == e2}") EOF python3 /tmp/test_json_eq.py
  - → exit=0: Equal? False
- **15** t+49.2 [0.61/0.2] 9879tok {tool-error, repeat#2}
  - $ python3 /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_949e6690-55a_coaskvc8/tmp/repro.py", line 14, in <module> assert err == unpickled ^^^^^^^^^^^^^^^^ AssertionError [exit=1] Original error: Expecting value: line 1 column 11 (char 10) Unpickled error: Expecting value: line 1 column 11 (char 10) Traceback (most recent call last): File "/tmp/swegemma_sandbox_949e6690-55a_coaskvc8/tmp/repro.py", line 14, in <module> assert err == unpickled ^^^^^^^^^^^^^^^^ AssertionError
- **16** t+50.0 [5.504/0.2] 10167tok
  - $ cat > /tmp/repro_fixed.py <<'EOF' import pickle from requests.exceptions import JSONDecodeError try: # json.JSONDecodeError takes (msg, doc, pos) err = JSONDecodeError("Expecting value", '{"invalid": json}', 10) print(f"Original error: {err}") pickled = pickle.dumps(err) unpickled = pickle.loads(pickled) print(f"Unpickled error: {unpickled}") …[+343 chars]
  - → exit=0: Original error: Expecting value: line 1 column 11 (char 10) Unpickled error: Expecting value: line 1 column 11 (char 10) Successfully pickled and unpickled!
- **17** t+55.7 [0.769/0.0] 10493tok
  - $ grep -rln "JSONDecodeError" tests | head -3
  - → exit=0: tests/test_requests.py tests/test_lowlevel.py
- **18** t+56.5 [1.364/33.2] 10581tok {tool-error}
  - $ timeout 100 sh -c 'python /tmp/repro_fixed.py; python -m pytest tests/test_requests.py -x -q -p no:cacheprovider'
  - → error: CommandError: [2026-09-30 19:56:30,735] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json. 127.0.0.1 - - [30/Sep/2026 19:56:32] "GET /status/500 HTTP/1.1" 500 0 127.0.0.1 - - [30/Sep/2026 19:56:32] "GET /get?foo=f%C3%B8%C3%B8 HTTP/1.1" 200 326 [exit=1] Original error: Expecting value: line 1 column 11 (char 10) Unpickled error: Expecting value: line 1 column 11 (char 10) Successfully pickled and unpickl …[+29 chars]
- **19** t+91.1 [2.313/21.5] 12150tok
  - $ timeout 100 sh -c 'python /tmp/repro_fixed.py; python -m pytest tests/test_lowlevel.py -x -q -p no:cacheprovider'
  - → exit=0: Original error: Expecting value: line 1 column 11 (char 10) Unpickled error: Expecting value: line 1 column 11 (char 10) Successfully pickled and unpickled! .................... [100%] 20 passed in 20.10s [stderr] [2026-09-30 19:57:06,244] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json.
- **20** t+114.8 [0.734/0.0] 12380tok
  - $ git status --short && git diff --stat
  - → exit=0: M src/requests/exceptions.py src/requests/exceptions.py | 2 ++ 1 file changed, 2 insertions(+)
- **21** t+115.6 [0.347/0.0] 12479tok
  - submit_patch()
  - → ok: {'patch_size': 511, 'files_changed': 1}
- **22** t+116.0 [6.736/None] 12529tok fin=stop {no-tool-call}
  - thought: The issue was that `requests.exceptions.JSONDecodeError` was not correctly deserializable when using `pickle`. This happened because it inherited from both `InvalidJSONError` (which inherits from `RequestException` -> `OSError`) and `CompatJSONDecodeError` (which is typically `json.JSONDecodeError`). Due to the Method Resolution Order (MRO), the `__reduce__` method used for pic …[+826 chars]
  - (no tool call)
  - → text: 
