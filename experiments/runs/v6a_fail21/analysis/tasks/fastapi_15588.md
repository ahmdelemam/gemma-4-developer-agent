# fastapi_15588 — FAILED · wrong-fix (target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix (target tests fail), compacted x1
- budget: tool calls counted 23 / emitted 25 (malformed 0) · LLM calls 27 · wall 125.4s (LLM 93.9s, tools 10.5s)
- context: max prompt 15186 tok · max completion 405 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 18 · edits 2/2 ok · tests run 7 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 4 · scratch scripts written before the first edit 2
- compaction summaries built from agent history: 0/1
- visible reasoning in 1/26 responses · agent tool results with env errors: 0
- command mix: test=7, read_file=5, search=4, write-scratch=2, edit=2, compile=2, run-script=1, get_status=1, submit_patch=1
- files: gold ['fastapi/sse.py'] (+18/-5) · agent ['fastapi/sse.py'] (+11/-2)
  - `fastapi/sse.py`: first seen call 2, read 2, edited 18, in patch True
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
index 901d82496..d595bcd8a 100644
--- a/fastapi/sse.py
+++ b/fastapi/sse.py
@@ -34,8 +34,16 @@ class EventSourceResponse(StreamingResponse):
 
 
 def _check_id_no_null(v: str | None) -> str | None:
-    if v is not None and "\0" in v:
-        raise ValueError("SSE 'id' must not contain null characters")
+    if v is not None:
+        if "\0" in v:
+            raise ValueError("SSE 'id' must not contain null characters")
+        if "\n" in v or "\r" in v:
+            raise ValueError("SSE 'id' must not contain newlines")
+    return v
+
+def _check_event_no_newlines(v: str | None) -> str | None:
+    if v is not None and ("\n" in v or "\r" in v):
+        raise ValueError("SSE 'event' must not contain newlines")
     return v
 
 
