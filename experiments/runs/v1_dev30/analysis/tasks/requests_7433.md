# requests_7433 — RESOLVED · resolved

- repo `psf/requests` · end `submitted`
- labels: resolved
- budget: tool calls counted 8 / emitted 10 (malformed 0) · LLM calls 11 · wall 110.7s (LLM 22.8s, tools 41.2s)
- context: max prompt 8491 tok · max completion 282 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 3 · edits 1/1 ok · tests run 1 (1 after last edit) · max identical streak 1
- visible reasoning in 1/11 responses · agent tool results with env errors: 0
- command mix: search=2, read_file=1, write-scratch=1, edit_file=1, run-script=1, compile=1, test=1, get_status=1, submit_patch=1
- files: gold ['src/requests/models.py'] (+3/-3) · agent ['src/requests/models.py'] (+3/-1)
  - `src/requests/models.py`: first seen call 0, read 1, edited 3, in patch True
- hidden tests: {'passed': 337, 'skipped': 1} · target tests (added by test_patch): 1 · failed target 0 · failed other 0

## Issue
```text
Fix `prepare_body` stream detection for `__getattr__`-based file wrappers

Resolves #7432 .

Add `hasattr(data, "__iter__")` as a fallback stream detector:
```python
if (
    isinstance(data, Iterable) or hasattr(data, "__iter__")
) and not isinstance(data, (str, bytes, list, tuple, Mapping)):
```
This catches file-like objects that proxy their interface through `__getattr__`, restoring the 2.33.1 behavior without reverting the isinstance(Iterable) modernization for standard iterables.
```
## Gold patch
```diff
--- a/src/requests/models.py
+++ b/src/requests/models.py
@@ -596,9 +596,9 @@ def prepare_body(
             if not isinstance(body, bytes):
                 body = body.encode("utf-8")
 
-        if isinstance(data, Iterable) and not isinstance(
-            data, (str, bytes, list, tuple, Mapping)
-        ):
+        # data that proxies attributes to underlying objects needs hasattr
+        is_iterable = isinstance(data, Iterable) or hasattr(data, "__iter__")
+        if is_iterable and not isinstance(data, (str, bytes, list, tuple, Mapping)):
             try:
                 length = super_len(data)
             except (TypeError, AttributeError, UnsupportedOperation):
```
## Hidden-test expectations (added test_patch lines that pin exact behavior)
```text
assert r.json()["data"] == "data"
```
## Agent patch
```diff
diff --git a/src/requests/models.py b/src/requests/models.py
index 4142f2a4..93744eee 100644
--- a/src/requests/models.py
+++ b/src/requests/models.py
@@ -596,7 +596,9 @@ class PreparedRequest(RequestEncodingMixin, RequestHooksMixin):
             if not isinstance(body, bytes):
                 body = body.encode("utf-8")
 
-        if isinstance(data, Iterable) and not isinstance(
+        if (
+            isinstance(data, Iterable) or hasattr(data, "__iter__")
+        ) and not isinstance(
             data, (str, bytes, list, tuple, Mapping)
         ):
             try:

```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [2.179/0.0] 3754tok
  - $ grep -rn "prepare_body" src/requests | head -20
  - → exit=0: src/requests/models.py:442: self.prepare_body(data, files, json) src/requests/models.py:574: def prepare_body(
- **1** t+2.2 [0.765/0.0] 3866tok
  - read src/requests/models.py L574-
  - → ok: 150 lines TRUNCATED
- **2** t+3.0 [6.866/0.2] 5677tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from requests import Request from collections.abc import Iterable, Mapping class ProxyIterable: def __getattr__(self, name): if name == "__iter__": return iter([1, 2, 3]) raise AttributeError(name) def test_proxy_iterable(): req = Request('POST', 'http://httpbin.org/post', data=ProxyIterable()) prep = req.pre …[+528 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_7cd78244-7b9_4207fbwr/tmp/repro.py", line 24, in <module> test_proxy_iterable() ~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_7cd78244-7b9_4207fbwr/tmp/repro.py", line 12, in test_proxy_iterable prep = req.prepare() File "/tmp/swegemma_sandbox_7cd78244-7b9_4207fbwr/workspace/src/requests/models.py", line 361, in prepare p.prepare( ~~~~~~~~~^ method=self.method, ^^^^^^^^^^^^^^^^^^^ ...<8 lines>... …[+29 chars]
- **3** t+10.1 [3.252/0.0] 7134tok
  - edit src/requests/models.py old=3L/121c new=5L/174c
  - → ok: occurrences=1 strategy=exact
- **4** t+13.3 [0.696/0.2] 7447tok
  - $ python /tmp/repro.py
  - → exit=0: Headers: {'Transfer-Encoding': 'chunked'} Detected as stream
- **5** t+14.2 [0.676/0.1] 7528tok
  - $ python -m py_compile src/requests/models.py
  - → exit=0: 
- **6** t+15.0 [0.705/0.0] 7596tok
  - $ grep -rln "prepare_body" tests | head -10
  - → exit=0: tests/test_requests.py
- **7** t+15.7 [0.952/40.7] 7675tok
  - $ timeout 100 python -m pytest tests/test_requests.py -x -q -p no:cacheprovider
  - → exit=0: ........................................................................ [ 21%] .................................................spytest-httpbin server hit an exception serving request: [SSL: TLSV1_ALERT_UNKNOWN_CA] tlsv1 alert unknown ca (_ssl.c:1032) attempting to ignore so the rest of the tests can run ...................... [ 42%] ........................................................................ [ 63%] .......................X....................................... …[+193 chars]
- **8** t+57.4 [0.576/0.0] 8282tok
  - get_status()
  - → ok: {'tool_calls_used': 8, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 32, 'max_tool_calls': 40, 'time_seconds_remaining': 302.039076817, 'max_time_minutes': 6, 'agent_elapsed_seconds': 57.960924348999924, 'max_turns': 60, 'command_timeout_seconds': 120}
- **9** t+58.0 [0.327/0.0] 8441tok
  - submit_patch()
  - → ok: {'patch_size': 584, 'files_changed': 1}
- **10** t+58.3 [5.853/None] 8491tok fin=stop {no-tool-call}
  - thought: The issue was that `prepare_body` in `src/requests/models.py` relied solely on `isinstance(data, Iterable)` to detect streamed bodies. This failed for file-like objects that proxy their interface through `__getattr__` (and thus don't explicitly inherit from `Iterable` or implement it in a way `isinstance` detects), causing them to be treated as raw data and leading to `TypeErro …[+656 chars]
  - (no tool call)
  - → text: 
