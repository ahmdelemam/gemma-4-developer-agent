# fastapi_15588 — FAILED · wrong-fix (target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix (target tests fail), edit-failures x3, compacted x1
- budget: tool calls counted 17 / emitted 18 (malformed 0) · LLM calls 20 · wall 127.6s (LLM 101.8s, tools 3.8s)
- context: max prompt 14582 tok · max completion 588 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 7 · edits 2/5 ok · tests run 3 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 1 · scratch scripts written before the first edit 0
- compaction summaries built from agent history: 0/1
- visible reasoning in 1/19 responses · agent tool results with env errors: 0
- command mix: read_file=5, edit=5, search=3, test=3, compile=1, submit_patch=1
- files: gold ['fastapi/sse.py'] (+18/-5) · agent ['fastapi/sse.py'] (+7/-0)
  - `fastapi/sse.py`: first seen call 3, read 3, edited 7, in patch True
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
index 901d82496..c661ea3be 100644
--- a/fastapi/sse.py
+++ b/fastapi/sse.py
@@ -33,6 +33,11 @@ class EventSourceResponse(StreamingResponse):
     media_type = "text/event-stream"
 
 
+def _check_no_newlines(v: str | None, field_name: str) -> str | None:
+    if v is not None and "\n" in v:
+        raise ValueError(f"SSE '{field_name}' must not contain newlines")
+    return v
+
 def _check_id_no_null(v: str | None) -> str | None:
     if v is not None and "\0" in v:
         raise ValueError("SSE 'id' must not contain null characters")
