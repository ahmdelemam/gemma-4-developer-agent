# requests_6629 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail)
- budget: tool calls counted 16 / emitted 17 (malformed 0) · LLM calls 18 · wall 141.8s (LLM 45.9s, tools 56.3s)
- context: max prompt 9451 tok · max completion 272 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 6 · edits 1/1 ok · tests run 2 (2 after last edit) · max identical streak 1
- near-duplicate consecutive calls 1 · scratch scripts written before the first edit 4
- visible reasoning in 1/18 responses · agent tool results with env errors: 0
- command mix: write-scratch=7, search=2, test=2, read_file=1, edit=1, compile=1, run-script=1, git-status=1, submit_patch=1
- files: gold ['src/requests/exceptions.py'] (+10/-0) · agent ['src/requests/exceptions.py'] (+2/-0)
  - `src/requests/exceptions.py`: first seen call 0, read 1, edited 6, in patch True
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
- **0** t+0.0 [2.303/0.0] 4125tok
  - $ grep -rn "JSONDecodeError" src/requests/exceptions.py
  - → exit=0: 9:from .compat import JSONDecodeError as CompatJSONDecodeError 31:class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): 36: Construct the JSONDecodeError instance first with all 39: and the error message from JSONDecodeError is preserved. 41: CompatJSONDecodeError.__init__(self, *args)
- **1** t+2.3 [0.896/0.0] 4274tok
  - read src/requests/exceptions.py L1-50
  - → ok: 50 lines
- **2** t+3.2 [5.651/0.3] 4886tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import pickle import requests from requests.exceptions import JSONDecodeError try: # We need to trigger a JSONDecodeError. # Since JSONDecodeError inherits from CompatJSONDecodeError (which is usually json.JSONDecodeError), # it expects (msg, doc, pos). # Let's try to instantiate it manually. exc = JSONDecodeError("Expecting val …[+413 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_f8f71c48-c8d_o7mpj5lx/tmp/repro.py", line 16, in <module> unpickled = pickle.loads(pickled) File "/tmp/swegemma_sandbox_f8f71c48-c8d_o7mpj5lx/workspace/src/requests/exceptions.py", line 41, in __init__ CompatJSONDecodeError.__init__(self, *args) ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^ TypeError: JSONDecodeError.__init__() missing 2 required positional arguments: 'doc' and 'pos' [exit=1] Original  …[+28 chars]
- **3** t+9.2 [2.076/0.2] 5604tok
  - $ cat > /tmp/repro_mro.py <<'EOF' import requests.exceptions from requests.exceptions import JSONDecodeError print(f"MRO: {JSONDecodeError.__mro__}") EOF python3 /tmp/repro_mro.py
  - → exit=0: MRO: (<class 'requests.exceptions.JSONDecodeError'>, <class 'requests.exceptions.InvalidJSONError'>, <class 'requests.exceptions.RequestException'>, <class 'OSError'>, <class 'simplejson.errors.JSONDecodeError'>, <class 'ValueError'>, <class 'Exception'>, <class 'BaseException'>, <class 'object'>)
- **4** t+11.4 [2.133/0.2] 5805tok
  - $ cat > /tmp/repro_reduce.py <<'EOF' import pickle import requests.exceptions from requests.exceptions import JSONDecodeError exc = JSONDecodeError("Expecting value", "invalid json", 0) print(f"Reduce: {exc.__reduce__()}") EOF python3 /tmp/repro_reduce.py
  - → exit=0: Reduce: (<class 'requests.exceptions.JSONDecodeError'>, ('Expecting value: line 1 column 1 (char 0)',), {'msg': 'Expecting value', 'doc': 'invalid json', 'pos': 0, 'end': None, 'lineno': 1, 'colno': 1, 'endlineno': None, 'endcolno': None, 'response': None, 'request': None})
- **5** t+13.8 [3.011/0.2] 6031tok
  - $ cat > /tmp/repro_reduce_parent.py <<'EOF' import requests.exceptions from requests.exceptions import JSONDecodeError from requests.exceptions import CompatJSONDecodeError exc = JSONDecodeError("Expecting value", "invalid json", 0) print(f"JSONDecodeError.__reduce__(): {exc.__reduce__()}") print(f"CompatJSONDecodeError.__reduce__(exc): {CompatJSONDecodeError.__reduce__(exc)}") …[+39 chars]
  - → exit=0: JSONDecodeError.__reduce__(): (<class 'requests.exceptions.JSONDecodeError'>, ('Expecting value: line 1 column 1 (char 0)',), {'msg': 'Expecting value', 'doc': 'invalid json', 'pos': 0, 'end': None, 'lineno': 1, 'colno': 1, 'endlineno': None, 'endcolno': None, 'response': None, 'request': None}) CompatJSONDecodeError.__reduce__(exc): (<class 'requests.exceptions.JSONDecodeError'>, ('Expecting value', 'invalid json', 0, None))
