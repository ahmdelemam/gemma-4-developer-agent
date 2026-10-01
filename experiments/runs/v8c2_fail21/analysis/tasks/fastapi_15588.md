# fastapi_15588 — RESOLVED · resolved

- repo `fastapi/fastapi` · end `submitted`
- labels: resolved, malformed-calls x1, compacted x1, undeclared-tool-call
- budget: tool calls counted 14 / emitted 16 (malformed 1) · LLM calls 18 · wall 96.4s (LLM 67.6s, tools 8.1s)
- context: max prompt 14827 tok · max completion 510 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 7 · edits 2/2 ok · tests run 4 (1 after last edit) · max identical streak 2
- near-duplicate consecutive calls 1 · scratch scripts written before the first edit 0
- compaction summaries built from agent history: 0/1
- malformed calls: 1 from call 2 · recovered afterwards: True (edit_file: 0 malformed, valid edit landed later: None) · shapes {'value-split-into-bogus-keys': 1}
- visible reasoning in 1/17 responses · agent tool results with env errors: 0
- command mix: read_file=4, test=4, edit=2, run_skill_script=1, run-script=1, get_status=1, search=1, submit_patch=1, write-scratch=1
- files: gold ['fastapi/sse.py'] (+18/-5) · agent ['fastapi/sse.py'] (+8/-4)
  - `fastapi/sse.py`: first seen call 0, read 1, edited 7, in patch True
- hidden tests: {'passed': 24} · target tests (added by test_patch): 3 · failed target 0 · failed other 0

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
index 901d82496..79363f8d4 100644
--- a/fastapi/sse.py
+++ b/fastapi/sse.py
@@ -33,9 +33,12 @@ class EventSourceResponse(StreamingResponse):
     media_type = "text/event-stream"
 
 
-def _check_id_no_null(v: str | None) -> str | None:
-    if v is not None and "\0" in v:
-        raise ValueError("SSE 'id' must not contain null characters")
+def _check_sse_field_single_line(v: str | None, field_name: str) -> str | None:
+    if v is not None:
+        if "\n" in v or "\r" in v:
+            raise ValueError(f"SSE '{field_name}' must be a single line")
+        if "\0" in v:
+            raise ValueError(f"SSE '{field_name}' must not contain null characters")
     return v
 
 
