# requests_6629 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail)
- budget: tool calls counted 23 / emitted 24 (malformed 0) · LLM calls 25 · wall 187.9s (LLM 90.4s, tools 57.8s)
- context: max prompt 13875 tok · max completion 402 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 16 · edits 1/1 ok · tests run 2 (2 after last edit) · max identical streak 2
- near-duplicate consecutive calls 2 · scratch scripts written before the first edit 13
- visible reasoning in 1/25 responses · agent tool results with env errors: 0
- command mix: write-scratch=14, search=2, read_file=2, test=2, edit=1, compile=1, git-status=1, submit_patch=1
- files: gold ['src/requests/exceptions.py'] (+10/-0) · agent ['src/requests/exceptions.py'] (+3/-0)
  - `src/requests/exceptions.py`: first seen call 0, read 1, edited 16, in patch True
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
index e1cedf88..b311e1ee 100644
--- a/src/requests/exceptions.py
+++ b/src/requests/exceptions.py
@@ -41,6 +41,9 @@ class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError):
         CompatJSONDecodeError.__init__(self, *args)
         InvalidJSONError.__init__(self, *self.args, **kwargs)
 
+    def __reduce__(self):
+        return CompatJSONDecodeError.__reduce__(self)
+
 
 class HTTPError(RequestException):
     """An HTTP error occurred."""

```
## Hidden-test failure excerpt
```text
>       with pytest.raises(exception):
E       Failed: DID NOT RAISE <class 'requests.exceptions.InvalidURL'>
tests/test_requests.py:2707: Failed
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [2.54/0.0] 4409tok
  - $ grep -rn "JSONDecodeError" src/requests/exceptions.py
  - → exit=0: 9:from .compat import JSONDecodeError as CompatJSONDecodeError 31:class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): 36: Construct the JSONDecodeError instance first with all 39: and the error message from JSONDecodeError is preserved. 41: CompatJSONDecodeError.__init__(self, *args)
- **1** t+2.6 [0.903/0.0] 4558tok
  - read src/requests/exceptions.py L1-50
  - → ok: 50 lines
