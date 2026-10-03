# fastapi_15588 — FAILED · wrong-fix (target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix (target tests fail), malformed-calls x1, edit-failures x7, compacted x1, undeclared-tool-call
- budget: tool calls counted 23 / emitted 24 (malformed 1) · LLM calls 26 · wall 195.4s (LLM 167.3s, tools 8.6s)
- context: max prompt 14384 tok · max completion 572 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 6 · edits 3/10 ok · tests run 5 (3 after last edit) · max identical streak 2
- near-duplicate consecutive calls 6 · scratch scripts written before the first edit 0
- compaction summaries built from agent history: 0/1
- malformed calls: 1 from call 2 · recovered afterwards: True (edit_file: 0 malformed, valid edit landed later: None) · shapes {'value-split-into-bogus-keys': 1}
- visible reasoning in 1/25 responses · agent tool results with env errors: 0
- command mix: edit=10, read_file=6, test=5, run_skill_script=1, view=1, submit_patch=1
- files: gold ['fastapi/sse.py'] (+18/-5) · agent ['fastapi/sse.py'] (+8/-0)
  - `fastapi/sse.py`: first seen call 1, read 1, edited 6, in patch True
- hidden tests: {'failed': 6, 'passed': 18} · target tests (added by test_patch): 3 · failed target 6 · failed other 0
  - FAILED `tests/test_sse.py::test_server_sent_event_single_line_fields_reject_newlines[first\nsecond-event]` (target)
  - FAILED `tests/test_sse.py::test_server_sent_event_single_line_fields_reject_newlines[first\nsecond-id]` (target)
  - FAILED `tests/test_sse.py::test_server_sent_event_single_line_fields_reject_newlines[first\r\nsecond-event]` (target)
  - FAILED `tests/test_sse.py::test_server_sent_event_single_line_fields_reject_newlines[first\r\nsecond-id]` (target)
  - FAILED `tests/test_sse.py::test_server_sent_event_single_line_fields_reject_newlines[first\rsecond-event]` (target)
  - FAILED `tests/test_sse.py::test_server_sent_event_single_line_fields_reject_newlines[first\rsecond-id]` (target)