@@ -86,6 +89,7 @@ class ServerSentEvent(BaseModel):
     ] = None
     event: Annotated[
         str | None,
+        AfterValidator(lambda v: _check_sse_field_single_line(v, "event")),
         Doc(
             """
             Optional event type name.
@@ -97,7 +101,7 @@ class ServerSentEvent(BaseModel):
     ] = None
     id: Annotated[
         str | None,
-        AfterValidator(_check_id_no_null),
+        AfterValidator(lambda v: _check_sse_field_single_line(v, "id")),
         Doc(
             """
             Optional event ID.

```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [7.915/0.7] 7159tok {undeclared-tool}
  - run_skill_script({"args": ["ServerSentEvent", "SSE"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': 'Your edits so far: none\nfind_code: 48 source files, 580 test files (paths relative to the repo root); terms: event, sent, server, serversentevent, sse\nSource files (best first):\n1. fastapi/sse.py (score …[+2164 chars]
- **1** t+8.6 [1.046/0.0] 8083tok
  - read fastapi/sse.py
  - → ok: 150 lines TRUNCATED
- **2** t+9.7 [1.757/0.0] 9511tok {malformed-args}
  - read fastapi/sse.py
  - raw args (missing [], unexpected ['end_line"', 'start_line"']): `{"filepath": "fastapi/sse.py", "start_line\"": 150, "end_line\"": 222}`
  - → ok: 150 lines TRUNCATED
- **3** t+11.5 [1.58/0.0] 10955tok
  - read fastapi/sse.py L150-
  - → ok: 73 lines
- **4** t+13.1 [6.554/1.4] 11601tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent, EventSourceResponse from fastapi.testclient import TestClient import pytest app = FastAPI() @app.get("/sse") async def sse_endpoint(): # This should be allowed (data can be multi-line) yield ServerSentEvent(data="line1\nline2") # This should be forbidden (event and id …[+494 chars]
  - → exit=0: 
- **5** t+21.0 [5.43/0.6] 11896tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi.sse import ServerSentEvent import pytest def test_sse_validation(): # data can be multi-line ServerSentEvent(data="line1\nline2") # event should be single-line try: ServerSentEvent(event="event1\nevent2") print("Failed: event multi-line allowed") except ValueError as e: print(f"Caught exp …[+315 chars]
  - → exit=0: Failed: event multi-line allowed Failed: id multi-line allowed
  - ⟳ identical call and result repeated 1 more time(s): calls 6–6
- **7** t+33.1 [7.862/0.1] 12452tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' def _check_id_no_null(v: str | None) -> str | None: if v is not None and "\0" in v: raise ValueError("SSE 'id' must not contain null characters") return v OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' def _check_sse_field_single_line(v: str | None, field_name: str) -> str | None: if v is not None: if "\n" in v or "\r" in v: …[+509 chars]
  - → exit=0: edited
- **8** t+41.1 [0.837/0.0] 12818tok {repeat#2}
  - read fastapi/sse.py
  - → ok: 150 lines TRUNCATED
- **9** t+41.9 [12.923/0.1] 14279tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None id: Annotated[ str | None, Afte …[+1397 chars]
  - → exit=0: edited
- **10** t+54.9 [0.652/0.6] 14827tok
  - $ python /tmp/repro.py
  - → exit=0: Caught expected error for event: 1 validation error for ServerSentEvent event Value error, SSE 'event' must be a single line [type=value_error, input_value='event1\nevent2', input_type=str] For further information visit https://errors.pydantic.dev/2.13/v/value_error Caught expected error for id: 1 validation error for ServerSentEvent id Value error, SSE 'id' must be a single line [type=value_error, input_value='id1\nid2', input_type=str] For further information visit https:// …[+38 chars]
  ── compaction-summary-request @call 11
     summary the model will continue from: The conversation consists of a problem statement and a set of instructions for an AI agent to implement a feature in the `fastapi/fastapi` repository. ### Summary **Objective:** Implement validation for Server-Sent Event (SSE) fields (`id` and `event`) to prevent applications from sending broken data (specifically multi-line content) to clients. **Key Details:** * **Rationale:** Preventing "broken" apps from passing unsanitized, multi-line input directly into SSE fields, which could break the client-side parsing. * **Proposed Behavior:** If an application attempts to set an `id` or `event` with multi-line content, FastAPI should trigger a server error. * **Scope:** This i …[+521 chars]
  ── context-reset (post-compaction) @call 12
- **12** t+63.4 [3.016/0.0] 6352tok
  - get_status()
  - → ok: {'tool_calls_used': 11, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 29, 'max_tool_calls': 40, 'time_seconds_remaining': 292.42040048600006, 'max_time_minutes': 6, 'agent_elapsed_seconds': 67.57960078699989, 'max_turns': 60, 'command_timeout_seconds': 120}
- **13** t+66.4 [0.837/0.0] 6511tok
  - $ grep -rln "ServerSentEvent" tests | head -3
  - → exit=0: tests/test_sse.py
- **14** t+67.3 [0.969/3.5] 6584tok
  - $ timeout 100 python -m pytest tests/test_sse.py -x -q -p no:cacheprovider
  - → exit=0: .................. [100%] 18 passed in 1.20s
- **15** t+71.7 [0.297/0.0] 6683tok
  - submit_patch()
  - → ok: {'patch_size': 1277, 'files_changed': 1}
- **16** t+72.0 [4.354/0.5] 6729tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi.sse import ServerSentEvent from pydantic import ValidationError def test_sse_validation(): try: ServerSentEvent(event="event1\nevent2") except ValidationError as e: print(f"Caught expected error for event: {e}") else: print("Failed to catch multi-line event") try: ServerSentEvent(id="id1\ …[+229 chars]
  - → exit=0: Caught expected error for event: 1 validation error for ServerSentEvent event Value error, SSE 'event' must be a single line [type=value_error, input_value='event1\nevent2', input_type=str] For further information visit https://errors.pydantic.dev/2.13/v/value_error Caught expected error for id: 1 validation error for ServerSentEvent id Value error, SSE 'id' must be a single line [type=value_error, input_value='id1\nid2', input_type=str] For further information visit https:// …[+38 chars]
- **17** t+76.9 [6.059/None] 7124tok fin=stop {no-tool-call}
  - thought: The issue was that `ServerSentEvent` fields `id` and `event` were not validated to ensure they were single-line strings, which could lead to broken SSE streams if applications passed unsanitized multi-line input. I have implemented this validation by using `AfterValidator` with the existing `_check_sse_field_single_line` helper function for both the `event` and `id` fields in ` …[+608 chars]
  - (no tool call)
  - → text: 
