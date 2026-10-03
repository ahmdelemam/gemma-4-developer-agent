# fastapi_15588 — FAILED · wrong-fix (target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix (target tests fail), compacted x1, undeclared-tool-call
- budget: tool calls counted 13 / emitted 14 (malformed 0) · LLM calls 16 · wall 196.2s (LLM 157.6s, tools 10.5s)
- context: max prompt 15239 tok · max completion 2444 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 7 · edits 3/3 ok · tests run 4 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 1 · scratch scripts written before the first edit 0
- compaction summaries built from agent history: 1/1
- thinking: 15/16 model calls carried thoughts · 6234 completion tokens on those calls
- visible reasoning in 15/15 responses · agent tool results with env errors: 0
- command mix: test=4, edit=3, read_file=2, view=2, run_skill_script=1, run-script=1, submit_patch=1
- files: gold ['fastapi/sse.py'] (+18/-5) · agent ['fastapi/sse.py'] (+16/-2)
  - `fastapi/sse.py`: first seen call 1, read 1, edited 7, in patch True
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
index 901d82496..228841a61 100644
--- a/fastapi/sse.py
+++ b/fastapi/sse.py
@@ -34,8 +34,17 @@ class EventSourceResponse(StreamingResponse):
 
 
 def _check_id_no_null(v: str | None) -> str | None:
-    if v is not None and "\0" in v:
-        raise ValueError("SSE 'id' must not contain null characters")
+    if v is not None:
+        if "\0" in v:
+            raise ValueError("SSE 'id' must not contain null characters")
+        if "\n" in v:
+            raise ValueError("SSE 'id' must not contain newlines")
+    return v
+
+
+def _check_no_newlines(v: str | None) -> str | None:
+    if v is not None and "\n" in v:
+        raise ValueError("SSE field must not contain newlines")
     return v
 
 