## Issue
```text
♻️ Validate Server Sent Event fields to avoid applications from sending broken data

## Pull Request

<!--
Please start with a GitHub Discussion.

Once a team member asks you to open a PR, create it and link the discussion here.

Obvious typo fixes can be made in a PR without starting a discussion.
-->

Discussion: <!-- Link to the GitHub Discussion -->

## Description

♻️ Validate Server Sent Event fields to avoid applications from sending broken data

This was reported multiple times as a "vulnerability" by users probably using automated AI tools, with the argument that if input was taken from the request and passed directly to an event unfiltered, it could break the client.

If an app sets an `id` or `event` with multi-line content, I would consider that app broken, and probably the app itself vulnerable to something, not FastAPI. With this change, if any app sets invalid multi-line values (sourced from unfiltered input or in any other way), FastAPI will make it a server error (which it is, as the app is sending invalid data).

I don't think the code before this PR has a bug, less a vulnerability. This change is mainly a quality of life improvement to prevent badly written apps from shooting themselves in the foot by passing unsanitized data directly to a SSE.

<!-- Write the description of your PR here -->

## AI Disclaimer

<!-- If using AI, write here the prompt and model used -->

Codex with GPT-5.5

<details>
<summary>AI transcript</summary>

<!-- Paste here the entire AI transcript -->

</details>

## Checklist

- [ ] This PR is an obvious typo fix, or it links to a GitHub Discussion for the proposed code change.
- [x] I added tests for the change.
- [x] The new or updated tests fail on the main branch and pass on this PR.
- [x] Coverage stays at 100%.
- [x] The documentation explains the change if needed.

```
## Gold patch
```diff
--- a/fastapi/sse.py
+++ b/fastapi/sse.py
@@ -33,10 +33,20 @@ class EventSourceResponse(StreamingResponse):
     media_type = "text/event-stream"
 
 
-def _check_id_no_null(v: str | None) -> str | None:
+def _check_single_line(v: str | None, field_name: str) -> str | None:
+    if v is not None and ("\r" in v or "\n" in v):
+        raise ValueError(f"SSE '{field_name}' must be a single line")
+    return v
+
+
+def _check_event_single_line(v: str | None) -> str | None:
+    return _check_single_line(v, "event")
+
+
+def _check_id_valid(v: str | None) -> str | None:
     if v is not None and "\0" in v:
         raise ValueError("SSE 'id' must not contain null characters")
-    return v
+    return _check_single_line(v, "id")
 
 
 class ServerSentEvent(BaseModel):
@@ -86,24 +96,27 @@ class ServerSentEvent(BaseModel):
     ] = None
     event: Annotated[
         str | None,
+        AfterValidator(_check_event_single_line),
         Doc(
             """
             Optional event type name.
 
             Maps to `addEventListener(event, ...)` on the browser. When omitted,
-            the browser dispatches on the generic `message` event.
+            the browser dispatches on the generic `message` event. Must be a
+            single line.
             """
         ),
     ] = None
     id: Annotated[
         str | None,
-        AfterValidator(_check_id_no_null),
+        AfterValidator(_check_id_valid),
         Doc(
             """
             Optional event ID.
 
             The browser sends this value back as the `Last-Event-ID` header on
-            automatic reconnection. **Must not contain null (`\\0`) characters.**
+            automatic reconnection. **Must be a single line** and must not contain
+            null (`\\0`) characters.
             """
         ),
     ] = None
```
## Hidden-test expectations (added test_patch lines that pin exact behavior)
```text
with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
```
## Agent patch
```diff
diff --git a/fastapi/sse.py b/fastapi/sse.py
index 901d82496..bbb601978 100644
--- a/fastapi/sse.py
+++ b/fastapi/sse.py
@@ -33,6 +33,12 @@ class EventSourceResponse(StreamingResponse):
     media_type = "text/event-stream"
 
 
+def _check_sse_field_no_newline(v: str | None) -> str | None:
+    if v is not None and "\n" in v:
+        raise ValueError("SSE field must not contain newline characters")
+    return v
+
+
 def _check_id_no_null(v: str | None) -> str | None:
     if v is not None and "\0" in v:
         raise ValueError("SSE 'id' must not contain null characters")
@@ -86,6 +92,7 @@ class ServerSentEvent(BaseModel):
     ] = None
     event: Annotated[
         str | None,
+        AfterValidator(_check_sse_field_no_newline),
         Doc(
             """
             Optional event type name.
@@ -97,6 +104,7 @@ class ServerSentEvent(BaseModel):
     ] = None
     id: Annotated[
         str | None,
+        AfterValidator(_check_sse_field_no_newline),
         AfterValidator(_check_id_no_null),
         Doc(
             """

```
## Hidden-test failure excerpt
```text
>           ServerSentEvent(data="test", **{field_name: value})
E           pydantic_core._pydantic_core.ValidationError: 1 validation error for ServerSentEvent
E           event
E             Value error, SSE field must not contain newline characters [type=value_error, input_value='first\nsecond', input_type=str]
E               For further information visit https://errors.pydantic.dev/2.13/v/value_error
tests/test_sse.py:230: ValidationError
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
E       AssertionError: Regex pattern did not match.
E         Expected regex: "SSE 'event' must be a single line"
E         Actual message: "1 validation error for ServerSentEvent\nevent\n  Value error, SSE field must not contain newline characters [type=value_error, input_value='first\\nsecond', input_type=str]\n    For further information visit https://errors.pydantic.dev/2.13/v/value_error"
tests/test_sse.py:229: AssertionError
>           ServerSentEvent(data="test", **{field_name: value})
E           pydantic_core._pydantic_core.ValidationError: 1 validation error for ServerSentEvent
E           id
E             Value error, SSE field must not contain newline characters [type=value_error, input_value='first\nsecond', input_type=str]
E               For further information visit https://errors.pydantic.dev/2.13/v/value_error
tests/test_sse.py:230: ValidationError
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
E       AssertionError: Regex pattern did not match.
E         Expected regex: "SSE 'id' must be a single line"
E         Actual message: "1 validation error for ServerSentEvent\nid\n  Value error, SSE field must not contain newline characters [type=value_error, input_value='first\\nsecond', input_type=str]\n    For further information visit https://errors.pydantic.dev/2.13/v/value_error"
tests/test_sse.py:229: AssertionError
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
E       Failed: DID NOT RAISE <class 'ValueError'>
tests/test_sse.py:229: Failed
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
E       Failed: DID NOT RAISE <class 'ValueError'>
tests/test_sse.py:229: Failed
>           ServerSentEvent(data="test", **{field_name: value})
E           pydantic_core._pydantic_core.ValidationError: 1 validation error for ServerSentEvent
E           event
E             Va …[+1755 chars]
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [7.787/0.8] 7171tok {undeclared-tool}
  - run_skill_script({"args": ["Server Sent Event", "SSE", "event", "id"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 48 source files, 580 test files (paths relative to the repo root); terms: event, id, sent, server, sse\nSource files (best first; similar scores = equally likely, compare …[+2030 chars]
- **1** t+8.6 [1.046/0.0] 8078tok
  - read fastapi/sse.py
  - → ok: 150 lines TRUNCATED
- **2** t+9.7 [1.571/0.0] 9506tok {malformed-args}
  - read fastapi/sse.py
  - raw args (missing [], unexpected ['start_line"']): `{"filepath": "fastapi/sse.py", "start_line\"": 146}`
  - → ok: 150 lines TRUNCATED
- **3** t+11.2 [1.69/0.0] 10942tok
  - $ sed -n '146,222p' fastapi/sse.py
  - → exit=0: def format_sse_event( *, data_str: Annotated[ str | None, Doc( """ Pre-serialized data string to use as the `data:` field. """ ), ] = None, event: Annotated[ str | None, Doc( """ Optional event type name (`event:` field). """ ), ] = None, id: Annotated[ str | None, Doc( """ Optional event ID (`id:` field). """ ), ] = None, retry: Annotated[ int | None, Doc( """ Optional reconnection time in milliseconds (`retry:` field). …[+1115 chars]
- **4** t+12.9 [11.238/1.4] 11584tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent, EventSourceResponse from httpx import AsyncClient import asyncio import pytest app = FastAPI() @app.get("/sse") async def sse_endpoint(): # This should now raise a ValueError because of multi-line 'event' yield ServerSentEvent(event="line1\nline2", data="hello") @app.get( …[+1341 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_48d2395c-c4f_ygo_4e72/tmp/repro.py", line 48, in <module> asyncio.run(test_sse_validation()) ~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^ File "/usr/lib/python3.13/asyncio/runners.py", line 196, in run return runner.run(main) ~~~~~~~~~~^^^^^^ File "/usr/lib/python3.13/asyncio/runners.py", line 119, in run return self._loop.run_until_complete(task) ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^ File "/usr/lib/python3.13/a …[+29 chars]
- **5** t+25.6 [10.281/0.6] 12787tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent import pytest from pydantic import ValidationError def test_sse_validation(): print("Testing multi-line event...") try: ServerSentEvent(event="line1\nline2", data="hello") print("Failed: multi-line event should have raised ValueError/ValidationError") exc …[+1064 chars]
  - → exit=0: Testing multi-line event... Failed: multi-line event should have raised ValueError/ValidationError Testing multi-line id... Failed: multi-line id should have raised ValueError/ValidationError Testing single-line event (should pass)... Passed: single-line event worked Testing single-line id (should pass)... Passed: single-line id worked
- **6** t+36.4 [8.649/0.1] 13319tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' def _check_id_no_null(v: str | None) -> str | None: if v is not None and "\0" in v: raise ValueError("SSE 'id' must not contain null characters") return v OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' def _check_sse_field_no_newline(v: str | None) -> str | None: if v is not None and "\n" in v: raise ValueError("SSE field must …[+600 chars]
  - → exit=0: edited, compiles
- **7** t+45.1 [12.554/0.1] 13714tok {tool-error}
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None id: Annotated[ str | None, Afte …[+1459 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly
- **8** t+57.8 [1.067/0.0] 14384tok
  - read fastapi/sse.py L70-105
  - → ok: 36 lines
  ── compaction-summary-request @call 9
     summary the model will continue from: The conversation consists of a problem statement for a software engineering task targeting the `fastapi/fastapi` repository. **Key Information:** * **Goal:** Implement validation for Server Sent Event (SSE) fields (specifically `id` and `event`) to prevent applications from sending multi-line content, which could break the client or be exploited as a vulnerability. * **Decision:** Instead of allowing invalid multi-line values to be passed through, FastAPI should trigger a server error when such data is encountered, shifting the responsibility of sanitization to the application developer while preventing broken data transmission. * **Current Status:** The user has provided …[+451 chars]
  ── context-reset (post-compaction) @call 10
- **10** t+64.8 [3.289/0.0] 5526tok
  - read fastapi/sse.py L106-120
  - → ok: 15 lines
- **11** t+68.1 [11.441/0.1] 5741tok {tool-error, repeat#2}
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None id: Annotated[ str | None, Afte …[+1459 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly
- **12** t+79.6 [10.73/0.1] 6411tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None id: Annotated[ str | None, Afte …[+1335 chars]
  - → exit=0: 
- **13** t+90.4 [11.62/0.1] 6922tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None id: Annotated[ str | None, Afte …[+1466 chars]
  - → exit=0: 
- **14** t+102.1 [11.883/0.1] 7473tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None id: Annotated[ str | None, Afte …[+1505 chars]
  - → exit=0: 
- **15** t+114.1 [12.993/0.1] 8030tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None id: Annotated[ str | None, Afte …[+1629 chars]
  - → exit=0: 
- **16** t+127.2 [7.795/0.1] 8636tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' event: A …[+719 chars]
  - → exit=0: edited, compiles
- **17** t+135.0 [8.468/0.1] 9020tok {tool-error}
  - $ cat > /tmp/old.txt <<'OLD_EOF' id: Annotated[ str | None, AfterValidator(_check_id_no_null), Doc( """ Optional event ID. The browser sends this value back as the `Last-Event-ID` header on automatic reconnection. **Must not contain null (`\0`) characters.** """ ), ] = None OLD_EO …[+809 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 4, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 4, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly
- **18** t+143.6 [0.952/0.0] 9538tok {repeat#2}
  - read fastapi/sse.py L106-120
  - → ok: 15 lines
- **19** t+144.5 [8.617/0.1] 9754tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' id: Annotated[ str | None, AfterValidator(_check_id_no_null), Doc( """ Optional event ID. The browser sends this value back as the `Last-Event-ID` header on automatic reconnection. **Must not contain null (`\\0`) characters.** """ ), ] = None OLD_E …[+811 chars]
  - → exit=0: edited, compiles
- **20** t+153.2 [7.8/0.5] 10168tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import SSE from fastapi.testclient import TestClient import pytest app = FastAPI() @app.get("/sse") async def sse_endpoint(): # This should now fail because of the newline in 'event' return SSE(event="my\nevent", data="hello") client = TestClient(app) def test_sse_event_newline(): with pyte …[+672 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_48d2395c-c4f_ygo_4e72/tmp/repro.py", line 2, in <module> from fastapi.sse import SSE ImportError: cannot import name 'SSE' from 'fastapi.sse' (/tmp/swegemma_sandbox_48d2395c-c4f_ygo_4e72/workspace/fastapi/sse.py). Did you mean: 'sse'? [exit=1] Traceback (most recent call last): File "/tmp/swegemma_sandbox_48d2395c-c4f_ygo_4e72/tmp/repro.py", line 2, in <module> from fastapi.sse import SSE ImportError …[+28 chars]
- **21** t+161.5 [0.716/0.0] 10822tok {repeat#2}
  - read fastapi/sse.py
  - → ok: 150 lines TRUNCATED
- **22** t+162.2 [8.917/0.7] 12304tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent from fastapi.testclient import TestClient import pytest app = FastAPI() @app.get("/sse") async def sse_endpoint(): # This should now fail because of the newline in 'event' return ServerSentEvent(event="my\nevent", data="hello") client = TestClient(app) def test_sse_event_ …[+695 chars]
  - → exit=0: test_sse_event_newline passed: raised ValidationError: 1 validation error for ServerSentEvent event Value error, SSE field must not contain newline characters [type=value_error, input_value='my\nevent', input_type=str] For further information visit https://errors.pydantic.dev/2.13/v/value_error test_sse_id_newline passed: raised ValidationError: 1 validation error for ServerSentEvent id Value error, SSE field must not contain newline characters [type=value_error, input_value= …[+102 chars]
- **23** t+171.9 [1.222/3.6] 12857tok {undeclared-tool}
  - run_skill_script({"args": ["fastapi/sse.py"], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': "Changed files: fastapi/sse.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\ntest_sse_event_newline passed: raised ValidationError: 1 validation error for ServerSentEvent\nevent\n Value err …[+654 chars]
- **24** t+176.7 [0.523/0.0] 13203tok
  - submit_patch()
  - → ok: {'patch_size': 1053, 'files_changed': 1}
- **25** t+177.3 [4.447/None] 13249tok fin=stop {no-tool-call}
  - thought: Successfully implemented validation for Server Sent Event (SSE) `event` and `id` fields to prevent multi-line content. 1. Added a new validator `_check_sse_field_no_newline` in `fastapi/sse.py` that raises a `ValueError` if a newline character is present in the input string. 2. Applied this validator to the `event` field of the `ServerSentEvent` model. 3. Applied this validator …[+325 chars]
  - (no tool call)
  - → text: 
