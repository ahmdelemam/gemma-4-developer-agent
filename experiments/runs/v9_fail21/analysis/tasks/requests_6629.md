# requests_6629 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail), undeclared-tool-call
- budget: tool calls counted 13 / emitted 14 (malformed 0) · LLM calls 15 · wall 153.8s (LLM 62.1s, tools 52.1s)
- context: max prompt 11806 tok · max completion 672 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 10 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 0 · scratch scripts written before the first edit 5
- visible reasoning in 1/15 responses · agent tool results with env errors: 0
- command mix: write-scratch=6, read_file=2, run_skill_script=1, view=1, search=1, edit=1, test=1, submit_patch=1
- files: gold ['src/requests/exceptions.py'] (+10/-0) · agent ['src/requests/exceptions.py'] (+2/-0)
  - `src/requests/exceptions.py`: first seen call 1, read 2, edited 10, in patch True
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
- **0** t+0.0 [3.185/0.2] 5208tok {undeclared-tool}
  - run_skill_script({"args": ["\"JSONDecodeError\""], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 19 source files, 15 test files (paths relative to the repo root); terms: decode, error, json, jsondecodeerror\nSource files (best first; similar scores = equally likely, …[+1664 chars]
- **1** t+3.4 [14.807/0.3] 5982tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import pickle import json from requests.exceptions import JSONDecodeError try: # We need to instantiate JSONDecodeError. # According to json.JSONDecodeError, it takes (msg, doc, pos) # requests.exceptions.JSONDecodeError might have a different signature or # wrap it. Let's try to create one. # In requests, JSONDecodeError …[+1866 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_1b73e8da-5d7_ztafzgu9/tmp/repro.py", line 55, in <module> loaded = pickle.loads(dumped) File "/tmp/swegemma_sandbox_1b73e8da-5d7_ztafzgu9/workspace/src/requests/exceptions.py", line 41, in __init__ CompatJSONDecodeError.__init__(self, *args) ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^ TypeError: JSONDecodeError.__init__() missing 2 required positional arguments: 'doc' and 'pos' [exit=1] Instantiated: …[+28 chars]
- **2** t+18.5 [1.474/0.0] 7076tok
  - read src/requests/exceptions.py L26-106
  - → ok: 81 lines
- **3** t+20.0 [1.257/0.0] 7805tok
  - read src/requests/compat.py L1-81
  - → ok: 79 lines
- **4** t+21.3 [1.161/0.0] 8379tok
  - $ sed -n '30,42p' src/requests/exceptions.py
  - → exit=0: class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): """Couldn't decode the text into json""" def __init__(self, *args, **kwargs): """ Construct the JSONDecodeError instance first with all args. Then use it's args to construct the IOError so that the json specific args aren't used as IOError specific args and the error message from JSONDecodeError is preserved. """ CompatJSONDecodeError.__init__(self, *args) InvalidJSONError.__init__(self, *self.args, **kwargs)
- **5** t+22.4 [0.845/0.0] 8593tok
  - $ grep -n "CompatJSONDecodeError" src/requests/exceptions.py
  - → exit=0: 9:from .compat import JSONDecodeError as CompatJSONDecodeError 31:class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): 41: CompatJSONDecodeError.__init__(self, *args)
- **6** t+23.3 [4.459/0.2] 8709tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import pickle from requests.exceptions import JSONDecodeError try: # JSONDecodeError(msg, doc, pos) err = JSONDecodeError("msg", "doc", 0) print(f"Instantiated: {err}") dumped = pickle.dumps(err) print("Pickled successfully") loaded = pickle.loads(dumped) print("Unpickled successfully") print(f"Loaded: {load …[+154 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_1b73e8da-5d7_ztafzgu9/tmp/repro.py", line 12, in <module> loaded = pickle.loads(dumped) File "/tmp/swegemma_sandbox_1b73e8da-5d7_ztafzgu9/workspace/src/requests/exceptions.py", line 41, in __init__ CompatJSONDecodeError.__init__(self, *args) ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^ TypeError: JSONDecodeError.__init__() missing 2 required positional arguments: 'doc' and 'pos' [exit=1] Instantiated: …[+28 chars]
- **7** t+28.0 [4.373/0.2] 9326tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import pickle from requests.exceptions import JSONDecodeError try: err = JSONDecodeError("msg", "doc", 0) print(f"Instantiated: {err}") dumped = pickle.dumps(err) print(f"Pickled bytes: {dumped}") loaded = pickle.loads(dumped) print("Unpickled successfully") except Exception as e: print(f"Error: {e}") i …[+90 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_1b73e8da-5d7_ztafzgu9/tmp/repro.py", line 11, in <module> loaded = pickle.loads(dumped) File "/tmp/swegemma_sandbox_1b73e8da-5d7_ztafzgu9/workspace/src/requests/exceptions.py", line 41, in __init__ CompatJSONDecodeError.__init__(self, *args) ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^ TypeError: JSONDecodeError.__init__() missing 2 required positional arguments: 'doc' and 'pos' [exit=1] Instantiated: …[+28 chars]
- **8** t+32.5 [4.95/0.2] 10214tok
  - $ cat > /tmp/repro.py <<'EOF' import pickle import json from requests.exceptions import JSONDecodeError # Let's see what json.JSONDecodeError.__reduce__ does try: err = json.JSONDecodeError("msg", "doc", 0) print(f"json.JSONDecodeError reduce: {err.__reduce__()}") except Exception as e: print(f"Error: {e}") try: req_err = JSONDecodeError("msg", "doc", 0) pri …[+158 chars]
  - → exit=0: json.JSONDecodeError reduce: (<class 'json.decoder.JSONDecodeError'>, ('msg', 'doc', 0)) requests.exceptions.JSONDecodeError reduce: (<class 'requests.exceptions.JSONDecodeError'>, ('msg: line 1 column 1 (char 0)',), {'msg': 'msg', 'doc': 'doc', 'pos': 0, 'end': None, 'lineno': 1, 'colno': 1, 'endlineno': None, 'endcolno': None, 'response': None, 'request': None})
- **9** t+37.7 [7.154/0.2] 10568tok
  - $ cat > /tmp/repro.py <<'EOF' import pickle import json from requests.exceptions import JSONDecodeError try: req_err = JSONDecodeError("msg", "doc", 0) # The issue says: "By specifying in the class which parent __reduce__ method should be called, the bug is fixed" # Let's try to manually call CompatJSONDecodeError.__reduce__(req_err) from requests.exceptions …[+628 chars]
  - → exit=0: CompatJSONDecodeError.__reduce__: (<class 'requests.exceptions.JSONDecodeError'>, ('msg', 'doc', 0, None))
- **10** t+45.0 [6.682/0.1] 10939tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): """Couldn't decode the text into json""" def __init__(self, *args, **kwargs): OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): """Couldn't decode the text into json""" __reduce__ = CompatJSONDecodeError.__reduce__ …[+436 chars]
  - → exit=0: edited, compiles
