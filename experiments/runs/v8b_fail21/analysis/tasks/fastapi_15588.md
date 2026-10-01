# fastapi_15588 — FAILED · wrong-fix (target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix (target tests fail), compacted x1, undeclared-tool-call
- budget: tool calls counted 25 / emitted 27 (malformed 0) · LLM calls 29 · wall 133.9s (LLM 103.1s, tools 10.0s)
- context: max prompt 14660 tok · max completion 461 · compactions 1 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 18 · edits 2/2 ok · tests run 3 (1 after last edit) · max identical streak 1
- near-duplicate consecutive calls 4 · scratch scripts written before the first edit 6
- compaction summaries built from agent history: 0/1
- visible reasoning in 1/28 responses · agent tool results with env errors: 0
- command mix: read_file=7, write-scratch=6, test=3, search=2, edit=2, compile=2, run_skill_script=1, run-script=1, get_status=1, git-status=1, submit_patch=1
- files: gold ['fastapi/sse.py'] (+18/-5) · agent ['fastapi/sse.py'] (+11/-2)
  - `fastapi/sse.py`: first seen call 0, read 1, edited 18, in patch True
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
index 901d82496..74b8dcbbf 100644
--- a/fastapi/sse.py
+++ b/fastapi/sse.py
@@ -33,9 +33,17 @@ class EventSourceResponse(StreamingResponse):
     media_type = "text/event-stream"
 
 
+def _check_sse_field_no_newline(v: str | None) -> str | None:
+    if v is not None and "\n" in v:
+        raise ValueError("SSE field must not contain newlines")
+    return v
+
+
 def _check_id_no_null(v: str | None) -> str | None:
-    if v is not None and "\0" in v:
-        raise ValueError("SSE 'id' must not contain null characters")
+    if v is not None:
+        v = _check_sse_field_no_newline(v)
+        if "\0" in v:
+            raise ValueError("SSE 'id' must not contain null characters")
     return v
 
 
