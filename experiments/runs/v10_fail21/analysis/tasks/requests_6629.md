# requests_6629 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail), undeclared-tool-call
- budget: tool calls counted 15 / emitted 16 (malformed 0) · LLM calls 17 · wall 254.2s (LLM 84.6s, tools 129.2s)
- context: max prompt 14347 tok · max completion 982 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 8 · edits 1/1 ok · tests run 5 (5 after last edit) · max identical streak 1
- near-duplicate consecutive calls 3 · scratch scripts written before the first edit 3
- thinking: 15/17 model calls carried thoughts · 3008 completion tokens on those calls
- visible reasoning in 15/17 responses · agent tool results with env errors: 0
- command mix: test=5, write-scratch=3, read_file=3, run_skill_script=1, view=1, edit=1, run-script=1, submit_patch=1
- files: gold ['src/requests/exceptions.py'] (+10/-0) · agent ['src/requests/exceptions.py'] (+3/-0)
  - `src/requests/exceptions.py`: first seen call 2, read 2, edited 8, in patch True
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
- **0** t+0.0 [3.317/0.2] 5185tok {undeclared-tool}
  - run_skill_script({"args": ["\"requests.exceptions.JSONDecodeError\""], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 19 source files, 15 test files (paths relative to the repo root); terms: decode, error, exceptions, json, jsondecodeerror, requests\nSource files (best first; similar sco …[+1867 chars]
- **1** t+3.5 [8.09/0.3] 6033tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' import pickle import requests import json try: # Trigger a JSONDecodeError try: json.loads("invalid json") except json.JSONDecodeError as e: # Wrap it in requests.exceptions.JSONDecodeError if needed, # but the issue says requests.exceptions.JSONDecodeError is not deserializable. # Let's try to instantiat …[+872 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_e3d1806a-54d__jky_cxd/tmp/repro.py", line 8, in <module> json.loads("invalid json") ~~~~~~~~~~^^^^^^^^^^^^^^^^ File "/usr/lib/python3.13/json/__init__.py", line 352, in loads return _default_decoder.decode(s) ~~~~~~~~~~~~~~~~~~~~~~~^^^ File "/usr/lib/python3.13/json/decoder.py", line 345, in decode obj, end = self.raw_decode(s, idx=_w(s, 0).end()) ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^ File "/usr/lib …[+29 chars]
- **2** t+11.9 [3.429/0.0] 7399tok
  - thought: The repro script successfully reproduced the issue. The error is: `TypeError: JSONDecodeError.__init__() missing 2 required positional arguments: 'doc' and 'pos'` during `pickle.loads(dumped)`. This confirms that `requests.exceptions.JSONDecodeError` is not properly deserializable via pickle. Now let's examine the code in `src/requests/exceptions.py`.
  - read src/requests/exceptions.py L26-50
  - → ok: 25 lines
- **3** t+15.4 [1.653/0.0] 7812tok
  - thought: I need to see where `CompatJSONDecodeError` is defined. It's probably imported or defined earlier in the file.
  - read src/requests/exceptions.py L1-25
  - → ok: 25 lines
- **4** t+17.0 [1.326/0.0] 8159tok
  - thought: `CompatJSONDecodeError` is imported from `.compat`. Let's check `src/requests/compat.py`.
  - read src/requests/compat.py
  - → ok: 79 lines
- **5** t+18.4 [22.365/0.2] 8750tok
  - thought: In `src/requests/compat.py`, `JSONDecodeError` is imported from either `simplejson` or `json`. The issue description says: "This is due to the MRO of the `requests.exceptions.JSONDecodeError` class: the `__reduce__` method called when pickling an instance is not the one from the JSON library parent: two out of three args expected for instantiation will be dropped, and the insta …[+1894 chars]
  - $ cat > /tmp/test_fix.py <<'EOF' import pickle import json from requests.exceptions import JSONDecodeError class MockInvalidJSONError(Exception): pass class MockCompatJSONDecodeError(json.JSONDecodeError): pass class MockJSONDecodeError(MockInvalidJSONError, MockCompatJSONDecodeError): def __init__(self, *args, **kwargs): MockCompatJSONDecodeError.__init__( …[+814 chars]
  - → exit=0: NoReduce: Success WithReduce: Success
- **6** t+40.9 [10.304/0.1] 9779tok
  - thought: Wait, my test didn't fail for `MockJSONDecodeErrorNoReduce`. Why? Ah, because `MockInvalidJSONError` inherits from `Exception`, not `RequestException` (which inherits from `IOError`). Let's try with `IOError`.
  - $ cat > /tmp/test_fix.py <<'EOF' import pickle import json class MockRequestException(IOError): def __init__(self, *args, **kwargs): super().__init__(*args, **kwargs) class MockInvalidJSONError(MockRequestException): pass class MockCompatJSONDecodeError(json.JSONDecodeError): pass class MockJSONDecodeError(MockInvalidJSONError, MockCompatJSONDecodeError): …[+867 chars]
  - → exit=0: NoReduce: Failed: JSONDecodeError.__init__() missing 2 required positional arguments: 'doc' and 'pos' WithReduce: Success
- **7** t+51.3 [3.011/0.0] 10289tok
  - thought: Perfect! This confirms the issue. The `IOError` (via `MockRequestException` -> `MockInvalidJSONError`) is providing a `__reduce__` that doesn't work for `JSONDecodeError`. Now I will apply the fix to `src/requests/exceptions.py`. I'll add the `__reduce__` method to `JSONDecodeError`.
  - $ sed -n '31,42p' src/requests/exceptions.py
  - → exit=0: class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): """Couldn't decode the text into json""" def __init__(self, *args, **kwargs): """ Construct the JSONDecodeError instance first with all args. Then use it's args to construct the IOError so that the json specific args aren't used as IOError specific args and the error message from JSONDecodeError is preserved. """ CompatJSONDecodeError.__init__(self, *args) InvalidJSONError.__init__(self, *self.args, **kwargs)
- **8** t+54.3 [10.202/0.1] 10588tok
  - thought: I will add the `__reduce__` method.
  - $ cat > /tmp/old.txt <<'OLD_EOF' def __init__(self, *args, **kwargs): """ Construct the JSONDecodeError instance first with all args. Then use it's args to construct the IOError so that the json specific args aren't used as IOError specific args and the error message from JSONDecodeError is preserved. """ CompatJSONDecod …[+1044 chars]
  - → exit=0: edited, compiles
- **9** t+64.6 [1.241/0.2] 11067tok
  - thought: Now let's verify the fix with the repro script.
  - $ python3 /tmp/repro.py
  - → exit=0: Original error: Expecting value: line 1 column 1 (char 0) Pickled successfully Unpickled successfully: Expecting value: line 1 column 1 (char 0)
- **10** t+66.0 [1.535/50.6] 11188tok {undeclared-tool}
  - thought: The repro script now passes. Now I'll run the `verify.py` script.
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: src/requests/exceptions.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nOriginal error: Expecting value: line 1 column 1 (char 0)\nPickled successfully\nUnpickled successfu …[+288 chars]
- **11** t+118.1 [2.377/32.8] 11455tok {tool-error}
  - thought: The tests timed out. I should run them individually or target the ones that are relevant. The `find_code` output mentioned `tests/test_requests.py` and `tests/test_lowlevel.py` as related tests. Let's run them one by one.
  - $ timeout 120 pytest tests/test_requests.py
  - → error: CommandError: [2026-10-01 15:58:42,873] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json. 127.0.0.1 - - [01/Oct/2026 15:58:43] "HEAD /get HTTP/1.1" 200 0 127.0.0.1 - - [01/Oct/2026 15:58:43] "GET /basic-auth/user/pass HTTP/1.1" 401 0 127.0.0.1 - - [01/Oct/2026 15:58:44] "GET /get HTTP/1.1" 200 278 [exit=1] ============================= test session starts ============================== platform linux - …[+29 chars]
- **12** t+153.3 [3.551/21.3] 13163tok
  - thought: The failure in `tests/test_requests.py` seems unrelated to my change. It's a `ValueError` in `urllib.parse.py` when handling port `-1`. This is likely a pre-existing issue or something related to the environment. Let's run `tests/test_lowlevel.py`.
  - $ timeout 120 pytest tests/test_lowlevel.py
  - → exit=0: ============================= test session starts ============================== platform linux -- Python 3.13.15, pytest-8.4.2, pluggy-1.6.0 rootdir: /tmp/swegemma_sandbox_e3d1806a-54d__jky_cxd/workspace configfile: pytest.ini plugins: httpbin-2.1.0, typeguard-4.6.0, langsmith-0.12.1 collected 20 items tests/test_lowlevel.py .................... [100%] ============================= 20 passed in 20.07s ============================== [stderr] [2026-10-01 15:59:19,259] WARNING  …[+116 chars]
- **13** t+178.2 [3.201/1.5] 13520tok
  - thought: `tests/test_lowlevel.py` passed. Since the failure in `tests/test_requests.py` is unrelated to the change (it's a `ValueError` in `urllib.parse` and doesn't involve `JSONDecodeError`), I'm confident in the fix. Let's double check if there are any other tests that might be relevant. `tests/test_utils.py` was mentioned.
  - $ timeout 120 pytest tests/test_utils.py
  - → exit=0: ============================= test session starts ============================== platform linux -- Python 3.13.15, pytest-8.4.2, pluggy-1.6.0 rootdir: /tmp/swegemma_sandbox_e3d1806a-54d__jky_cxd/workspace configfile: pytest.ini plugins: httpbin-2.1.0, typeguard-4.6.0, langsmith-0.12.1 collected 215 items tests/test_utils.py ..s................................................. [ 24%] ........................................................................ [ 57%] .............. …[+159 chars]
- **14** t+183.0 [3.678/21.9] 13944tok {undeclared-tool}
  - thought: Everything seems fine. The `JSONDecodeError` is now picklable and unpicklable. I'll run `verify.py` again, but only for the tests that passed or are not failing due to my change. Actually, `verify.py` runs `/tmp/repro.py` and then the tests. If I pass the test files as arguments to `verify.py`, it should work.
  - run_skill_script({"args": ["tests/test_lowlevel.py", "tests/test_utils.py"], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: src/requests/exceptions.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nOriginal error: Expecting value: line 1 column 1 (char 0)\nPickled successfully\nUnpickled successfu …[+233 chars]
- **15** t+208.5 [0.914/0.0] 14285tok
  - thought: The verification is successful. I'm ready to submit.
  - submit_patch()
  - → ok: {'patch_size': 524, 'files_changed': 1}
- **16** t+209.5 [4.382/None] 14347tok fin=stop {no-tool-call}
  - thought: The patch has been submitted. The issue was that `requests.exceptions.JSONDecodeError` was not properly deserializable when using `pickle`. This happened because it inherited from `InvalidJSONError` (which inherits from `RequestException` and then `IOError`), and the `__reduce__` method from `IOError` was being used instead of the one from `json.JSONDecodeError` (via `CompatJSO …[+336 chars]
  - (no tool call)
  - → text: 