@@ -86,6 +91,7 @@ class ServerSentEvent(BaseModel):
     ] = None
     event: Annotated[
         str | None,
+        AfterValidator(lambda v: _check_no_newlines(v, "event")),
         Doc(
             """
             Optional event type name.
@@ -98,6 +104,7 @@ class ServerSentEvent(BaseModel):
     id: Annotated[
         str | None,
         AfterValidator(_check_id_no_null),
+        AfterValidator(lambda v: _check_no_newlines(v, "id")),
         Doc(
             """
             Optional event ID.

```
## Hidden-test failure excerpt
```text
>           ServerSentEvent(data="test", **{field_name: value})
E           pydantic_core._pydantic_core.ValidationError: 1 validation error for ServerSentEvent
E           event
E             Value error, SSE 'event' must not contain newlines [type=value_error, input_value='first\nsecond', input_type=str]
E               For further information visit https://errors.pydantic.dev/2.13/v/value_error
tests/test_sse.py:230: ValidationError
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
E       AssertionError: Regex pattern did not match.
E         Expected regex: "SSE 'event' must be a single line"
E         Actual message: "1 validation error for ServerSentEvent\nevent\n  Value error, SSE 'event' must not contain newlines [type=value_error, input_value='first\\nsecond', input_type=str]\n    For further information visit https://errors.pydantic.dev/2.13/v/value_error"
tests/test_sse.py:229: AssertionError
>           ServerSentEvent(data="test", **{field_name: value})
E           pydantic_core._pydantic_core.ValidationError: 1 validation error for ServerSentEvent
E           id
E             Value error, SSE 'id' must not contain newlines [type=value_error, input_value='first\nsecond', input_type=str]
E               For further information visit https://errors.pydantic.dev/2.13/v/value_error
tests/test_sse.py:230: ValidationError
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
E       AssertionError: Regex pattern did not match.
E         Expected regex: "SSE 'id' must be a single line"
E         Actual message: "1 validation error for ServerSentEvent\nid\n  Value error, SSE 'id' must not contain newlines [type=value_error, input_value='first\\nsecond', input_type=str]\n    For further information visit https://errors.pydantic.dev/2.13/v/value_error"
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
E             Value error, SSE 'event' must not contai …[+1679 chars]
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [7.359/0.3] 6161tok
  - $ grep -rn "EventSourceResponse" . | head -20
  - → exit=0: ./docs/es/docs/tutorial/server-sent-events.md:38:Para hacer streaming de SSE con FastAPI, usa `yield` en tu path operation function y establece `response_class=EventSourceResponse`. ./docs/es/docs/tutorial/server-sent-events.md:40:import `EventSourceResponse` de `fastapi.sse`: ./docs/de/docs/tutorial/server-sent-events.md:38:Um SSE mit FastAPI zu streamen, verwenden Sie `yield` in Ihrer *Pfadoperation-Funktion* und setzen Sie `response_class=EventSourceResponse`. ./docs/de/do …[+215 chars]
- **1** t+7.6 [1.632/0.3] 7889tok
  - $ grep -rn "fastapi/sse" . | head -20
  - → exit=0: [stderr] grep: ./.git/index: binary file matches
- **2** t+9.5 [0.64/0.0] 7972tok
  - $ find . -name "*sse*"
  - → exit=0: ./docs/es/docs/how-to/custom-docs-ui-assets.md ./docs/es/docs/advanced/dataclasses.md ./docs/es/docs/tutorial/dependencies/classes-as-dependencies.md ./docs/de/docs/how-to/custom-docs-ui-assets.md ./docs/de/docs/advanced/dataclasses.md ./docs/de/docs/tutorial/dependencies/classes-as-dependencies.md ./docs/zh-hant/docs/how-to/custom-docs-ui-assets.md ./docs/zh-hant/docs/advanced/dataclasses.md ./docs/zh-hant/docs/tutorial/dependencies/classes-as-dependencies.md ./docs/pt/docs/ …[+215 chars]
- **3** t+10.2 [1.011/0.0] 8808tok
  - read fastapi/sse.py
  - → ok: 150 lines TRUNCATED
- **4** t+11.2 [1.636/0.0] 10374tok
  - read fastapi/sse.py L151-
  - → ok: 72 lines
- **5** t+12.8 [13.87/1.4] 11090tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import EventSourceResponse, ServerSentEvent from fastapi.testclient import TestClient import pytest app = FastAPI() @app.get("/sse") async def sse_endpoint(): async def event_generator(): # This should be invalid because 'event' has a newline yield ServerSentEvent(event="my\nevent", d …[+1637 chars]
  - → exit=0: test_invalid_sse_event failed with: TypeError: TestClient.get() got an unexpected keyword argument 'stream' test_invalid_sse_id failed with: TypeError: TestClient.get() got an unexpected keyword argument 'stream'
- **6** t+28.1 [6.077/0.6] 11769tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent import pytest def test_invalid_sse_event(): try: ServerSentEvent(event="my\nevent", data="hello") print("test_invalid_sse_event failed: did not raise ValueError") except ValueError as e: print(f"test_invalid_sse_event passed: caught expected error: {e …[+372 chars]
  - → exit=0: test_invalid_sse_event failed: did not raise ValueError test_invalid_sse_id failed: did not raise ValueError
- **7** t+34.7 [8.24/0.1] 12081tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' def _check_id_no_null(v: str | None) -> str | None: if v is not None and "\0" in v: raise ValueError("SSE 'id' must not contain null characters") return v OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' def _check_no_newlines(v: str | None, field_name: str) -> str | None: if v is not None and "\n" in v: raise ValueError(f"SSE '{ …[+543 chars]
  - → exit=0: edited
- **8** t+43.0 [0.858/0.1] 12467tok
  - $ python -m py_compile fastapi/sse.py
  - → exit=0: 
- **9** t+43.9 [11.875/0.1] 12533tok {tool-error}
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None id: Annotated[ str | None, Afte …[+1414 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly
- **10** t+55.9 [0.817/0.0] 13205tok
  - read fastapi/sse.py L60-
  - → ok: 150 lines TRUNCATED
- **11** t+56.7 [12.959/0.1] 14582tok {tool-error, repeat#2}
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None id: Annotated[ str | None, Afte …[+1414 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly
  ── compaction-summary-request @call 12
     summary the model will continue from: The user has provided a problem statement for a software engineering task in the `fastapi/fastapi` repository. **Summary of the request:** The goal is to implement validation for Server-Sent Event (SSE) fields to prevent applications from sending "broken data." Specifically, the change aims to ensure that `id` and `event` fields do not contain multi-line content. If an application attempts to send such invalid data, FastAPI should trigger a server error rather than allowing potentially broken data to reach the client. This is described as a quality-of-life improvement and a preventative measure against unsanitized input being passed directly to SSE. **Key Information:** - …[+809 chars]
  ── context-reset (post-compaction) @call 13
- **13** t+78.2 [3.359/0.0] 5901tok
  - read fastapi/sse.py L80-110
  - → ok: 31 lines
- **14** t+81.6 [10.204/0.1] 6271tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None id: Annotated[ str | None, Afte …[+1176 chars]
  - → exit=0: edited
- **15** t+91.9 [7.8/0.1] 6776tok {tool-error}
  - $ cat > /tmp/old.txt <<'OLD_EOF' def _check_id_no_null(v: str | None) -> str | None: if v is not None and "\0" in v: raise ValueError("ID must not contain null characters") return v OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' def _check_id_no_null(v: str | None) -> str | None: if v is not None and "\0" in v: raise ValueError("ID must not contain null charac …[+554 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly
- **16** t+99.8 [0.866/0.0] 7278tok
  - read fastapi/sse.py L1-
  - → ok: 150 lines TRUNCATED
- **17** t+100.6 [7.233/0.6] 8932tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi.sse import ServerSentEvent from pydantic import ValidationError import pytest def test_sse_event_no_newlines(): # This should pass ServerSentEvent(event="my-event", id="123") # This should fail with pytest.raises(ValidationError) as excinfo: ServerSentEvent(event="my-event\nwith-newline", id="123") assert "S …[+482 chars]
  - → exit=0: Tests passed!
- **18** t+108.4 [0.528/0.0] 9258tok
  - submit_patch()
  - → ok: {'patch_size': 1100, 'files_changed': 1}
- **19** t+109.0 [4.858/None] 9309tok fin=stop {no-tool-call}
  - thought: The issue was that `ServerSentEvent` fields `event` and `id` did not validate against multi-line content, which could lead to broken SSE streams if unsanitized input was used. I have implemented validation using Pydantic's `AfterValidator` and a helper function `_check_no_newlines` to ensure that neither the `event` nor the `id` fields contain newline characters. Specifically:  …[+414 chars]
  - (no tool call)
  - → text: 