- **2** t+3.5 [6.492/0.3] 5170tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import pickle import requests import json try: # Trigger a JSONDecodeError requests.exceptions.JSONDecodeError("Expecting value", "invalid json", 0) except Exception as e: # We want to test if this exception can be pickled and unpickled # But we need an actual instance of requests.exceptions.JSONDecodeError pass # Manually creat …[+613 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_aa1568a2-9f5_n3uynb53/tmp/repro.py", line 15, in <module> raise requests.exceptions.JSONDecodeError("Expecting value", "invalid json", 0) requests.exceptions.JSONDecodeError: Expecting value: line 1 column 1 (char 0) During handling of the above exception, another exception occurred: Traceback (most recent call last): File "/tmp/swegemma_sandbox_aa1568a2-9f5_n3uynb53/tmp/repro.py", line 27, in <modul …[+29 chars]
- **3** t+10.3 [4.241/0.2] 6278tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import pickle import requests import json try: raise requests.exceptions.JSONDecodeError("Expecting value", "invalid json", 0) except requests.exceptions.JSONDecodeError as e: print("Original exception created") try: pickled = pickle.dumps(e) print("Pickled successfully") unpickled = pickle.loads(pickled) …[+163 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_aa1568a2-9f5_n3uynb53/tmp/repro.py", line 6, in <module> raise requests.exceptions.JSONDecodeError("Expecting value", "invalid json", 0) requests.exceptions.JSONDecodeError: Expecting value: line 1 column 1 (char 0) During handling of the above exception, another exception occurred: Traceback (most recent call last): File "/tmp/swegemma_sandbox_aa1568a2-9f5_n3uynb53/tmp/repro.py", line 16, in <module …[+29 chars]
- **4** t+14.7 [4.455/0.2] 7262tok
  - $ cat > /tmp/repro_debug.py <<'EOF' import pickle import requests import json try: e = requests.exceptions.JSONDecodeError("Expecting value", "invalid json", 0) print(f"Exception created: {e}") print(f"Exception args: {e.args}") pickled = pickle.dumps(e) print(f"Pickled bytes: {pickled}") unpickled = pickle.loads(pickled) print(f"Unpickled successfull …[+120 chars]
  - → exit=0: Exception created: Expecting value: line 1 column 1 (char 0) Exception args: ('Expecting value: line 1 column 1 (char 0)',) Pickled bytes: b'\x80\x04\x95\xe1\x00\x00\x00\x00\x00\x00\x00\x8c\x13requests.exceptions\x94\x8c\x0fJSONDecodeError\x94\x93\x94\x8c)Expecting value: line 1 column 1 (char 0)\x94\x85\x94R\x94}\x94(\x8c\x03msg\x94\x8c\x0fExpecting value\x94\x8c\x03doc\x94\x8c\x0cinvalid json\x94\x8c\x03pos\x94K\x00\x8c\x03end\x94N\x8c\x06lineno\x94K\x01\x8c\x05colno\x94K\x …[+211 chars]
- **5** t+19.3 [2.138/0.2] 8010tok
  - $ cat > /tmp/repro_debug_mro.py <<'EOF' import requests print(f"MRO: {requests.exceptions.JSONDecodeError.__mro__}") EOF python3 /tmp/repro_debug_mro.py
  - → exit=0: MRO: (<class 'requests.exceptions.JSONDecodeError'>, <class 'requests.exceptions.InvalidJSONError'>, <class 'requests.exceptions.RequestException'>, <class 'OSError'>, <class 'simplejson.errors.JSONDecodeError'>, <class 'ValueError'>, <class 'Exception'>, <class 'BaseException'>, <class 'object'>)
- **6** t+21.7 [2.211/0.2] 8208tok
  - $ cat > /tmp/repro_reduce.py <<'EOF' import pickle import requests from requests.exceptions import JSONDecodeError e = JSONDecodeError("Expecting value", "invalid json", 0) print(f"Reduce result: {e.__reduce__()}") EOF python3 /tmp/repro_reduce.py
  - → exit=0: Reduce result: (<class 'requests.exceptions.JSONDecodeError'>, ('Expecting value: line 1 column 1 (char 0)',), {'msg': 'Expecting value', 'doc': 'invalid json', 'pos': 0, 'end': None, 'lineno': 1, 'colno': 1, 'endlineno': None, 'endcolno': None, 'response': None, 'request': None})
- **7** t+24.1 [4.126/0.2] 8434tok
  - $ cat > /tmp/repro_reduce_parent.py <<'EOF' import requests from requests.exceptions import JSONDecodeError import simplejson e = JSONDecodeError("Expecting value", "invalid json", 0) # The issue says the __reduce__ method called is not the one from the JSON library parent. # Let's see what simplejson.errors.JSONDecodeError.__reduce__ would do. # Actually, let's just try to call …[+180 chars]
  - → exit=0: Parent reduce: (<class 'requests.exceptions.JSONDecodeError'>, ('Expecting value', 'invalid json', 0, None))
- **8** t+28.4 [4.944/0.2] 8683tok
  - $ cat > /tmp/repro_reduce_parent.py <<'EOF' import requests from requests.exceptions import JSONDecodeError import simplejson e = JSONDecodeError("Expecting value", "invalid json", 0) # The issue says the __reduce__ method called is not the one from the JSON library parent. # Let's see what simplejson.errors.JSONDecodeError.__reduce__ would do. # Actually, let's just try to call …[+321 chars]
  - → exit=0: Parent reduce: (<class 'requests.exceptions.JSONDecodeError'>, ('Expecting value', 'invalid json', 0, None))
  - ⟳ identical call and result repeated 1 more time(s): calls 9–9
- **10** t+38.7 [3.689/0.2] 9251tok
  - $ cat > /tmp/repro_reduce_parent.py <<'EOF' import requests from requests.exceptions import JSONDecodeError import simplejson e = JSONDecodeError("Expecting value", "invalid json", 0) # Let's see what the actual __reduce__ of e returns print(f"Actual reduce: {e.__reduce__()}") # Let's see what simplejson.errors.JSONDecodeError.__reduce__ returns when called on e print(f"Simplejs …[+102 chars]
  - → exit=0: Actual reduce: (<class 'requests.exceptions.JSONDecodeError'>, ('Expecting value: line 1 column 1 (char 0)',), {'msg': 'Expecting value', 'doc': 'invalid json', 'pos': 0, 'end': None, 'lineno': 1, 'colno': 1, 'endlineno': None, 'endcolno': None, 'response': None, 'request': None}) Simplejson reduce: (<class 'requests.exceptions.JSONDecodeError'>, ('Expecting value', 'invalid json', 0, None))
- **11** t+42.6 [7.257/0.2] 9574tok
  - $ cat > /tmp/repro_reduce_parent.py <<'EOF' import requests from requests.exceptions import JSONDecodeError import simplejson e = JSONDecodeError("Expecting value", "invalid json", 0) # The issue says: "By specifying in the class which parent __reduce__ method should be called, the bug is fixed" # Let's try to implement that and see if it fixes the repro. class FixedJSONDecodeE …[+658 chars]
  - → exit=0: Pickled successfully Unpickled successfully Unpickled args: ('Expecting value: line 1 column 1 (char 0)',)
- **12** t+50.0 [5.174/0.2] 9959tok
  - $ cat > /tmp/repro_reduce_parent.py <<'EOF' import requests from requests.exceptions import JSONDecodeError import simplejson import pickle e = JSONDecodeError("Expecting value", "invalid json", 0) print(f"Original reduce: {e.__reduce__()}") class FixedJSONDecodeError(JSONDecodeError): def __reduce__(self): return simplejson.errors.JSONDecodeError.__reduce__(self) …[+343 chars]
  - → exit=0: Original reduce: (<class 'requests.exceptions.JSONDecodeError'>, ('Expecting value: line 1 column 1 (char 0)',), {'msg': 'Expecting value', 'doc': 'invalid json', 'pos': 0, 'end': None, 'lineno': 1, 'colno': 1, 'endlineno': None, 'endcolno': None, 'response': None, 'request': None}) Fixed reduce: (<class '__main__.FixedJSONDecodeError'>, ('Expecting value', 'invalid json', 0, None)) Unpickled successfully
- **13** t+55.4 [4.985/0.2] 10356tok
  - $ cat > /tmp/repro_reduce_parent.py <<'EOF' import requests from requests.exceptions import JSONDecodeError import simplejson import pickle # The original JSONDecodeError e = JSONDecodeError("Expecting value", "invalid json", 0) try: pickled = pickle.dumps(e) unpickled = pickle.loads(pickled) print("Unpickled successfully") except Exception as err: print(f"Unpick …[+323 chars]
  - → exit=0: Unpickled failed: JSONDecodeError.__init__() missing 2 required positional arguments: 'doc' and 'pos'
- **14** t+60.5 [4.547/0.2] 10636tok
  - $ cat > /tmp/repro_reduce_parent.py <<'EOF' import requests from requests.exceptions import JSONDecodeError import simplejson import pickle # Let's monkeypatch requests.exceptions.JSONDecodeError.__reduce__ def fixed_reduce(self): return simplejson.errors.JSONDecodeError.__reduce__(self) requests.exceptions.JSONDecodeError.__reduce__ = fixed_reduce e = JSONDecodeError("Exp …[+254 chars]
  - → exit=0: Unpickled successfully
- **15** t+65.3 [0.902/0.0] 10877tok
  - read src/requests/exceptions.py L30-45
  - → ok: 16 lines
- **16** t+66.2 [9.45/0.1] 11163tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' def __init__(self, *args, **kwargs): """ Construct the JSONDecodeError instance first with all args. Then use it's args to construct the IOError so that the json specific args aren't used as IOError specific args and the error message from JSONDecodeError is preserved. """ CompatJSONDecod …[+980 chars]
  - → exit=0: edited
- **17** t+75.7 [0.713/0.1] 11609tok
  - $ python -m py_compile src/requests/exceptions.py
  - → exit=0: 
- **18** t+76.5 [4.812/0.2] 11677tok
  - $ cat > /tmp/repro.py <<'EOF' import pickle import requests import json try: raise requests.exceptions.JSONDecodeError("Expecting value", "invalid json", 0) except requests.exceptions.JSONDecodeError as e: print("Original exception created") try: pickled = pickle.dumps(e) print("Pickled successfully") unpickled = pickle.loads(pickled) …[+266 chars]
  - → exit=0: Original exception created Pickled successfully Unpickled successfully Unpickled type: <class 'requests.exceptions.JSONDecodeError'> Unpickled args: ('Expecting value: line 1 column 1 (char 0)',)
- **19** t+81.5 [0.761/0.0] 11977tok
  - $ grep -rln "JSONDecodeError" tests | head -3
  - → exit=0: tests/test_requests.py tests/test_lowlevel.py
- **20** t+82.3 [1.346/33.2] 12065tok {tool-error}
  - $ timeout 100 sh -c 'python /tmp/repro.py; python -m pytest tests/test_requests.py -x -q -p no:cacheprovider'
  - → error: CommandError: [2026-09-30 18:36:52,379] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json. 127.0.0.1 - - [30/Sep/2026 18:36:53] "GET /get HTTP/1.1" 200 278 [exit=1] Original exception created Pickled successfully Unpickled successfully Unpickled type: <class 'requests.exceptions.JSONDecodeError'> Unpickled args: ('Expecting value: line 1 column 1 (char 0)',) ............................................. …[+29 chars]
- **21** t+116.9 [2.199/21.5] 13495tok
  - $ timeout 100 sh -c 'python /tmp/repro.py; python -m pytest tests/test_lowlevel.py -x -q -p no:cacheprovider'
  - → exit=0: Original exception created Pickled successfully Unpickled successfully Unpickled type: <class 'requests.exceptions.JSONDecodeError'> Unpickled args: ('Expecting value: line 1 column 1 (char 0)',) .................... [100%] 20 passed in 20.10s [stderr] [2026-09-30 18:37:27,797] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json.
- **22** t+140.6 [0.76/0.0] 13726tok
  - $ git status --short && git diff --stat
  - → exit=0: M src/requests/exceptions.py src/requests/exceptions.py | 3 +++ 1 file changed, 3 insertions(+)
- **23** t+141.4 [0.365/0.0] 13825tok
  - submit_patch()
  - → ok: {'patch_size': 524, 'files_changed': 1}
- **24** t+141.8 [6.407/None] 13875tok fin=stop {no-tool-call}
  - thought: The issue was that `requests.exceptions.JSONDecodeError` was not properly serializable using `pickle`. This occurred because the class's Method Resolution Order (MRO) caused the `__reduce__` method from a parent class to be bypassed or behave incorrectly, leading to missing arguments during deserialization. I fixed this by explicitly defining the `__reduce__` method in `request …[+739 chars]
  - (no tool call)
  - → text: 
