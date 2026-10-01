# fastapi_15588 — FAILED · wrong-fix (target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix (target tests fail), compacted x1
- budget: tool calls counted 19 / emitted 21 (malformed 0) · LLM calls 23 · wall 92.6s (LLM 66.8s, tools 6.8s)
- context: max prompt 14566 tok · max completion 336 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 9 · edits 3/4 ok · tests run 3 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 2 · scratch scripts written before the first edit 1
- compaction summaries built from agent history: 0/1
- visible reasoning in 1/22 responses · agent tool results with env errors: 0
- command mix: read_file=5, search=4, edit=4, test=3, compile=2, write-scratch=1, get_status=1, submit_patch=1
- files: gold ['fastapi/sse.py'] (+18/-5) · agent ['fastapi/sse.py'] (+8/-4)
  - `fastapi/sse.py`: first seen call 2, read 2, edited 9, in patch True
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
index 901d82496..b03006421 100644
--- a/fastapi/sse.py
+++ b/fastapi/sse.py
@@ -33,9 +33,12 @@ class EventSourceResponse(StreamingResponse):
     media_type = "text/event-stream"
 
 
-def _check_id_no_null(v: str | None) -> str | None:
-    if v is not None and "\0" in v:
-        raise ValueError("SSE 'id' must not contain null characters")
+def _check_sse_field_no_newline(v: str | None, field_name: str) -> str | None:
+    if v is not None:
+        if "\n" in v or "\r" in v:
+            raise ValueError(f"SSE '{field_name}' must not contain newline characters")
+        if field_name == "id" and "\0" in v:
+            raise ValueError("SSE 'id' must not contain null characters")
     return v
 
 
