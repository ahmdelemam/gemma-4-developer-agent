# requests_6629 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail), edit-failures x4, no-tests-after-last-edit
- budget: tool calls counted 11 / emitted 13 (malformed 0) · LLM calls 14 · wall 86.8s (LLM 46.9s, tools 0.7s)
- context: max prompt 8897 tok · max completion 341 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 2 · edits 1/5 ok · tests run 0 (0 after last edit) · max identical streak 1
- visible reasoning in 1/14 responses · agent tool results with env errors: 0
- command mix: edit_file=5, write-scratch=2, read_file=2, view=1, compile=1, get_status=1, submit_patch=1
- files: gold ['src/requests/exceptions.py'] (+10/-0) · agent ['src/requests/exceptions.py'] (+3/-0)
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
- **0** t+0.0 [6.025/0.2] 3856tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import pickle import json from requests.exceptions import JSONDecodeError try: # Create a JSONDecodeError # JSONDecodeError(msg, doc, pos) exc = JSONDecodeError("Expecting value", "invalid json", 0) # Pickle and unpickle pickled = pickle.dumps(exc) unpickled = pickle.loads(pickled) print("Successfully pickled an …[+259 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_05d297d7-39f_p9dwiiio/tmp/repro.py", line 12, in <module> unpickled = pickle.loads(pickled) File "/tmp/swegemma_sandbox_05d297d7-39f_p9dwiiio/workspace/src/requests/exceptions.py", line 41, in __init__ CompatJSONDecodeError.__init__(self, *args) ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^ TypeError: JSONDecodeError.__init__() missing 2 required positional arguments: 'doc' and 'pos' [exit=1] Failed: J …[+28 chars]
- **1** t+6.3 [0.848/0.0] 4507tok
  - read src/requests/exceptions.py
  - → ok: 141 lines
- **2** t+7.1 [7.99/0.0] 5925tok {tool-error}
  - edit src/requests/exceptions.py old=12L/562c new=15L/643c
  - → error: FileEditError: Failed to replace: old_string not found. Ensure you're not escaping content incorrectly and check whitespace, indentation, and context.
- **3** t+15.1 [1.069/0.0] 6329tok
  - read src/requests/exceptions.py L30-45
  - → ok: 16 lines
- **4** t+16.2 [7.469/0.0] 6615tok {tool-error, repeat#2}
  - edit src/requests/exceptions.py old=12L/562c new=15L/643c
  - → error: FileEditError: Failed to replace: old_string not found. Ensure you're not escaping content incorrectly and check whitespace, indentation, and context.
- **5** t+23.7 [3.315/0.0] 7019tok {tool-error}
  - edit src/requests/exceptions.py old=4L/157c new=7L/238c
  - → error: FileEditError: Failed to replace: old_string not found. Ensure you're not escaping content incorrectly and check whitespace, indentation, and context.
- **6** t+27.0 [1.052/0.0] 7231tok
  - $ cat -A src/requests/exceptions.py | sed -n '30,45p'
  - → exit=0: $ class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError):$ """Couldn't decode the text into json"""$ $ def __init__(self, *args, **kwargs):$ """$ Construct the JSONDecodeError instance first with all$ args. Then use it's args to construct the IOError so that$ the json specific args aren't used as IOError specific args$ and the error message from JSONDecodeError is preserved.$ """$ CompatJSONDecodeError.__init__(self, *args)$ InvalidJSONError.__init__(self, *self.args, …[+51 chars]
- **7** t+28.1 [3.356/0.0] 7488tok {tool-error, repeat#2}
  - edit src/requests/exceptions.py old=4L/157c new=7L/238c
  - → error: FileEditError: Failed to replace: old_string not found. Ensure you're not escaping content incorrectly and check whitespace, indentation, and context.
- **8** t+31.4 [3.191/0.0] 7700tok
  - edit src/requests/exceptions.py old=4L/151c new=7L/232c
  - → ok: occurrences=1 strategy=exact
- **9** t+34.7 [1.085/0.3] 8028tok {tool-error}
  - $ python3 -m py_compile src/requests/exceptions.py && python3 /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_05d297d7-39f_p9dwiiio/tmp/repro.py", line 17, in <module> assert exc == unpickled ^^^^^^^^^^^^^^^^ AssertionError [exit=1] Successfully pickled and unpickled JSONDecodeError Original: Expecting value: line 1 column 1 (char 0) Unpickled: Expecting value: line 1 column 1 (char 0) Failed: Traceback (most recent call last): File "/tmp/swegemma_sandbox_05d297d7-39f_p9dwiiio/tmp/repro.py", line 17, in <mod …[+27 chars]
- **10** t+36.0 [5.657/0.2] 8343tok
  - $ cat > /tmp/repro.py <<'EOF' import pickle import json from requests.exceptions import JSONDecodeError try: # Create a JSONDecodeError # JSONDecodeError(msg, doc, pos) exc = JSONDecodeError("Expecting value", "invalid json", 0) # Pickle and unpickle pickled = pickle.dumps(exc) unpickled = pickle.loads(pickled) print("Successfully pickled an …[+366 chars]
  - → exit=0: Successfully pickled and unpickled JSONDecodeError Original: Expecting value: line 1 column 1 (char 0) Unpickled: Expecting value: line 1 column 1 (char 0) Strings match!
- **11** t+41.9 [0.309/0.0] 8684tok
  - get_status()
  - → ok: {'tool_calls_used': 11, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 29, 'max_tool_calls': 40, 'time_seconds_remaining': 317.8170561609995, 'max_time_minutes': 6, 'agent_elapsed_seconds': 42.18294492200039, 'max_turns': 60, 'command_timeout_seconds': 120}
- **12** t+42.2 [0.369/0.0] 8847tok
  - submit_patch()
  - → ok: {'patch_size': 542, 'files_changed': 1}
- **13** t+42.6 [5.198/None] 8897tok fin=stop {no-tool-call}
  - thought: The issue was that `requests.exceptions.JSONDecodeError` was not correctly deserializable when using `pickle`. This was due to the Method Resolution Order (MRO) causing the wrong `__reduce__` method to be called during pickling, which resulted in missing arguments during unpickling. I fixed this by explicitly defining the `__reduce__` method in `JSONDecodeError` to call the `__ …[+518 chars]
  - (no tool call)
  - → text: 