@@ -86,6 +95,7 @@ class ServerSentEvent(BaseModel):
     ] = None
     event: Annotated[
         str | None,
+        AfterValidator(_check_no_newlines),
         Doc(
             """
             Optional event type name.
@@ -197,6 +207,8 @@ def format_sse_event(
             lines.append(f": {line}")
 
     if event is not None:
+        if "\n" in event:
+            raise ValueError("SSE 'event' must not contain newlines")
         lines.append(f"event: {event}")
 
     if data_str is not None:
@@ -204,6 +216,8 @@ def format_sse_event(
             lines.append(f"data: {line}")
 
     if id is not None:
+        if "\n" in id:
+            raise ValueError("SSE 'id' must not contain newlines")
         lines.append(f"id: {id}")
 
     if retry is not None:

```
## Hidden-test failure excerpt
```text
>           ServerSentEvent(data="test", **{field_name: value})
E           pydantic_core._pydantic_core.ValidationError: 1 validation error for ServerSentEvent
E           event
E             Value error, SSE field must not contain newlines [type=value_error, input_value='first\nsecond', input_type=str]
E               For further information visit https://errors.pydantic.dev/2.13/v/value_error
tests/test_sse.py:230: ValidationError
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
E       AssertionError: Regex pattern did not match.
E         Expected regex: "SSE 'event' must be a single line"
E         Actual message: "1 validation error for ServerSentEvent\nevent\n  Value error, SSE field must not contain newlines [type=value_error, input_value='first\\nsecond', input_type=str]\n    For further information visit https://errors.pydantic.dev/2.13/v/value_error"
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
E             Value error, SSE field must not contain newl …[+1671 chars]
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [9.475/0.8] 7187tok {undeclared-tool}
  - thought: The issue is about validating Server Sent Event (SSE) fields in FastAPI to prevent applications from sending broken data (specifically multi-line content in `id` or `event` fields). I need to find where SSE is handled in FastAPI. SSE usually involves a streaming response. I'll start by searching for "EventSource" or "SSE" or "server sent events" in the codebase. <|channel>thought <channel|>
  - run_skill_script({"args": ["SSE", "Server Sent Event"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 48 source files, 580 test files (paths relative to the repo root); terms: event, sent, server, sse\nSource files (best first; similar scores = equally likely, compare the …[+1928 chars]
- **1** t+10.3 [2.228/0.0] 8138tok
  - thought: The search results point to `fastapi/sse.py` as the primary location for SSE handling. Specifically, `ServerSentEvent` class and `format_sse_event` function seem relevant. Let's examine `fastapi/sse.py`.
  - read fastapi/sse.py
  - → ok: 150 lines TRUNCATED
- **2** t+12.5 [4.912/0.0] 9625tok
  - thought: I see `ServerSentEvent` class. It has `event` and `id` fields. The issue is that these fields should not contain multi-line content. Currently, `id` has an `AfterValidator(_check_id_no_null)`. ```python def _check_id_no_null(v: str | None) -> str | None: if v is not None and "\0" in v: raise ValueError("SSE 'id' must not contain null characters") return v ``` I should add a che …[+82 chars]
  - read fastapi/sse.py L146-
  - → ok: 77 lines
- **3** t+17.5 [14.195/1.4] 10451tok
  - thought: In `format_sse_event`, `event` and `id` are just appended: ```python if event is not None: lines.append(f"event: {event}") if id is not None: lines.append(f"id: {id}") ``` If `event` or `id` contains a newline, it will break the SSE format because each line in SSE is expected to start with a field name (like `data:`, `event:`, `id:`, `retry:`) or be a comment (starting with `:` …[+670 chars]
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent, EventSourceResponse from fastapi.testclient import TestClient import pytest app = FastAPI() @app.get("/sse") async def sse_endpoint(): # This should ideally raise a server error (500) if we add validation yield ServerSentEvent(event="multi\nline", data="hello") client = T …[+646 chars]
  - → exit=0: Reproduction failed: 'TestClient' object has no attribute 'stream_get'
- **4** t+33.0 [8.162/0.6] 11109tok
  - thought: Ah, `TestClient` doesn't have `stream_get`. I should use `client.get` and then handle the response if it's a streaming response, or use `httpx` directly. FastAPI's `TestClient` is based on `httpx`. Wait, `TestClient`'s `get` method returns a response. For streaming responses, I might need to use `client.stream` if it's available or just use `httpx.AsyncClient` if I'm in an asyn …[+85 chars]
  - $ cat > /tmp/repro.py <<'EOF' from fastapi.sse import ServerSentEvent import pytest def test_multiline_event(): try: ServerSentEvent(event="multi\nline", data="hello") print("FAIL: ServerSentEvent allowed multi-line event") except ValueError: print("PASS: ServerSentEvent rejected multi-line event") def test_multiline_id(): try: Server …[+292 chars]
  - → exit=0: FAIL: ServerSentEvent allowed multi-line event FAIL: ServerSentEvent allowed multi-line id
- **5** t+41.7 [21.104/0.0] 11511tok
  - thought: Okay, so the current implementation allows multi-line `event` and `id`. I should add a validator to `ServerSentEvent` to check for newlines in `event` and `id`. I can create a helper function like `_check_no_newlines` and use it as an `AfterValidator`. ```python def _check_no_newlines(v: str | None) -> str | None: if v is not None and "\n" in v: raise ValueError("SSE field must …[+2505 chars]
  - $ sed -n '500,520p' fastapi/routing.py
  - → exit=0: def _serialize_sse_item(item: Any) -> bytes: if isinstance(item, ServerSentEvent): # User controls the event structure. # Serialize the data payload if present. # For ServerSentEvent items we skip stream_item_field # validation (the user may mix types intentionally). if item.raw_data is not None: data_str: str | None = item.raw_data elif item.data is not None: if hasattr(item.data, "model_dump_json"): data_str = item.data.mo …[+484 chars]
- **6** t+62.9 [57.097/0.6] 12688tok
  - thought: Yes, `_serialize_sse_item` uses `format_sse_event` and passes the fields from `ServerSentEvent`. If I add validation to `ServerSentEvent`, then when `_serialize_sse_item` is called, the `ServerSentEvent` object must have already been created, so the validation would have already happened. But what if someone calls `format_sse_event` directly? The issue description says: "If an  …[+5778 chars]
  - $ cat > /tmp/repro_updated.py <<'EOF' from fastapi.sse import ServerSentEvent, format_sse_event import pytest def test_model_validation(): print("Testing ServerSentEvent model validation...") try: ServerSentEvent(event="multi\nline", data="hello") print("FAIL: ServerSentEvent allowed multi-line event") except ValueError as e: print(f"PASS: Ser …[+940 chars]
  - → exit=0: Testing ServerSentEvent model validation... FAIL: ServerSentEvent allowed multi-line event FAIL: ServerSentEvent allowed multi-line id Testing format_sse_event validation... FAIL: format_sse_event allowed multi-line event FAIL: format_sse_event allowed multi-line id
- **7** t+120.5 [10.167/0.1] 15239tok
  - thought: Now I will apply the fixes. First, update `_check_id_no_null` and add `_check_no_newlines`.
  - $ cat > /tmp/old.txt <<'OLD_EOF' def _check_id_no_null(v: str | None) -> str | None: if v is not None and "\0" in v: raise ValueError("SSE 'id' must not contain null characters") return v OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' def _check_id_no_null(v: str | None) -> str | None: if v is not None: if "\0" in v: raise ValueError("SSE 'id' must …[+682 chars]
  - → exit=0: edited, compiles
  ── compaction-summary-request @call 8
     summary the model will continue from: The conversation focuses on a software engineering task for the `fastapi/fastapi` repository to prevent applications from sending broken Server Sent Event (SSE) data. **Key Information:** - **Problem:** Currently, FastAPI does not validate the `id` and `event` fields of SSE. If an application passes multi-line content into these fields (e.g., from unsanitized user input), it breaks the SSE protocol and could be considered a vulnerability. - **Goal:** Implement validation to ensure `id` and `event` fields do not contain newlines. If invalid multi-line values are provided, FastAPI should trigger a server error. **Decisions Made:** - The AI agent identified `fastapi/sse.py`  …[+490 chars]
  ── context-reset (post-compaction) @call 9
- **9** t+145.3 [10.013/0.1] 8308tok
  - thought: Now update `ServerSentEvent` model to use `_check_no_newlines` for `event`.
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' event: Annotated[ str | None, AfterValidator(_check_no_newlines), Doc( """ Optional event type name. NEW_EOF python3 - <<'PY_EOF' import pathlib, py_ …[+333 chars]
  - → exit=0: edited, compiles
- **10** t+155.4 [9.266/0.1] 8628tok
  - thought: Now update `format_sse_event`.
  - $ cat > /tmp/old.txt <<'OLD_EOF' if event is not None: lines.append(f"event: {event}") if data_str is not None: for line in data_str.splitlines(): lines.append(f"data: {line}") if id is not None: lines.append(f"id: {id}") OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if event is not None: if "\n" in event: raise V …[+735 chars]
  - → exit=0: edited, compiles
- **11** t+164.7 [1.156/0.6] 9074tok
  - thought: Now let's run the repro script again.
  - $ python /tmp/repro_updated.py
  - → exit=0: Testing ServerSentEvent model validation... PASS: ServerSentEvent rejected multi-line event: 1 validation error for ServerSentEvent event Value error, SSE field must not contain newlines [type=value_error, input_value='multi\nline', input_type=str] For further information visit https://errors.pydantic.dev/2.13/v/value_error PASS: ServerSentEvent rejected multi-line id: 1 validation error for ServerSentEvent id Value error, SSE 'id' must not contain newlines [type=value_error, …[+201 chars]
- **12** t+166.4 [4.559/6.2] 9386tok {undeclared-tool}
  - thought: The repro script now passes. I should check if there are any other places where `format_sse_event` is used or where SSE events are created. The issue mentions: "If an app sets an `id` or `event` with multi-line content... FastAPI will make it a server error". I've added validation to both the model and the formatting function. Let's double check the `ServerSentEvent` model for  …[+179 chars]
  - run_skill_script({"args": [], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: fastapi/sse.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\nPASS: ServerSentEvent rejected multi-line event\nPASS: ServerSentEvent rejected multi-line id\nTests: tests/test …[+555 chars]
- **13** t+177.2 [3.872/0.0] 9873tok
  - thought: Wait, the verify output says: `Note: other code calls the functions you changed; check whether each call needs a matching change: format_sse_event: fastapi/routing.py:515, fastapi/routing.py:525` I already checked `fastapi/routing.py` and it calls `format_sse_event` using the values from `ServerSentEvent`. Since I added validation to `format_sse_event` itself, it's covered. Let …[+53 chars]
  - $ sed -n '510,530p' fastapi/routing.py
  - → exit=0: data_str = item.data.model_dump_json() else: data_str = json.dumps(jsonable_encoder(item.data)) else: data_str = None return format_sse_event( data_str=data_str, event=item.event, id=item.id, retry=item.retry, comment=item.comment, ) else: # Plain object: validate + serialize via # stream_item_field (if set) an …[+291 chars]
- **14** t+181.1 [1.082/0.0] 10272tok
  - thought: Yes, it just passes the values to `format_sse_event`. I'm confident in the fix.
  - submit_patch()
  - → ok: {'patch_size': 1528, 'files_changed': 1}
- **15** t+182.2 [0.265/None] 10347tok fin=stop {no-tool-call}
  - thought: Done.
  - (no tool call)
  - → text: 