- **6** t+17.0 [5.975/0.1] 6338tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): """Couldn't decode the text into json""" def __init__(self, *args, **kwargs): OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): """Couldn't decode the text into json""" __reduce__ = CompatJSONDecodeError.__reduce__ …[+372 chars]
  - → exit=0: edited
- **7** t+23.0 [0.794/0.1] 6647tok
  - $ python3 -m py_compile src/requests/exceptions.py
  - → exit=0: 
- **8** t+23.9 [0.571/0.2] 6716tok {tool-error}
  - $ python3 /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_f8f71c48-c8d_o7mpj5lx/tmp/repro.py", line 19, in <module> assert exc == unpickled ^^^^^^^^^^^^^^^^ AssertionError [exit=1] Original exception: Expecting value: line 1 column 1 (char 0) Pickled successfully Unpickled exception: Expecting value: line 1 column 1 (char 0) Failed: Traceback (most recent call last): File "/tmp/swegemma_sandbox_f8f71c48-c8d_o7mpj5lx/tmp/repro.py", line 19, in <module> asser …[+27 chars]
- **9** t+24.7 [3.459/0.2] 7013tok
  - $ cat > /tmp/repro_debug.py <<'EOF' import pickle import requests from requests.exceptions import JSONDecodeError exc = JSONDecodeError("Expecting value", "invalid json", 0) pickled = pickle.dumps(exc) unpickled = pickle.loads(pickled) print(f"Original: {exc}") print(f"Unpickled: {unpickled}") print(f"Original args: {exc.args}") print(f"Unpickled args: {unpickled.args}") EOF py …[+25 chars]
  - → exit=0: Original: Expecting value: line 1 column 1 (char 0) Unpickled: Expecting value: line 1 column 1 (char 0) Original args: ('Expecting value: line 1 column 1 (char 0)',) Unpickled args: ('Expecting value: line 1 column 1 (char 0)',)
- **10** t+28.3 [4.29/0.2] 7285tok
  - $ cat > /tmp/repro_debug_2.py <<'EOF' import pickle import requests from requests.exceptions import JSONDecodeError exc = JSONDecodeError("Expecting value", "invalid json", 0) print(f"Original msg: {exc.msg}") print(f"Original doc: {exc.doc}") print(f"Original pos: {exc.pos}") pickled = pickle.dumps(exc) unpickled = pickle.loads(pickled) print(f"Unpickled msg: {unpickled.msg}" …[+117 chars]
  - → exit=0: Original msg: Expecting value Original doc: invalid json Original pos: 0 Unpickled msg: Expecting value Unpickled doc: invalid json Unpickled pos: 0
- **11** t+32.8 [4.137/0.2] 7567tok
  - $ cat > /tmp/repro_final.py <<'EOF' import pickle import requests from requests.exceptions import JSONDecodeError try: exc = JSONDecodeError("Expecting value", "invalid json", 0) pickled = pickle.dumps(exc) unpickled = pickle.loads(pickled) assert unpickled.msg == "Expecting value" assert unpickled.doc == "invalid json" assert unpickled.pos == 0 …[+157 chars]
  - → exit=0: Success!
- **12** t+37.1 [0.76/0.0] 7796tok
  - $ grep -rln "JSONDecodeError" tests | head -n 10
  - → exit=0: tests/test_requests.py tests/test_lowlevel.py
- **13** t+37.9 [0.976/33.0] 7887tok {tool-error}
  - $ timeout 100 python -m pytest tests/test_requests.py -x -q -p no:cacheprovider
  - → error: CommandError: [2026-09-28 13:46:08,980] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json. [exit=1] ........................................................................ [ 22%] ...............................................spytest-httpbin server hit an exception serving request: [SSL: TLSV1_ALERT_UNKNOWN_CA] tlsv1 alert unknown ca (_ssl.c:1032) attempting to ignore so the rest of the tests can run . …[+29 chars]
- **14** t+71.9 [1.654/21.4] 9141tok
  - $ timeout 100 python -m pytest tests/test_lowlevel.py -x -q -p no:cacheprovider
  - → exit=0: .................... [100%] 20 passed in 20.10s [stderr] [2026-09-28 13:46:43,678] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json.
- **15** t+95.0 [0.694/0.0] 9302tok
  - $ git status --short && git diff --stat
  - → exit=0: M src/requests/exceptions.py src/requests/exceptions.py | 2 ++ 1 file changed, 2 insertions(+)
- **16** t+95.7 [0.331/0.0] 9401tok
  - submit_patch()
  - → ok: {'patch_size': 511, 'files_changed': 1}
- **17** t+96.0 [6.212/None] 9451tok fin=stop {no-tool-call}
  - thought: The issue was that `requests.exceptions.JSONDecodeError` was not correctly serializable using `pickle` because its Method Resolution Order (MRO) caused the `__reduce__` method of `InvalidJSONError` (or its parents) to be called instead of the one from `CompatJSONDecodeError` (which is typically `json.JSONDecodeError`). This resulted in missing arguments during deserialization,  …[+714 chars]
  - (no tool call)
  - → text: 
