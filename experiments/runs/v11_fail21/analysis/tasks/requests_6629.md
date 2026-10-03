# requests_6629 — FAILED · suspect-preexisting-test-failure (verify with gold patch)

- repo `psf/requests` · end `submitted`
- labels: suspect-preexisting-test-failure (verify with gold patch), was: regression (only non-target tests fail), compacted x1, undeclared-tool-call
- budget: tool calls counted 18 / emitted 19 (malformed 0) · LLM calls 21 · wall 329.4s (LLM 116.8s, tools 157.6s)
- context: max prompt 15130 tok · max completion 732 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 7 · edits 1/1 ok · tests run 4 (4 after last edit) · max identical streak 1
- near-duplicate consecutive calls 2 · scratch scripts written before the first edit 1
- compaction summaries built from agent history: 1/1
- thinking: 19/21 model calls carried thoughts · 4626 completion tokens on those calls
- visible reasoning in 19/20 responses · agent tool results with env errors: 0
- command mix: run-script=5, test=4, write-scratch=3, read_file=2, run_skill_script=1, view=1, edit=1, search=1, submit_patch=1
- files: gold ['src/requests/exceptions.py'] (+10/-0) · agent ['src/requests/exceptions.py'] (+3/-0)
  - `src/requests/exceptions.py`: first seen call 1, read 1, edited 7, in patch True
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
- **0** t+0.0 [3.427/0.2] 5224tok {undeclared-tool}
  - run_skill_script({"args": ["\"JSONDecodeError\"", "\"requests.exceptions.JSONDecodeError\""], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 19 source files, 15 test files (paths relative to the repo root); terms: decode, error, exceptions, json, jsondecodeerror, requests\nSource files (best first; similar sco …[+1891 chars]
- **1** t+3.6 [2.821/0.0] 6086tok
  - thought: The issue is that `requests.exceptions.JSONDecodeError` is not deserializable via pickle. The `find_code` output points to `src/requests/exceptions.py` as the place where `JSONDecodeError` is defined. Let's examine the definition of `JSONDecodeError` in `src/requests/exceptions.py`.
  - $ sed -n '26,106p' src/requests/exceptions.py
  - → exit=0: class InvalidJSONError(RequestException): """A JSON error occurred.""" class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): """Couldn't decode the text into json""" def __init__(self, *args, **kwargs): """ Construct the JSONDecodeError instance first with all args. Then use it's args to construct the IOError so that the json specific args aren't used as IOError specific args and the error message from JSONDecodeError is preserved. """ CompatJSONDecodeError.__init__ …[+130 chars]
- **2** t+6.5 [1.623/0.0] 6857tok
  - thought: I need to see what `CompatJSONDecodeError` is. It's likely defined earlier in the file or imported.
  - read src/requests/exceptions.py L1-
  - → ok: 141 lines
- **3** t+8.1 [1.822/0.0] 8076tok
  - thought: `CompatJSONDecodeError` is imported from `.compat`. Let's look at `src/requests/compat.py`.
  - read src/requests/compat.py
  - → ok: 79 lines
- **4** t+9.9 [16.723/0.3] 8669tok {tool-error}
  - thought: So `CompatJSONDecodeError` is either `json.JSONDecodeError` or `simplejson.JSONDecodeError`. The issue states: "This is due to the MRO of the `requests.exceptions.JSONDecodeError` class: the `__reduce__` method called when pickling an instance is not the one from the JSON library parent: two out of three args expected for instantiation will be dropped, and the instance can't be …[+883 chars]
  - $ cat > /tmp/repro.py <<'EOF' import pickle import json from requests.exceptions import JSONDecodeError try: # Trigger a JSONDecodeError json.loads("invalid json") except json.JSONDecodeError as e: # We want to test requests.exceptions.JSONDecodeError # In requests, JSONDecodeError is a subclass of CompatJSONDecodeError # Let's create one manually or trigger …[+894 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b491f2f6-043_7a6t18dc/tmp/repro.py", line 28, in <module> unpickled = pickle.loads(pickled) File "/tmp/swegemma_sandbox_b491f2f6-043_7a6t18dc/workspace/src/requests/exceptions.py", line 41, in __init__ CompatJSONDecodeError.__init__(self, *args) ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^ TypeError: JSONDecodeError.__init__() missing 2 required positional arguments: 'doc' and 'pos' [exit=1] Original  …[+28 chars]
- **5** t+27.0 [6.726/0.2] 9842tok
  - thought: The reproduction failed as expected. The error is `TypeError: JSONDecodeError.__init__() missing 2 required positional arguments: 'doc' and 'pos'`. This confirms that when `pickle.loads` is called, it's calling `requests.exceptions.JSONDecodeError.__init__` with insufficient arguments. The issue says: "This is due to the MRO of the `requests.exceptions.JSONDecodeError` class: t …[+554 chars]
  - $ python3 -c "from requests.exceptions import JSONDecodeError; print(JSONDecodeError.__mro__)"
  - → exit=0: (<class 'requests.exceptions.JSONDecodeError'>, <class 'requests.exceptions.InvalidJSONError'>, <class 'requests.exceptions.RequestException'>, <class 'OSError'>, <class 'simplejson.errors.JSONDecodeError'>, <class 'ValueError'>, <class 'Exception'>, <class 'BaseException'>, <class 'object'>)
- **6** t+33.9 [7.681/0.2] 10233tok
  - thought: The MRO is: `JSONDecodeError` -> `InvalidJSONError` -> `RequestException` -> `OSError` -> `simplejson.errors.JSONDecodeError` -> `ValueError` -> `Exception` -> `BaseException` -> `object` Since `OSError` comes before `simplejson.errors.JSONDecodeError` in the MRO, `OSError.__reduce__` is used instead of `simplejson.errors.JSONDecodeError.__reduce__`. `OSError` (and `Exception`  …[+607 chars]
  - $ python3 -c "from requests.compat import JSONDecodeError; print(hasattr(JSONDecodeError, '__reduce__'))"
  - → exit=0: True
- **7** t+41.7 [7.543/0.1] 10600tok
  - thought: Yes, it does. Now let's apply the fix to `src/requests/exceptions.py`.
  - $ cat > /tmp/old.txt <<'OLD_EOF' class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): """Couldn't decode the text into json""" def __init__(self, *args, **kwargs): OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' class JSONDecodeError(InvalidJSONError, CompatJSONDecodeError): """Couldn't decode the text into json""" def __reduce__(self): return CompatJS …[+466 chars]
  - → exit=0: edited, compiles
- **8** t+49.4 [1.279/0.2] 10961tok {tool-error}
  - thought: Now let's run the reproduction script again to verify the fix.
  - $ timeout 20 python /tmp/repro.py
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b491f2f6-043_7a6t18dc/tmp/repro.py", line 31, in <module> assert exc == unpickled ^^^^^^^^^^^^^^^^ AssertionError [exit=1] Original exception: msg: line 1 column 1 (char 0) Unpickled exception: msg: line 1 column 1 (char 0) Failure: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b491f2f6-043_7a6t18dc/tmp/repro.py", line 31, in <module> assert exc == unpickled ^^^^^^^^^^^^^^^^ AssertionError
- **9** t+50.8 [9.87/0.2] 11261tok {tool-error}
  - thought: The `AssertionError` happened at `assert exc == unpickled`. The output shows: `Original exception: msg: line 1 column 1 (char 0)` `Unpickled exception: msg: line 1 column 1 (char 0)` They look the same when printed. Let's see why they are not equal. Exceptions are not always equal just because their string representations are. Let's check the attributes of `exc` and `unpickled`.
  - $ cat > /tmp/repro_debug.py <<'EOF' import pickle import json from requests.exceptions import JSONDecodeError try: exc = JSONDecodeError("msg", "doc", 0) print(f"Original exception: {exc}") pickled = pickle.dumps(exc) unpickled = pickle.loads(pickled) print(f"Unpickled exception: {unpickled}") print(f"Original args: {exc.args}") print(f"Unpi …[+486 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_b491f2f6-043_7a6t18dc/tmp/repro_debug.py", line 21, in <module> assert exc == unpickled ^^^^^^^^^^^^^^^^ AssertionError [exit=1] Original exception: msg: line 1 column 1 (char 0) Unpickled exception: msg: line 1 column 1 (char 0) Original args: ('msg: line 1 column 1 (char 0)',) Unpickled args: ('msg: line 1 column 1 (char 0)',) Original msg: msg, doc: doc, pos: 0 Unpickled msg: msg, doc: doc, pos: 0 …[+28 chars]
- **10** t+60.9 [4.156/0.2] 12014tok
  - thought: The attributes `msg`, `doc`, and `pos` are all identical. The `args` are also identical. Yet `exc == unpickled` is False. This is likely because `JSONDecodeError` (or its parents) does not implement `__eq__`, so it uses the default object equality (identity). Let's verify this by checking if two different `JSONDecodeError` instances with same arguments are equal.
  - $ python3 -c "from requests.exceptions import JSONDecodeError; e1 = JSONDecodeError('m', 'd', 0); e2 = JSONDecodeError('m', 'd', 0); print(e1 == e2)"
  - → exit=0: False
- **11** t+65.2 [8.323/0.2] 12215tok
  - thought: Yes, they are not equal. So the `AssertionError` in my repro script was a false positive for the bug. The bug was that `pickle.loads` was failing with a `TypeError`. Now it's not failing. The original issue said: "calling `pickle.dumps` followed by `pickle.loads` will trigger an error." My first repro attempt triggered: `TypeError: JSONDecodeError.__init__() missing 2 required  …[+448 chars]
  - $ cat > /tmp/repro.py <<'EOF' import pickle import json from requests.exceptions import JSONDecodeError try: exc = JSONDecodeError("msg", "doc", 0) pickled = pickle.dumps(exc) unpickled = pickle.loads(pickled) print("Successfully pickled and unpickled JSONDecodeError") except Exception as e: print(f"Failure: {e}") import traceback traceback.print_exc( …[+40 chars]
  - → exit=0: Successfully pickled and unpickled JSONDecodeError
- **12** t+73.7 [5.726/0.1] 12617tok
  - thought: The reproduction now passes. I should also verify if `requests.exceptions.JSONDecodeError` is correctly instantiated when coming from `pickle.loads`. In the debug output: `Original msg: msg, doc: doc, pos: 0` `Unpickled msg: msg, doc: doc, pos: 0` `Original args: ('msg: line 1 column 1 (char 0)',)` `Unpickled args: ('msg: line 1 column 1 (char 0)',)` Wait, why is `args` only on …[+152 chars]
  - $ python3 -c "import json; e = json.JSONDecodeError('msg', 'doc', 0); print(f'args: {e.args}, msg: {e.msg}, doc: {e.doc}, pos: {e.pos}')"
  - → exit=0: args: ('msg: line 1 column 1 (char 0)',), msg: msg, doc: doc, pos: 0
- **13** t+79.5 [12.183/50.8] 12921tok {undeclared-tool}
  - thought: Yes, that's normal. One more thing: the `JSONDecodeError.__init__` in `requests/exceptions.py` does this: ```python def __init__(self, *args, **kwargs): """ Construct the JSONDecodeError instance first with all args. Then use it's args to construct the IOError so that the json specific args aren't used as IOError specific args and the error message from JSONDecodeError is prese …[+1183 chars]
  - run_skill_script({"args": ["/tmp/repro.py"], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: src/requests/exceptions.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nSuccessfully pickled and unpickled JSONDecodeError\nTests: tests/test_requests.py, tests/test_lowlev …[+256 chars]
- **14** t+142.5 [2.418/32.8] 13633tok {tool-error}
  - thought: The tests timed out. I should run them individually. The `find_code` output suggested `tests/test_requests.py` and `tests/test_lowlevel.py` as related tests. Let's run `tests/test_requests.py` first.
  - $ timeout 120 pytest tests/test_requests.py
  - → error: CommandError: [2026-10-01 19:18:18,630] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json. 127.0.0.1 - - [01/Oct/2026 19:18:19] "HEAD /get HTTP/1.1" 200 0 [exit=1] ============================= test session starts ============================== platform linux -- Python 3.13.15, pytest-8.4.2, pluggy-1.6.0 rootdir: /tmp/swegemma_sandbox_b491f2f6-043_7a6t18dc/workspace configfile: pytest.ini plugins: httpb …[+29 chars]
- **15** t+177.8 [3.885/21.3] 15130tok
  - thought: The failure `tests/test_requests.py::TestPreparingURLs::test_redirecting_to_bad_url[http://localhost:-1-InvalidURL]` seems unrelated to my change in `JSONDecodeError`. It's a `ValueError` coming from `urllib/parse.py` when handling a port of `-1`. Let's run `tests/test_lowlevel.py`.
  - $ timeout 120 pytest tests/test_lowlevel.py
  - → exit=0: ============================= test session starts ============================== platform linux -- Python 3.13.15, pytest-8.4.2, pluggy-1.6.0 rootdir: /tmp/swegemma_sandbox_b491f2f6-043_7a6t18dc/workspace configfile: pytest.ini plugins: httpbin-2.1.0, typeguard-4.6.0, langsmith-0.12.1 collected 20 items tests/test_lowlevel.py .................... [100%] ============================= 20 passed in 20.07s ============================== [stderr] [2026-10-01 19:18:55,311] WARNING  …[+116 chars]
  ── compaction-summary-request @call 16
     summary the model will continue from: The conversation focused on fixing a bug where `requests.exceptions.JSONDecodeError` was not deserializable using the `pickle` module, which could cause process pools to crash. ### Key Findings - **Root Cause**: The issue was caused by the Method Resolution Order (MRO) of `requests.exceptions.JSONDecodeError`. Because it inherits from `InvalidJSONError` (which eventually inherits from `OSError`), the `__reduce__` method from `OSError` was being called during pickling instead of the one from the JSON library parent (`CompatJSONDecodeError`). - **Effect**: `OSError.__reduce__` did not preserve the `doc` and `pos` arguments required by `JSONDecodeError.__init__`, leading to  …[+815 chars]
  ── context-reset (post-compaction) @call 17
- **17** t+218.7 [6.239/0.0] 6509tok
  - thought: `tests/test_lowlevel.py` passed. The failure in `tests/test_requests.py` is likely a pre-existing issue or unrelated. I'll run `verify.py` again, but this time I'll provide the test files as arguments to avoid timeouts. Wait, the `verify.py` script might be running all tests if no args are provided. The issue said "the tests covering your change". Let's see if there are any oth …[+92 chars]
  - $ grep -rn "JSONDecodeError" tests/
  - → exit=0: tests/test_requests.py:21: JSONDecodeError, tests/test_requests.py:2787: with pytest.raises(requests.exceptions.JSONDecodeError) as excinfo: tests/test_requests.py:2790: assert isinstance(excinfo.value, JSONDecodeError) tests/test_requests.py:2795: with pytest.raises(requests.exceptions.JSONDecodeError) as excinfo: tests/test_lowlevel.py:7:from requests.compat import JSONDecodeError tests/test_lowlevel.py:424: with pytest.raises(requests.exceptions.JSONDecodeError) as excinfo …[+181 chars]
- **18** t+225.0 [3.202/50.8] 6960tok {undeclared-tool}
  - thought: Okay, so `tests/test_requests.py` and `tests/test_lowlevel.py` are the relevant tests. I already ran them. `tests/test_lowlevel.py` passed. `tests/test_requests.py` failed on an unrelated test. I'll run `verify.py` again with these two files.
  - run_skill_script({"args": ["tests/test_requests.py", "tests/test_lowlevel.py"], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: src/requests/exceptions.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nSuccessfully pickled and unpickled JSONDecodeError\nTests: tests/test_requests.py, tests/test_lowlev …[+166 chars]
- **19** t+278.9 [5.763/0.0] 7261tok
  - thought: It seems `verify.py` is still timing out. I'll try to run it with a longer timeout or just ignore the timeout if the individual pytest runs passed (except for the unrelated failure). Wait, the `verify.py` script might be running the tests in a way that causes timeouts. Actually, if I run `pytest` manually and it passes (except for the unrelated one), I should be good. Let's dou …[+507 chars]
  - submit_patch()
  - → ok: {'patch_size': 542, 'files_changed': 1}
- **20** t+284.7 [5.355/None] 7552tok fin=stop {no-tool-call}
  - thought: The patch has been submitted. The issue was that `requests.exceptions.JSONDecodeError` was not deserializable using the `pickle` module. This was due to the Method Resolution Order (MRO) of the `JSONDecodeError` class, which caused `OSError.__reduce__` to be called instead of the one from its `CompatJSONDecodeError` parent. `OSError.__reduce__` does not preserve the `doc` and ` …[+632 chars]
  - (no tool call)
  - → text: 