- **11** t+51.8 [4.382/0.2] 11265tok
  - $ cat > /tmp/repro.py <<'EOF' import pickle from requests.exceptions import JSONDecodeError try: err = JSONDecodeError("msg", "doc", 0) print(f"Instantiated: {err}") dumped = pickle.dumps(err) print("Pickled successfully") loaded = pickle.loads(dumped) print("Unpickled successfully") print(f"Loaded: {loaded}") except Exception as e: …[+117 chars]
  - → exit=0: Instantiated: msg: line 1 column 1 (char 0) Pickled successfully Unpickled successfully Loaded: msg: line 1 column 1 (char 0)
- **12** t+56.3 [0.926/50.5] 11522tok {undeclared-tool}
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: src/requests/exceptions.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nInstantiated: msg: line 1 column 1 (char 0)\nPickled successfully\nUnpickled successfully\nLoaded: m …[+295 chars]
- **13** t+107.8 [0.459/0.0] 11761tok
  - submit_patch()
  - → ok: {'patch_size': 511, 'files_changed': 1}
- **14** t+108.3 [5.95/None] 11806tok fin=stop {no-tool-call}
  - thought: The issue was that `requests.exceptions.JSONDecodeError` was not properly serializable with `pickle` because it didn't use the `__reduce__` method of its parent `CompatJSONDecodeError` (which is an alias for `json.JSONDecodeError`). This caused `pickle.loads` to fail with a `TypeError` due to missing arguments during instantiation. I fixed this by explicitly assigning `__reduce …[+625 chars]
  - (no tool call)
  - → text: 