@@ -86,6 +89,7 @@ class ServerSentEvent(BaseModel):
     ] = None
     event: Annotated[
         str | None,
+        AfterValidator(lambda v: _check_sse_field_no_newline(v, "event")),
         Doc(
             """
             Optional event type name.
@@ -97,7 +101,7 @@ class ServerSentEvent(BaseModel):
     ] = None
     id: Annotated[
         str | None,
-        AfterValidator(_check_id_no_null),
+        AfterValidator(lambda v: _check_sse_field_no_newline(v, "id")),
         Doc(
             """
             Optional event ID.

```
## Hidden-test failure excerpt
```text
>           ServerSentEvent(data="test", **{field_name: value})
E           pydantic_core._pydantic_core.ValidationError: 1 validation error for ServerSentEvent
E           event
E             Value error, SSE 'event' must not contain newline characters [type=value_error, input_value='first\nsecond', input_type=str]
E               For further information visit https://errors.pydantic.dev/2.13/v/value_error
tests/test_sse.py:230: ValidationError
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
E       AssertionError: Regex pattern did not match.
E         Expected regex: "SSE 'event' must be a single line"
E         Actual message: "1 validation error for ServerSentEvent\nevent\n  Value error, SSE 'event' must not contain newline characters [type=value_error, input_value='first\\nsecond', input_type=str]\n    For further information visit https://errors.pydantic.dev/2.13/v/value_error"
tests/test_sse.py:229: AssertionError
>           ServerSentEvent(data="test", **{field_name: value})
E           pydantic_core._pydantic_core.ValidationError: 1 validation error for ServerSentEvent
E           id
E             Value error, SSE 'id' must not contain newline characters [type=value_error, input_value='first\nsecond', input_type=str]
E               For further information visit https://errors.pydantic.dev/2.13/v/value_error
tests/test_sse.py:230: ValidationError
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
E       AssertionError: Regex pattern did not match.
E         Expected regex: "SSE 'id' must be a single line"
E         Actual message: "1 validation error for ServerSentEvent\nid\n  Value error, SSE 'id' must not contain newline characters [type=value_error, input_value='first\\nsecond', input_type=str]\n    For further information visit https://errors.pydantic.dev/2.13/v/value_error"
tests/test_sse.py:229: AssertionError
>           ServerSentEvent(data="test", **{field_name: value})
E           pydantic_core._pydantic_core.ValidationError: 1 validation error for ServerSentEvent
E           event
E             Value error, SSE 'event' must not contain newline characters [type=value_error, input_value='first\rsecond', input_type=str]
E               For further information visit https://errors.pydantic.dev/2.13/v/value_error
tests/test_sse.py:230: ValidationError
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line …[+3358 chars]
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [3.642/0.3] 6088tok
  - $ grep -rn "EventSourceResponse" . | head -20
  - → exit=0: ./docs/es/docs/tutorial/server-sent-events.md:38:Para hacer streaming de SSE con FastAPI, usa `yield` en tu path operation function y establece `response_class=EventSourceResponse`. ./docs/es/docs/tutorial/server-sent-events.md:40:import `EventSourceResponse` de `fastapi.sse`: ./docs/de/docs/tutorial/server-sent-events.md:38:Um SSE mit FastAPI zu streamen, verwenden Sie `yield` in Ihrer *Pfadoperation-Funktion* und setzen Sie `response_class=EventSourceResponse`. ./docs/de/do …[+215 chars]
- **1** t+3.9 [1.458/0.0] 7816tok
  - $ find . -name "*sse*"
  - → exit=0: ./docs/es/docs/how-to/custom-docs-ui-assets.md ./docs/es/docs/advanced/dataclasses.md ./docs/es/docs/tutorial/dependencies/classes-as-dependencies.md ./docs/de/docs/how-to/custom-docs-ui-assets.md ./docs/de/docs/advanced/dataclasses.md ./docs/de/docs/tutorial/dependencies/classes-as-dependencies.md ./docs/zh-hant/docs/how-to/custom-docs-ui-assets.md ./docs/zh-hant/docs/advanced/dataclasses.md ./docs/zh-hant/docs/tutorial/dependencies/classes-as-dependencies.md ./docs/pt/docs/ …[+215 chars]
- **2** t+5.4 [0.919/0.0] 8652tok
  - read fastapi/sse.py
  - → ok: 150 lines TRUNCATED
- **3** t+6.3 [1.635/0.0] 10218tok
  - read fastapi/sse.py L151-
  - → ok: 72 lines
- **4** t+8.0 [7.651/1.1] 10934tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import EventSourceResponse, ServerSentEvent from fastapi.testclient import TestClient app = FastAPI() @app.get("/sse") async def sse_endpoint(): # This should be invalid because 'event' has a newline yield ServerSentEvent(event="my-event\nwith-newline", data="hello") client = TestClient(app) de …[+738 chars]
  - → exit=0: Caught expected error: 'TestClient' object has no attribute 'stream_get'
- **5** t+16.7 [5.798/0.9] 11307tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import EventSourceResponse, ServerSentEvent from fastapi.testclient import TestClient import pytest app = FastAPI() @app.get("/sse") async def sse_endpoint(): yield ServerSentEvent(event="my-event\nwith-newline", data="hello") client = TestClient(app) def test_sse_newline_event(): # Using strea …[+391 chars]
  - → exit=0: Status code: 200 Content: {"data": "hello", "raw_data": null, "event": "my-event\nwith-newline", "id": null, "retry": null, "comment": null}
- **6** t+23.4 [0.873/0.0] 11661tok
  - $ grep -r "EventSourceResponse" tests | head -20
  - → exit=0: tests/test_sse.py:from fastapi.responses import EventSourceResponse tests/test_sse.py:@app.get("/items/stream", response_class=EventSourceResponse) tests/test_sse.py:@app.get("/items/stream-sync", response_class=EventSourceResponse) tests/test_sse.py:@app.get("/items/stream-no-annotation", response_class=EventSourceResponse) tests/test_sse.py:@app.get("/items/stream-sync-no-annotation", response_class=EventSourceResponse) tests/test_sse.py:@app.get("/items/stream-dict", respo …[+214 chars]
- **7** t+24.3 [0.826/0.0] 12142tok
  - read tests/test_sse.py
  - → ok: 150 lines TRUNCATED
- **8** t+25.1 [6.245/0.6] 13915tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent from pydantic import ValidationError import pytest def test_sse_newline_event(): try: ServerSentEvent(event="my-event\nwith-newline", data="hello") print("FAILED: Allowed newline in event") except ValidationError: print("PASSED: Caught newline in even …[+334 chars]
  - → exit=0: FAILED: Allowed newline in event FAILED: Allowed newline in id
- **9** t+32.0 [8.095/0.1] 14190tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' def _check_id_no_null(v: str | None) -> str | None: if v is not None and "\0" in v: raise ValueError("SSE 'id' must not contain null characters") return v OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' def _check_sse_field_no_newline(v: str | None, field_name: str) -> str | None: if v is not None: if "\n" in v or "\r" in v: …[+534 chars]
  - → exit=0: edited
- **10** t+40.1 [0.897/0.1] 14566tok
  - $ python -m py_compile fastapi/sse.py
  - → exit=0: 
  ── compaction-summary-request @call 11
     summary the model will continue from: The provided text is a task initialization for an AI agent to implement a specific feature in the `fastapi/fastapi` repository. **Summary:** The objective is to implement validation for Server-Sent Event (SSE) fields to prevent applications from sending malformed data (specifically multi-line content in the `id` or `event` fields). This is intended as a quality-of-life improvement and a security safeguard to prevent "broken" apps from sending data that could crash or mislead clients. **Key Details:** * **Goal:** Ensure that `id` and `event` fields in SSE do not contain multiple lines; if they do, FastAPI should trigger a server error. * **Context:** This addresses reports …[+592 chars]
  ── context-reset (post-compaction) @call 12
- **12** t+48.0 [2.022/0.0] 3746tok {repeat#2}
  - read fastapi/sse.py
  - → ok: 150 lines TRUNCATED
- **13** t+50.0 [5.877/0.1] 5357tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' id: Annotated[ str | None, AfterValidator(_check_id_no_null), Doc( OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' id: Annotated[ str | None, AfterValidator(lambda v: _check_sse_field_no_newline(v, "id")), Doc( NEW_EOF python3 - <<'PY_EOF' import pathlib; p = pathlib.Path("fastapi/sse.py"); s = p.read …[+226 chars]
  - → exit=0: edited
- **14** t+56.0 [4.958/0.1] 5639tok {tool-error}
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' event: Annotated[ str | None, AfterValidator(lambda v: _check_sse_field_no_newline(v, "event")), Doc( NEW_EOF python3 - <<'PY_EOF' import pathlib; p = pathlib.Path("fastapi/sse.py"); s = p.read_text() o = open("/tmp/old.txt").r …[+192 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 2 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 2 times: re-read the lines and copy them exactly
- **15** t+61.0 [0.869/0.0] 6023tok
  - read fastapi/sse.py L60-100
  - → ok: 41 lines
- **16** t+61.9 [7.482/0.1] 6481tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' event: A …[+678 chars]
  - → exit=0: edited
- **17** t+69.4 [0.974/0.6] 6856tok
  - $ python -m py_compile fastapi/sse.py && python /tmp/repro.py
  - → exit=0: PASSED: Caught newline in event PASSED: Caught newline in id
- **18** t+71.0 [0.762/0.0] 6949tok
  - $ grep -rln "ServerSentEvent" tests | head -n 20
  - → exit=0: tests/test_sse.py
- **19** t+71.8 [0.941/2.8] 7030tok
  - $ timeout 100 python -m pytest tests/test_sse.py -x -q -p no:cacheprovider
  - → exit=0: .................. [100%] 18 passed in 1.15s
- **20** t+75.6 [0.315/0.0] 7134tok
  - get_status()
  - → ok: {'tool_calls_used': 19, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 21, 'max_tool_calls': 40, 'time_seconds_remaining': 283.8510788779995, 'max_time_minutes': 6, 'agent_elapsed_seconds': 76.14892290800071, 'max_turns': 60, 'command_timeout_seconds': 120}
- **21** t+75.9 [0.327/0.0] 7297tok
  - submit_patch()
  - → ok: {'patch_size': 1300, 'files_changed': 1}
- **22** t+76.3 [4.272/None] 7348tok fin=stop {no-tool-call}
  - thought: Successfully implemented validation for `id` and `event` fields in `ServerSentEvent` to prevent multi-line content, which could lead to broken SSE streams. 1. Created a reproduction script `/tmp/repro.py` that verified `ServerSentEvent` previously allowed newlines in `id` and `event`. 2. Introduced a helper function `_check_sse_field_no_newline` in `fastapi/sse.py` to validate  …[+329 chars]
  - (no tool call)
  - → text: 
