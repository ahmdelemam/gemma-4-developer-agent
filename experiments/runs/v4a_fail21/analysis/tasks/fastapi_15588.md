# fastapi_15588 — FAILED · wrong-fix (target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix (target tests fail), compacted x1
- budget: tool calls counted 22 / emitted 24 (malformed 0) · LLM calls 26 · wall 122.3s (LLM 92.8s, tools 9.8s)
- context: max prompt 16121 tok · max completion 445 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 17 · edits 2/2 ok · tests run 8 (2 after last edit) · max identical streak 2
- near-duplicate consecutive calls 4 · scratch scripts written before the first edit 0
- compaction summaries built from agent history: 0/1
- visible reasoning in 1/25 responses · agent tool results with env errors: 0
- command mix: test=8, read_file=6, search=4, edit=2, compile=2, get_status=1, submit_patch=1
- files: gold ['fastapi/sse.py'] (+18/-5) · agent ['fastapi/sse.py'] (+11/-2)
  - `fastapi/sse.py`: first seen call 2, read 2, edited 17, in patch True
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
index 901d82496..8adf0f9b5 100644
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
+            raise ValueError("SSE 'id' must not contain newline characters")
+    return v
+
+def _check_event_no_newline(v: str | None) -> str | None:
+    if v is not None and ("\n" in v or "\r" in v):
+        raise ValueError("SSE 'event' must not contain newline characters")
     return v
 
 