@@ -86,6 +94,7 @@ class ServerSentEvent(BaseModel):
     ] = None
     event: Annotated[
         str | None,
+        AfterValidator(_check_sse_field_no_newline),
         Doc(
             """
             Optional event type name.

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
E             Value error, SSE field must not contain newlines [type=value_error, input_value='first\nsecond', input_type=str]
E               For further information visit https://errors.pydantic.dev/2.13/v/value_error
tests/test_sse.py:230: ValidationError
>       with pytest.raises(ValueError, match=f"SSE '{field_name}' must be a single line"):
E       AssertionError: Regex pattern did not match.
E         Expected regex: "SSE 'id' must be a single line"
E         Actual message: "1 validation error for ServerSentEvent\nid\n  Value error, SSE field must not contain newlines [type=value_error, input_value='first\\nsecond', input_type=str]\n    For further information visit https://errors.pydantic.dev/2.13/v/value_error"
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
E             Value error, SSE field must not contain ne …[+1675 chars]
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [5.028/0.7] 7100tok {undeclared-tool}
  - run_skill_script({"args": ["ServerSentEvent", "SSE", "event"], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': 'find_code: 49 source files, 580 test files (paths relative to the repo root); terms: event, sent, server, serversentevent, sse\nSource files (best first):\n1. fastapi/sse.py (score 15.6)\n L42 class ServerS …[+1939 chars]
- **1** t+5.7 [1.017/0.0] 7961tok
  - read fastapi/sse.py
  - → ok: 150 lines TRUNCATED
- **2** t+6.8 [1.613/0.0] 9527tok
  - read fastapi/sse.py L146-
  - → ok: 77 lines
- **3** t+8.4 [7.757/1.4] 10274tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent, EventSourceResponse from httpx import AsyncClient import asyncio import pytest app = FastAPI() @app.get("/sse") async def sse_endpoint(): # This should fail if validation is implemented yield ServerSentEvent(event="my-event\nbreakout", data="hello") @app.get("/sse-id") as …[+652 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_d2694ac3-757_e3mbfv7g/tmp/repro.py", line 30, in <module> asyncio.run(test_sse_validation()) ~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^ File "/usr/lib/python3.13/asyncio/runners.py", line 196, in run return runner.run(main) ~~~~~~~~~~^^^^^^ File "/usr/lib/python3.13/asyncio/runners.py", line 119, in run return self._loop.run_until_complete(task) ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^ File "/usr/lib/python3.13/a …[+29 chars]
- **4** t+17.5 [11.235/0.6] 11365tok {tool-error}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent, EventSourceResponse from httpx import AsyncClient import asyncio app = FastAPI() @app.get("/sse") async def sse_endpoint(): # This should fail if validation is implemented yield ServerSentEvent(event="my-event\nbreakout", data="hello") @app.get("/sse-id") async def sse_id …[+1168 chars]
  - → error: CommandError: Traceback (most recent call last): File "/tmp/swegemma_sandbox_d2694ac3-757_e3mbfv7g/tmp/repro.py", line 38, in <module> asyncio.run(run()) ~~~~~~~~~~~^^^^^^^ File "/usr/lib/python3.13/asyncio/runners.py", line 196, in run return runner.run(main) ~~~~~~~~~~^^^^^^ File "/usr/lib/python3.13/asyncio/runners.py", line 119, in run return self._loop.run_until_complete(task) ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^ File "/usr/lib/python3.13/asyncio/base_events.py", line 726 …[+29 chars]
- **5** t+29.3 [6.887/0.6] 12573tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent import pytest from pydantic import ValidationError def test_sse_validation(): # Test event validation try: ServerSentEvent(event="my-event\nbreakout", data="hello") print("Event validation failed: accepted multi-line event") except ValidationError: …[+581 chars]
  - → exit=0: Event validation failed: accepted multi-line event Id validation passed: rejected multi-line id Valid event passed
- **6** t+36.8 [0.82/0.0] 12904tok
  - read fastapi/sse.py L31-
  - → ok: 150 lines TRUNCATED
- **7** t+37.6 [7.037/0.5] 14332tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent from pydantic import ValidationError def test_sse_validation(): # Test event validation try: ServerSentEvent(event="my-event\nbreakout", data="hello") print("Event validation failed: accepted multi-line event") except ValidationError: print("Event …[+567 chars]
  - → exit=0: Event validation failed: accepted multi-line event Id validation passed: rejected multi-line id Valid event passed
- **8** t+45.1 [1.023/0.0] 14660tok
  - read fastapi/sse.py L34-
  - → ok: 150 lines TRUNCATED
  ── compaction-summary-request @call 9
     summary the model will continue from: The user has provided a problem statement and a pull request description for the `fastapi/fastapi` repository. **Summary of the task:** The goal is to implement validation for Server Sent Event (SSE) fields. Specifically, the objective is to prevent applications from sending invalid multi-line content in the `id` or `event` fields of an SSE stream. Currently, if an application passes unfiltered multi-line input into these fields, it could potentially break the client. The proposed change ensures that if invalid multi-line values are detected, FastAPI will trigger a server error instead of sending broken data. **Key Information:** - **Problem:** Lack of validation for `id` …[+810 chars]
  ── context-reset (post-compaction) @call 10
- **10** t+54.5 [9.014/0.5] 7289tok {repeat#2}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi import FastAPI from fastapi.sse import ServerSentEvent from pydantic import ValidationError def test_sse_validation(): # Test event validation try: ServerSentEvent(event="my-event\nbreakout", data="hello") print("Event validation failed: accepted multi-line event") except ValidationError: print("Event …[+567 chars]
  - → exit=0: Event validation failed: accepted multi-line event Id validation passed: rejected multi-line id Valid event passed
- **11** t+64.0 [1.053/0.0] 7617tok
  - read fastapi/sse.py L34-40
  - → ok: 7 lines
- **12** t+65.0 [5.833/0.5] 7790tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi.sse import ServerSentEvent from pydantic import ValidationError def test_sse_validation(): # Test event validation try: ServerSentEvent(event="my-event\nbreakout", data="hello") print("Event validation failed: accepted multi-line event") except ValidationError: print("Event validation passed: rejected …[+539 chars]
  - → exit=0: Event validation failed: accepted multi-line event Id validation passed: rejected multi-line id Valid event passed
- **13** t+71.3 [1.063/0.0] 8113tok
  - $ grep -C 5 "_check_id_no_null" fastapi/sse.py
  - → exit=0: """ media_type = "text/event-stream" def _check_id_no_null(v: str | None) -> str | None: if v is not None and "\0" in v: raise ValueError("SSE 'id' must not contain null characters") return v -- """ ), ] = None id: Annotated[ str | None, AfterValidator(_check_id_no_null), Doc( """ Optional event ID. The browser sends this value back as the `Last-Event-ID` header on
- **14** t+72.4 [5.942/0.5] 8372tok {repeat#2}
  - $ cat > /tmp/repro.py <<'EOF' from fastapi.sse import ServerSentEvent from pydantic import ValidationError def test_sse_validation(): # Test event validation try: ServerSentEvent(event="my-event\nbreakout", data="hello") print("Event validation failed: accepted multi-line event") except ValidationError: print("Event validation passed: rejected …[+539 chars]
  - → exit=0: Event validation failed: accepted multi-line event Id validation passed: rejected multi-line id Valid event passed
- **15** t+78.8 [7.385/0.5] 8695tok
  - $ cat > /tmp/repro.py <<'EOF' from fastapi.sse import ServerSentEvent from pydantic import ValidationError def test_sse_validation(): print("Testing multi-line event...") try: ServerSentEvent(event="my-event\nbreakout", data="hello") print("FAILED: accepted multi-line event") except ValidationError: print("PASSED: rejected multi-line event") …[+739 chars]
  - → exit=0: Testing multi-line event... FAILED: accepted multi-line event Testing multi-line id... FAILED: accepted multi-line id Testing valid event... PASSED: accepted valid event Testing valid id... PASSED: accepted valid id
- **16** t+86.7 [1.134/0.0] 9114tok {repeat#2}
  - read fastapi/sse.py L34-40
  - → ok: 7 lines
- **17** t+87.8 [0.949/0.0] 9287tok
  - read fastapi/sse.py L60-100
  - → ok: 41 lines
- **18** t+88.8 [8.415/0.1] 9754tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' def _check_id_no_null(v: str | None) -> str | None: if v is not None and "\0" in v: raise ValueError("SSE 'id' must not contain null characters") return v OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' def _check_sse_field_no_newline(v: str | None) -> str | None: if v is not None and "\n" in v: raise ValueError("SSE field must …[+581 chars]
  - → exit=0: edited
- **19** t+97.3 [0.867/0.1] 10152tok
  - $ python -m py_compile fastapi/sse.py
  - → exit=0: 
- **20** t+98.2 [7.434/0.1] 10219tok
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' event: A …[+656 chars]
  - → exit=0: edited
- **21** t+105.7 [0.677/0.1] 10585tok {repeat#2}
  - $ python -m py_compile fastapi/sse.py
  - → exit=0: 
- **22** t+106.5 [0.617/0.5] 10652tok
  - $ python /tmp/repro.py
  - → exit=0: Testing multi-line event... PASSED: rejected multi-line event Testing multi-line id... PASSED: rejected multi-line id Testing valid event... PASSED: accepted valid event Testing valid id... PASSED: accepted valid id
- **23** t+107.5 [0.813/0.0] 10780tok
  - $ grep -rln "ServerSentEvent" tests | head -3
  - → exit=0: tests/test_sse.py
- **24** t+108.4 [1.38/3.3] 10859tok
  - $ timeout 100 sh -c 'python /tmp/repro.py; python -m pytest tests/test_sse.py -x -q -p no:cacheprovider'
  - → exit=0: Testing multi-line event... PASSED: rejected multi-line event Testing multi-line id... PASSED: rejected multi-line id Testing valid event... PASSED: accepted valid event Testing valid id... PASSED: accepted valid id .................. [100%] 18 passed in 1.15s
- **25** t+113.1 [0.378/0.0] 11042tok
  - get_status()
  - → ok: {'tool_calls_used': 24, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 16, 'max_tool_calls': 40, 'time_seconds_remaining': 245.58612614400045, 'max_time_minutes': 6, 'agent_elapsed_seconds': 114.41387499099983, 'max_turns': 60, 'command_timeout_seconds': 120}
- **26** t+113.5 [0.718/0.0] 11207tok
  - $ git status --short && git diff --stat
  - → exit=0: M fastapi/sse.py fastapi/sse.py | 13 +++++++++++-- 1 file changed, 11 insertions(+), 2 deletions(-)
- **27** t+114.2 [0.349/0.0] 11312tok
  - submit_patch()
  - → ok: {'patch_size': 989, 'files_changed': 1}
- **28** t+114.6 [6.665/None] 11362tok fin=stop {no-tool-call}
  - thought: The issue was that `ServerSentEvent` fields `id` and `event` were not validated to prevent multi-line content, which could break SSE clients if unsanitized input was used. I have implemented the following changes in `fastapi/sse.py`: 1. Added a helper function `_check_sse_field_no_newline` to validate that a string does not contain newline characters. 2. Updated `_check_id_no_n …[+746 chars]
  - (no tool call)
  - → text: 