@@ -86,6 +94,7 @@ class ServerSentEvent(BaseModel):
     ] = None
     event: Annotated[
         str | None,
+        AfterValidator(_check_event_no_newlines),
         Doc(
             """
             Optional event type name.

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
>           ServerSentEvent(data="test", **{field_name: value})
E           pydantic_core._pydantic_core.ValidationError: 1 validation error for ServerSentEvent
E           event
E             Value error, SSE 'event' must not contain newlines [type=value_error, input_value='first\rsecond', input_type=str]
E               For further information visit https://errors.pydantic.dev/2.13/v/value_error
tests/test_sse.py:230: ValidationError
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
E       AssertionError: Regex pattern did not  …[+3238 chars]
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [7.153/0.3] 6372tok
  - $ grep -rn "EventSourceResponse" . | head -20
  - → exit=0: ./docs/es/docs/tutorial/server-sent-events.md:38:Para hacer streaming de SSE con FastAPI, usa `yield` en tu path operation function y establece `response_class=EventSourceResponse`. ./docs/es/docs/tutorial/server-sent-events.md:40:import `EventSourceResponse` de `fastapi.sse`: ./docs/de/docs/tutorial/server-sent-events.md:38:Um SSE mit FastAPI zu streamen, verwenden Sie `yield` in Ihrer *Pfadoperation-Funktion* und setzen Sie `response_class=EventSourceResponse`. ./docs/de/do …[+215 chars]
- **1** t+7.4 [1.467/0.0] 8100tok
  - $ find . -name "*sse*"
  - → exit=0: ./docs/es/docs/how-to/custom-docs-ui-assets.md ./docs/es/docs/advanced/dataclasses.md ./docs/es/docs/tutorial/dependencies/classes-as-dependencies.md ./docs/de/docs/how-to/custom-docs-ui-assets.md ./docs/de/docs/advanced/dataclasses.md ./docs/de/docs/tutorial/dependencies/classes-as-dependencies.md ./docs/zh-hant/docs/how-to/custom-docs-ui-assets.md ./docs/zh-hant/docs/advanced/dataclasses.md ./docs/zh-hant/docs/tutorial/dependencies/classes-as-dependencies.md ./docs/pt/docs/ …[+215 chars]
- **2** t+8.9 [1.017/0.0] 8936tok
  - read fastapi/sse.py
  - → ok: 150 lines TRUNCATED
- **3** t+9.9 [1.638/0.0] 10502tok
  - read fastapi/sse.py L151-
  - → ok: 72 lines
- **4** t+11.6 [7.155/1.1] 11218tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent, EventSourceResponse from starlette.testclient import TestClient app = FastAPI() @app.get("/sse") async def sse_endpoint(): # This should ideally fail with a server error if validation is added # because 'event' contains a newline. yield ServerSentEvent(event="event1\ne …[+594 chars]
  - → exit=0: Caught exception: 'TestClient' object has no attribute 'stream_get'
- **5** t+19.8 [4.621/0.9] 11564tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent, EventSourceResponse from starlette.testclient import TestClient import pytest app = FastAPI() @app.get("/sse") async def sse_endpoint(): yield ServerSentEvent(event="event1\nevent2", data="hello") client = TestClient(app) def test_sse_multiline_event(): response = client …[+188 chars]
  - → exit=0: Status code: 200 Content: '{"data": "hello", "raw_data": null, "event": "event1\\nevent2", "id": null, "retry": null, "comment": null}\n'
- **6** t+25.4 [6.115/0.7] 11869tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent, EventSourceResponse from starlette.testclient import TestClient import pytest app = FastAPI() @app.get("/sse") async def sse_endpoint(): # The response_class=EventSourceResponse is needed for the FastAPI routing layer # to use the SSE encoding logic. pass # Redefining …[+449 chars]
  - → exit=0: Status code: 200 Content: 'null'
- **7** t+32.2 [5.575/0.6] 12185tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent, EventSourceResponse from starlette.testclient import TestClient import pytest app = FastAPI() @app.get("/sse", response_class=EventSourceResponse) async def sse_endpoint_sse(): yield ServerSentEvent(event="event1\nevent2", data="hello") client = TestClient(app) def test_sse_ …[+390 chars]
  - → exit=0: Repro script needs to be fixed to actually read the stream
- **8** t+38.4 [5.129/0.6] 12469tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent, EventSourceResponse from starlette.testclient import TestClient app = FastAPI() @app.get("/sse", response_class=EventSourceResponse) async def sse_endpoint_sse(): yield ServerSentEvent(event="event1\nevent2", data="hello") client = TestClient(app) def test_sse_multiline_even …[+291 chars]
  - → exit=0: Status code: 200 Content: 'event: event1\nevent2\ndata: "hello"\n\n'
- **9** t+44.1 [9.552/0.7] 12762tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent, EventSourceResponse from starlette.testclient import TestClient import pytest app = FastAPI() @app.get("/sse", response_class=EventSourceResponse) async def sse_endpoint_sse(): yield ServerSentEvent(event="event1\nevent2", data="hello") @app.get("/sse-id", response_class=Even …[+880 chars]
  - → exit=0: Event status: 200, content: 'event: event1\nevent2\ndata: "hello"\n\n' ID status: 200, content: 'data: "hello"\nid: id1\nid2\n\n' Current behavior: Allowed multiline event and id
- **10** t+54.3 [1.182/0.0] 13282tok
  - $ grep -rn "ServerSentEvent" tests/test_sse.py
  - → exit=0: 9:from fastapi.sse import ServerSentEvent 59: yield ServerSentEvent(data="hello", event="greeting", id="1") 60: yield ServerSentEvent(data={"key": "value"}, event="json-data", id="2") 61: yield ServerSentEvent(comment="just a comment") 62: yield ServerSentEvent(data="retry-test", retry=5000) 68: yield ServerSentEvent(data="custom-event", event="special") 74: yield ServerSentEvent(data="plain text data") 85: yield ServerSentEvent(raw_data="plain text without quotes") 86: yield …[+180 chars]
- **11** t+55.5 [1.024/0.0] 13716tok
  - read tests/test_sse.py L210-
  - → ok: 109 lines
- **12** t+56.5 [6.762/0.5] 15186tok {tool-error}
  - $ cat > /tmp/repro_tests.py <<'EOF' import pytest from fastapi.sse import ServerSentEvent def test_server_sent_event_multiline_event_rejected(): with pytest.raises(ValueError, match="SSE 'event' must not contain newlines"): ServerSentEvent(data="test", event="event1\nevent2") def test_server_sent_event_multiline_id_rejected(): with pytest.raises(ValueError, matc …[+371 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_d25409cf-7e9_ruokh_i_/tmp/repro_tests.py", line 14, in <module> test_server_sent_event_multiline_event_rejected() ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_d25409cf-7e9_ruokh_i_/tmp/repro_tests.py", line 5, in test_server_sent_event_multiline_event_rejected with pytest.raises(ValueError, match="SSE 'event' must not contain newlines"): ~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^ …[+29 chars]
  ── compaction-summary-request @call 13
     summary the model will continue from: The user has provided a task evaluation request for the `fastapi/fastapi` repository. **Summary:** The goal is to implement validation for Server-Sent Event (SSE) fields to prevent applications from sending broken data (specifically multi-line content in `id` or `event` fields), which could be exploited or cause client-side errors. The objective is to treat invalid multi-line values in these fields as server errors. **Key Details:** - **Problem:** Unfiltered input passed to SSE `id` or `event` fields can break the SSE protocol if it contains newlines. - **Requested Change:** Implement validation to ensure these fields do not contain multi-line content; if they do, FastAPI …[+574 chars]
  ── context-reset (post-compaction) @call 14
- **14** t+70.8 [3.439/0.0] 6307tok
  - $ grep -rn "class ServerSentEvent" fastapi/sse.py
  - → exit=0: 42:class ServerSentEvent(BaseModel):
- **15** t+74.2 [0.663/0.0] 6389tok
  - read fastapi/sse.py L42-
  - → ok: 150 lines TRUNCATED
- **16** t+74.9 [1.487/0.0] 7818tok
  - read fastapi/sse.py L1-41
  - → ok: 41 lines
- **17** t+76.4 [5.929/0.6] 8378tok {tool-error}
  - $ cat > /tmp/repro_tests.py <<'EOF' import pytest from fastapi.sse import ServerSentEvent def test_server_sent_event_multiline_event_rejected(): with pytest.raises(ValueError, match="SSE 'event' must not contain newlines"): ServerSentEvent(data="test", event="event1\nevent2") def test_server_sent_event_multiline_id_rejected(): with pytest.raises(ValueError, matc …[+387 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_d25409cf-7e9_ruokh_i_/tmp/repro_tests.py", line 14, in <module> test_server_sent_event_multiline_event_rejected() ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_d25409cf-7e9_ruokh_i_/tmp/repro_tests.py", line 5, in test_server_sent_event_multiline_event_rejected with pytest.raises(ValueError, match="SSE 'event' must not contain newlines"): ~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^ …[+29 chars]
- **18** t+82.9 [9.165/0.1] 9473tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' def _check_id_no_null(v: str | None) -> str | None: if v is not None and "\0" in v: raise ValueError("SSE 'id' must not contain null characters") return v OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' def _check_id_no_null(v: str | None) -> str | None: if v is not None: if "\0" in v: raise ValueError("SSE 'id' must …[+653 chars]
  - → exit=0: edited
- **19** t+92.1 [0.842/0.1] 9891tok
  - $ python -m py_compile fastapi/sse.py
  - → exit=0: 
- **20** t+93.0 [7.322/0.1] 9957tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' event: A …[+653 chars]
  - → exit=0: edited
- **21** t+100.4 [0.654/0.1] 10321tok {repeat#2}
  - $ python -m py_compile fastapi/sse.py
  - → exit=0: 
- **22** t+101.2 [0.656/0.6] 10387tok
  - $ python3 /tmp/repro_tests.py
  - → exit=0: All tests passed!
- **23** t+102.4 [1.114/3.5] 10459tok
  - $ timeout 100 sh -c 'python -m pytest tests/test_sse.py -x -q -p no:cacheprovider'
  - → exit=0: .................. [100%] 18 passed in 1.18s
- **24** t+107.0 [0.345/0.0] 10568tok
  - get_status()
  - → ok: {'tool_calls_used': 23, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 17, 'max_tool_calls': 40, 'time_seconds_remaining': 251.25501563699981, 'max_time_minutes': 6, 'agent_elapsed_seconds': 108.74498557600009, 'max_turns': 60, 'command_timeout_seconds': 120}
- **25** t+107.3 [0.386/0.0] 10733tok
  - submit_patch()
  - → ok: {'patch_size': 1020, 'files_changed': 1}
- **26** t+107.7 [3.552/None] 10784tok fin=stop {no-tool-call}
  - thought: Successfully implemented validation for `ServerSentEvent` fields `id` and `event` to prevent multi-line content. 1. Modified `fastapi/sse.py` to add `_check_event_no_newlines` validator and update `_check_id_no_null` to also check for newlines. 2. Applied `AfterValidator(_check_event_no_newlines)` to the `event` field of `ServerSentEvent`. 3. Verified the fix with a reproductio …[+132 chars]
  - (no tool call)
  - → text: 
