# fastapi_15588 — FAILED · wrong-fix (target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix (target tests fail), late-first-edit (call 23), compacted x1
- budget: tool calls counted 28 / emitted 30 (malformed 0) · LLM calls 32 · wall 125.4s (LLM 93.7s, tools 10.5s)
- context: max prompt 14489 tok · max completion 398 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 23 · edits 1/1 ok · tests run 5 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 9 · scratch scripts written before the first edit 5
- compaction summaries built from agent history: 0/1
- visible reasoning in 0/31 responses · agent tool results with env errors: 0
- command mix: read_file=8, search=7, write-scratch=6, test=5, edit=1, compile=1, get_status=1, submit_patch=1
- files: gold ['fastapi/sse.py'] (+18/-5) · agent ['fastapi/sse.py'] (+4/-0)
  - `fastapi/sse.py`: first seen call 2, read 2, edited 23, in patch True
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
index 901d82496..435161347 100644
--- a/fastapi/sse.py
+++ b/fastapi/sse.py
@@ -197,6 +197,8 @@ def format_sse_event(
             lines.append(f": {line}")
 
     if event is not None:
+        if "\n" in event or "\r" in event:
+            raise ValueError("SSE event field cannot contain newlines")
         lines.append(f"event: {event}")
 
     if data_str is not None:
@@ -204,6 +206,8 @@ def format_sse_event(
             lines.append(f"data: {line}")
 
     if id is not None:
+        if "\n" in id or "\r" in id:
+            raise ValueError("SSE id field cannot contain newlines")
         lines.append(f"id: {id}")
 
     if retry is not None:

```
## Hidden-test failure excerpt
```text
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
E       Failed: DID NOT RAISE <class 'ValueError'>
tests/test_sse.py:229: Failed
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
E       Failed: DID NOT RAISE <class 'ValueError'>
tests/test_sse.py:229: Failed
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
E       Failed: DID NOT RAISE <class 'ValueError'>
tests/test_sse.py:229: Failed
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
E       Failed: DID NOT RAISE <class 'ValueError'>
tests/test_sse.py:229: Failed
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
E       Failed: DID NOT RAISE <class 'ValueError'>
tests/test_sse.py:229: Failed
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
E       Failed: DID NOT RAISE <class 'ValueError'>
tests/test_sse.py:229: Failed
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [6.951/0.3] 6325tok
  - $ grep -rn "EventSourceResponse" . | head -20
  - → exit=0: ./docs/es/docs/tutorial/server-sent-events.md:38:Para hacer streaming de SSE con FastAPI, usa `yield` en tu path operation function y establece `response_class=EventSourceResponse`. ./docs/es/docs/tutorial/server-sent-events.md:40:import `EventSourceResponse` de `fastapi.sse`: ./docs/de/docs/tutorial/server-sent-events.md:38:Um SSE mit FastAPI zu streamen, verwenden Sie `yield` in Ihrer *Pfadoperation-Funktion* und setzen Sie `response_class=EventSourceResponse`. ./docs/de/do …[+215 chars]
- **1** t+7.2 [1.47/0.0] 8053tok
  - $ find . -name "*sse*"
  - → exit=0: ./docs/es/docs/how-to/custom-docs-ui-assets.md ./docs/es/docs/advanced/dataclasses.md ./docs/es/docs/tutorial/dependencies/classes-as-dependencies.md ./docs/de/docs/how-to/custom-docs-ui-assets.md ./docs/de/docs/advanced/dataclasses.md ./docs/de/docs/tutorial/dependencies/classes-as-dependencies.md ./docs/zh-hant/docs/how-to/custom-docs-ui-assets.md ./docs/zh-hant/docs/advanced/dataclasses.md ./docs/zh-hant/docs/tutorial/dependencies/classes-as-dependencies.md ./docs/pt/docs/ …[+215 chars]
- **2** t+8.7 [1.017/0.0] 8889tok
  - read fastapi/sse.py
  - → ok: 150 lines TRUNCATED
- **3** t+9.7 [1.645/0.0] 10455tok
  - read fastapi/sse.py L151-
  - → ok: 72 lines
- **4** t+11.4 [6.956/1.0] 11171tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import EventSourceResponse, ServerSentEvent from fastapi.testclient import TestClient app = FastAPI() @app.get("/sse") async def sse_endpoint(): # This should be invalid because 'event' has a newline yield ServerSentEvent(event="my-event\nwith-newline", data="hello") client = TestClient(app) de …[+565 chars]
  - → exit=0: Caught exception: 'TestClient' object has no attribute 'stream_get'
- **5** t+19.4 [4.621/0.9] 11508tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import EventSourceResponse, ServerSentEvent from fastapi.testclient import TestClient import pytest app = FastAPI() @app.get("/sse") async def sse_endpoint(): yield ServerSentEvent(event="my-event\nwith-newline", data="hello") client = TestClient(app) def test_sse_newline_in_event(): response = …[+195 chars]
  - → exit=0: Status code: 200 Content: {"data": "hello", "raw_data": null, "event": "my-event\nwith-newline", "id": null, "retry": null, "comment": null}
- **6** t+24.9 [0.997/0.0] 11814tok
  - $ grep -rn "EventSourceResponse" fastapi/ | grep -v "sse.py"
  - → exit=0: fastapi/.agents/skills/fastapi/SKILL.md:333:See [the streaming reference](references/streaming.md) for JSON Lines, Server-Sent Events (`EventSourceResponse`, `ServerSentEvent`), and byte streaming (`StreamingResponse`) patterns. fastapi/.agents/skills/fastapi/references/streaming.md:16:To stream Server-Sent Events, use `response_class=EventSourceResponse` and `yield` items from the endpoint. fastapi/.agents/skills/fastapi/references/streaming.md:24:from fastapi.sse import Eve …[+213 chars]
- **7** t+25.9 [1.206/0.0] 12349tok
  - read fastapi/routing.py L850-900
  - → ok: 51 lines
- **8** t+27.1 [1.395/0.0] 13156tok
  - read fastapi/routing.py L950-1000
  - → ok: 51 lines
- **9** t+28.5 [1.259/0.0] 13931tok
  - $ grep -rn "format_sse_event" fastapi/routing.py
  - → exit=0: 66: format_sse_event, 515: return format_sse_event( 525: return format_sse_event(
- **10** t+29.8 [0.973/0.0] 14038tok
  - read fastapi/routing.py L500-530
  - → ok: 31 lines
- **11** t+30.8 [6.899/0.6] 14489tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import EventSourceResponse, ServerSentEvent from fastapi.testclient import TestClient app = FastAPI() @app.get("/sse") async def sse_endpoint(): yield ServerSentEvent(event="my-event\nwith-newline", data="hello") client = TestClient(app) def test_sse_newline_in_event(): # We need to use a clien …[+556 chars]
  - → exit=0: Status code: 200 Content: {"data": "hello", "raw_data": null, "event": "my-event\nwith-newline", "id": null, "retry": null, "comment": null}
  ── compaction-summary-request @call 12
     summary the model will continue from: The user has provided a problem statement and a draft Pull Request description for the `fastapi/fastapi` repository. **Summary of the Request:** The goal is to implement validation for **Server-Sent Events (SSE)** fields. Specifically, the user wants FastAPI to prevent applications from sending multi-line content in the `id` or `event` fields of an SSE stream. **Key Points:** * **Reasoning:** If an application passes unfiltered user input containing newlines into these fields, it could break the SSE protocol on the client side. While the user notes that the application logic is responsible for sanitization, adding this validation in FastAPI acts as a "quality of life" imp …[+705 chars]
  ── context-reset (post-compaction) @call 13
- **13** t+45.7 [2.387/0.3] 4244tok
  - $ grep -rn "def format_sse_event" .
  - → exit=0: ./fastapi/sse.py:146:def format_sse_event(
- **14** t+48.3 [0.83/0.0] 4331tok
  - read fastapi/sse.py L140-160
  - → ok: 21 lines
- **15** t+49.2 [0.893/0.0] 4602tok
  - read fastapi/sse.py L160-180
  - → ok: 21 lines
- **16** t+50.1 [0.901/0.0] 4858tok
  - read fastapi/sse.py L180-222
  - → ok: 43 lines
- **17** t+51.0 [8.69/0.6] 5374tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import EventSourceResponse, ServerSentEvent from fastapi.testclient import TestClient import pytest app = FastAPI() @app.get("/sse") async def sse_endpoint(): # This should now raise an error yield ServerSentEvent(event="my-event\nwith-newline", data="hello") client = TestClient(app) def test_s …[+904 chars]
  - → exit=0: Status code: 200 Content: {"data": "hello", "raw_data": null, "event": "my-event\nwith-newline", "id": null, "retry": null, "comment": null} Status code: 200 Content: {"data": "hello", "raw_data": null, "event": null, "id": "my-id\nwith-newline", "retry": null, "comment": null}
- **18** t+60.3 [4.518/0.6] 5953tok {repeat#2}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import EventSourceResponse, ServerSentEvent from fastapi.testclient import TestClient import pytest app = FastAPI() @app.get("/sse") async def sse_endpoint(): yield ServerSentEvent(event="my-event\nwith-newline", data="hello") client = TestClient(app) def test_sse_newline_in_event(): response = …[+195 chars]
  - → exit=0: Status code: 200 Content: {"data": "hello", "raw_data": null, "event": "my-event\nwith-newline", "id": null, "retry": null, "comment": null}
- **19** t+65.5 [4.815/0.5] 6259tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import EventSourceResponse, ServerSentEvent from fastapi.testclient import TestClient app = FastAPI() @app.get("/sse") async def sse_endpoint(): yield ServerSentEvent(event="my-event\nwith-newline", data="hello") client = TestClient(app) def test_sse_newline_in_event(): # Using streaming respon …[+289 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_ed3d9ce1-951_wi6ufxi_/tmp/repro.py", line 21, in <module> test_sse_newline_in_event() ~~~~~~~~~~~~~~~~~~~~~~~~~^^ File "/tmp/swegemma_sandbox_ed3d9ce1-951_wi6ufxi_/tmp/repro.py", line 15, in test_sse_newline_in_event with client.streaming_get("/sse") as response: ^^^^^^^^^^^^^^^^^^^^ AttributeError: 'TestClient' object has no attribute 'streaming_get' [exit=1] Traceback (most recent call last): File  …[+28 chars]
- **20** t+70.8 [4.471/0.6] 6882tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import EventSourceResponse, ServerSentEvent from fastapi.testclient import TestClient app = FastAPI() @app.get("/sse") async def sse_endpoint(): yield ServerSentEvent(event="my-event\nwith-newline", data="hello") client = TestClient(app) def test_sse_newline_in_event(): response = client.get("/ …[+181 chars]
  - → exit=0: Status code: 200 Content: {"data": "hello", "raw_data": null, "event": "my-event\nwith-newline", "id": null, "retry": null, "comment": null}
- **21** t+75.9 [4.327/0.6] 7185tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent from fastapi.testclient import TestClient import pytest app = FastAPI() @app.get("/sse") async def sse_endpoint(): yield ServerSentEvent(event="my-event\nwith-newline", data="hello") client = TestClient(app) def test_sse_newline_in_event(): response = client.get("/sse") …[+174 chars]
  - → exit=0: Status code: 200 Content: {"data": "hello", "raw_data": null, "event": "my-event\nwith-newline", "id": null, "retry": null, "comment": null}
- **22** t+80.8 [6.63/0.5] 7487tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi.sse import format_sse_event def test_sse_newline_in_event(): try: format_sse_event(event="my-event\nwith-newline", data_str="hello") print("Success: No error raised for newline in event") except ValueError as e: print(f"Caught expected error: {e}") except Exception as e: print(f"Caught unexpec …[+488 chars]
  - → exit=0: Success: No error raised for newline in event Success: No error raised for newline in id
- **23** t+87.9 [8.576/0.1] 7840tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' if event is not None: lines.append(f"event: {event}") if data_str is not None: for line in data_str.splitlines(): lines.append(f"data: {line}") if id is not None: lines.append(f"id: {id}") OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if event is not None: if "\n" in event or "\r" in event: …[+706 chars]
  - → exit=0: edited
- **24** t+96.6 [0.653/0.1] 8263tok
  - $ python -m py_compile fastapi/sse.py
  - → exit=0: 
- **25** t+97.3 [7.155/0.5] 8329tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi.sse import format_sse_event def test_sse_newline_in_event(): try: format_sse_event(event="my-event\nwith-newline", data_str="hello") print("Failure: No error raised for newline in event") except ValueError as e: print(f"Caught expected error: {e}") def test_sse_newline_in_id(): try: format_ss …[+564 chars]
  - → exit=0: Caught expected error: SSE event field cannot contain newlines Caught expected error: SSE id field cannot contain newlines Success: Valid event formatted: b'event: my-event\ndata: hello\nid: my-id\n\n'
- **26** t+104.9 [0.782/0.0] 8745tok
  - $ grep -rln "format_sse_event" tests | head -3
  - → exit=0: 
- **27** t+105.7 [0.71/0.0] 8816tok
  - $ grep -rln "ServerSentEvent" tests | head -3
  - → exit=0: tests/test_sse.py
- **28** t+106.4 [1.096/3.3] 8894tok
  - $ timeout 100 sh -c 'python -m pytest tests/test_sse.py -x -q -p no:cacheprovider'
  - → exit=0: .................. [100%] 18 passed in 1.17s
- **29** t+110.9 [0.34/0.0] 9003tok
  - get_status()
  - → ok: {'tool_calls_used': 28, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 12, 'max_tool_calls': 40, 'time_seconds_remaining': 247.26009718299997, 'max_time_minutes': 6, 'agent_elapsed_seconds': 112.73990413800016, 'max_turns': 60, 'command_timeout_seconds': 120}
- **30** t+111.2 [0.352/0.0] 9168tok
  - submit_patch()
  - → ok: {'patch_size': 704, 'files_changed': 1}
- **31** t+111.6 [0.219/None] 9218tok fin=stop {no-tool-call}
  - (no tool call)
  - → empty: 