@@ -86,6 +94,7 @@ class ServerSentEvent(BaseModel):
     ] = None
     event: Annotated[
         str | None,
+        AfterValidator(_check_event_no_newline),
         Doc(
             """
             Optional event type name.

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
- **0** t+0.0 [6.56/0.3] 6088tok
  - $ grep -rn "EventSourceResponse" . | head -20
  - → exit=0: ./docs/es/docs/tutorial/server-sent-events.md:38:Para hacer streaming de SSE con FastAPI, usa `yield` en tu path operation function y establece `response_class=EventSourceResponse`. ./docs/es/docs/tutorial/server-sent-events.md:40:import `EventSourceResponse` de `fastapi.sse`: ./docs/de/docs/tutorial/server-sent-events.md:38:Um SSE mit FastAPI zu streamen, verwenden Sie `yield` in Ihrer *Pfadoperation-Funktion* und setzen Sie `response_class=EventSourceResponse`. ./docs/de/do …[+215 chars]
- **1** t+6.8 [1.456/0.0] 7816tok
  - $ find . -name "*sse*"
  - → exit=0: ./docs/es/docs/how-to/custom-docs-ui-assets.md ./docs/es/docs/advanced/dataclasses.md ./docs/es/docs/tutorial/dependencies/classes-as-dependencies.md ./docs/de/docs/how-to/custom-docs-ui-assets.md ./docs/de/docs/advanced/dataclasses.md ./docs/de/docs/tutorial/dependencies/classes-as-dependencies.md ./docs/zh-hant/docs/how-to/custom-docs-ui-assets.md ./docs/zh-hant/docs/advanced/dataclasses.md ./docs/zh-hant/docs/tutorial/dependencies/classes-as-dependencies.md ./docs/pt/docs/ …[+215 chars]
- **2** t+8.3 [1.01/0.0] 8652tok
  - read fastapi/sse.py
  - → ok: 150 lines TRUNCATED
- **3** t+9.3 [1.634/0.0] 10218tok
  - read fastapi/sse.py L151-
  - → ok: 72 lines
- **4** t+11.0 [6.058/1.4] 10934tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import EventSourceResponse, ServerSentEvent from fastapi.testclient import TestClient import pytest app = FastAPI() @app.get("/sse") async def sse_endpoint(): yield ServerSentEvent(event="my-event\nbreak", data="hello") client = TestClient(app) def test_sse_multiline_event(): with client.stream …[+428 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_1260084b-c13_1opu7d4l/tmp/repro.py", line 24, in <module> test_sse_multiline_event() ~~~~~~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_1260084b-c13_1opu7d4l/tmp/repro.py", line 15, in test_sse_multiline_event with client.stream_get("/sse") as response: ^^^^^^^^^^^^^^^^^ AttributeError: 'TestClient' object has no attribute 'stream_get' [exit=1] Traceback (most recent call last): File "/tmp/swegem …[+28 chars]
- **5** t+18.4 [4.829/0.7] 11599tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import EventSourceResponse, ServerSentEvent from fastapi.testclient import TestClient import pytest app = FastAPI() @app.get("/sse") async def sse_endpoint(): yield ServerSentEvent(event="my-event\nbreak", data="hello") client = TestClient(app) def test_sse_multiline_event(): response = client. …[+192 chars]
  - → exit=0: Status Code: 200 Content: '{"data": "hello", "raw_data": null, "event": "my-event\\nbreak", "id": null, "retry": null, "comment": null}\n'
- **6** t+23.9 [0.855/0.0] 11904tok
  - $ grep -r "EventSourceResponse" tests | head -20
  - → exit=0: tests/test_sse.py:from fastapi.responses import EventSourceResponse tests/test_sse.py:@app.get("/items/stream", response_class=EventSourceResponse) tests/test_sse.py:@app.get("/items/stream-sync", response_class=EventSourceResponse) tests/test_sse.py:@app.get("/items/stream-no-annotation", response_class=EventSourceResponse) tests/test_sse.py:@app.get("/items/stream-sync-no-annotation", response_class=EventSourceResponse) tests/test_sse.py:@app.get("/items/stream-dict", respo …[+214 chars]
- **7** t+24.8 [0.815/0.0] 12385tok
  - read tests/test_sse.py
  - → ok: 150 lines TRUNCATED
- **8** t+25.6 [1.835/0.0] 14158tok
  - read tests/test_sse.py L151-
  - → ok: 150 lines TRUNCATED
- **9** t+27.4 [6.515/0.7] 16121tok
  - $ cat > /tmp/repro_fix.py <<'EOF' from fastapi import FastAPI from fastapi.sse import EventSourceResponse, ServerSentEvent from fastapi.testclient import TestClient import pytest app = FastAPI() @app.get("/sse") async def sse_endpoint(): yield ServerSentEvent(event="my-event\nbreak", data="hello") client = TestClient(app) def test_sse_multiline_event(): response = cli …[+266 chars]
  - → exit=0: Status Code: 200 Content: '{"data": "hello", "raw_data": null, "event": "my-event\\nbreak", "id": null, "retry": null, "comment": null}\n'
  ── compaction-summary-request @call 10
     summary the model will continue from: The user has provided a problem statement and a pull request description for the `fastapi/fastapi` repository. **Summary:** The goal is to implement validation for **Server-Sent Events (SSE)** fields within FastAPI. Specifically, the objective is to prevent applications from sending "broken data" (such as multi-line content) in the `id` or `event` fields of an SSE stream. **Key Details:** * **Reasoning:** Without validation, if an application passes unsanitized multi-line input directly into an SSE event, it could break the client's parser. * **Decision:** Instead of allowing invalid data to be sent, FastAPI should raise a server error when multi-line values are detected  …[+442 chars]
  ── context-reset (post-compaction) @call 11
- **11** t+40.9 [4.05/0.0] 7063tok
  - $ grep -rn "class ServerSentEvent" fastapi/sse.py || grep -rn "class ServerSentEvent" .
  - → exit=0: 42:class ServerSentEvent(BaseModel):
- **12** t+45.0 [0.54/0.0] 7156tok {repeat#2}
  - read fastapi/sse.py
  - → ok: 150 lines TRUNCATED
- **13** t+45.5 [1.566/0.0] 8722tok {repeat#2}
  - read fastapi/sse.py L151-
  - → ok: 72 lines
- **14** t+47.1 [7.715/0.7] 9438tok
  - $ cat > /tmp/repro_fix.py <<'EOF' from fastapi import FastAPI from fastapi.sse import EventSourceResponse, ServerSentEvent from fastapi.testclient import TestClient import pytest app = FastAPI() @app.get("/sse-event-break") async def sse_event_break(): yield ServerSentEvent(event="my-event\nbreak", data="hello") @app.get("/sse-id-break") async def sse_id_break(): yield …[+567 chars]
  - → exit=0: Event break status: 200 Event break content: '{"data": "hello", "raw_data": null, "event": "my-event\\nbreak", "id": null, "retry": null, "comment": null}\n' ID break status: 200 ID break content: '{"data": "hello", "raw_data": null, "event": null, "id": "my-id\\nbreak", "retry": null, "comment": null}\n'
  - ⟳ identical call and result repeated 1 more time(s): calls 15–15
- **16** t+63.8 [6.703/0.5] 10464tok {tool-error}
  - $ cat > /tmp/repro_fix.py <<'EOF' from fastapi.sse import ServerSentEvent import pytest def test_sse_multiline_event(): with pytest.raises(ValueError, match="SSE 'event' must not contain newline characters"): ServerSentEvent(event="my-event\nbreak", data="hello") def test_sse_multiline_id(): with pytest.raises(ValueError, match="SSE 'id' must not contain newline …[+472 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_1260084b-c13_1opu7d4l/tmp/repro_fix.py", line 14, in <module> test_sse_multiline_event() ~~~~~~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_1260084b-c13_1opu7d4l/tmp/repro_fix.py", line 5, in test_sse_multiline_event with pytest.raises(ValueError, match="SSE 'event' must not contain newline characters"): ~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ File "/tmp …[+29 chars]
- **17** t+71.0 [9.399/0.1] 11586tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' def _check_id_no_null(v: str | None) -> str | None: if v is not None and "\0" in v: raise ValueError("SSE 'id' must not contain null characters") return v OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' def _check_id_no_null(v: str | None) -> str | None: if v is not None: if "\0" in v: raise ValueError("SSE 'id' must …[+672 chars]
  - → exit=0: edited
- **18** t+80.5 [0.858/0.1] 12004tok
  - $ python -m py_compile fastapi/sse.py
  - → exit=0: 
- **19** t+81.4 [7.499/0.1] 12070tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' event: A …[+652 chars]
  - → exit=0: edited
- **20** t+89.0 [0.657/0.1] 12434tok {repeat#2}
  - $ python -m py_compile fastapi/sse.py
  - → exit=0: 
- **21** t+89.8 [10.35/0.6] 12500tok
  - $ cat > /tmp/repro_fix.py <<'EOF' from fastapi.sse import ServerSentEvent import pytest def test_sse_multiline_event(): with pytest.raises(ValueError, match="SSE 'event' must not contain newline characters"): ServerSentEvent(event="my-event\nbreak", data="hello") def test_sse_multiline_id(): with pytest.raises(ValueError, match="SSE 'id' must not contain newline …[+990 chars]
  - → exit=0: test_sse_multiline_event passed test_sse_multiline_id passed test_sse_valid_event passed test_sse_valid_id passed
- **22** t+100.7 [1.036/3.8] 13028tok
  - $ timeout 100 python -m pytest tests/test_sse.py -x -q -p no:cacheprovider
  - → exit=0: .................. [100%] 18 passed in 1.18s
- **23** t+105.5 [0.359/0.0] 13132tok
  - get_status()
  - → ok: {'tool_calls_used': 22, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 18, 'max_tool_calls': 40, 'time_seconds_remaining': 253.75830741899995, 'max_time_minutes': 6, 'agent_elapsed_seconds': 106.24169389899998, 'max_turns': 60, 'command_timeout_seconds': 120}
- **24** t+105.8 [0.396/0.0] 13297tok
  - submit_patch()
  - → ok: {'patch_size': 1038, 'files_changed': 1}
- **25** t+106.3 [2.455/None] 13348tok fin=stop {no-tool-call}
  - thought: Successfully implemented validation for Server-Sent Event (SSE) `id` and `event` fields in `fastapi/sse.py` to prevent multi-line values (containing `\n` or `\r`), which could break client-side parsers. Added `_check_event_no_newline` validator and updated `_check_id_no_null` to also check for newlines. Verified the fix with targeted tests and ran existing SSE tests.
  - (no tool call)
  - → text: 
