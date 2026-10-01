# fastapi_15588 — FAILED · wrong-fix (target tests fail)

- repo `fastapi/fastapi` · end `submitted`
- labels: wrong-fix (target tests fail), compacted x2, undeclared-tool-call
- budget: tool calls counted 20 / emitted 21 (malformed 0) · LLM calls 24 · wall 225.4s (LLM 169.7s, tools 9.1s)
- context: max prompt 14421 tok · max completion 1167 · compactions 2 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 9 · edits 4/6 ok · tests run 3 (2 after last edit) · max identical streak 1
- near-duplicate consecutive calls 2 · scratch scripts written before the first edit 0
- compaction summaries built from agent history: 2/2
- thinking: 21/24 model calls carried thoughts · 6532 completion tokens on those calls
- visible reasoning in 21/22 responses · agent tool results with env errors: 0
- command mix: read_file=7, edit=6, test=3, run_skill_script=1, search=1, run-script=1, view=1, submit_patch=1
- files: gold ['fastapi/sse.py'] (+18/-5) · agent ['fastapi/sse.py'] (+10/-0)
  - `fastapi/sse.py`: first seen call 1, read 1, edited 9, in patch True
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
index 901d82496..01652d00a 100644
--- a/fastapi/sse.py
+++ b/fastapi/sse.py
@@ -39,6 +39,12 @@ def _check_id_no_null(v: str | None) -> str | None:
     return v
 
 
+def _check_no_newlines(v: str | None) -> str | None:
+    if v is not None and "\n" in v:
+        raise ValueError("SSE field must not contain newline characters")
+    return v
+
+
 class ServerSentEvent(BaseModel):
     """Represents a single Server-Sent Event.
 
@@ -86,6 +92,7 @@ class ServerSentEvent(BaseModel):
     ] = None
     event: Annotated[
         str | None,
+        AfterValidator(_check_no_newlines),
         Doc(
             """
             Optional event type name.
@@ -98,6 +105,7 @@ class ServerSentEvent(BaseModel):
     id: Annotated[
         str | None,
         AfterValidator(_check_id_no_null),
+        AfterValidator(_check_no_newlines),
         Doc(
             """
             Optional event ID.
@@ -197,6 +205,7 @@ def format_sse_event(
             lines.append(f": {line}")
 
     if event is not None:
+        _check_no_newlines(event)
         lines.append(f"event: {event}")
 
     if data_str is not None:
@@ -204,6 +213,7 @@ def format_sse_event(
             lines.append(f"data: {line}")
 
     if id is not None:
+        _check_no_newlines(id)
         lines.append(f"id: {id}")
 
     if retry is not None:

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
- **0** t+0.0 [9.467/0.8] 7148tok {undeclared-tool}
  - thought: The issue is about validating Server Sent Event (SSE) fields in FastAPI to prevent applications from sending broken data. Specifically, if `id` or `event` fields contain multi-line content, it should result in a server error. I need to find where SSE is handled in FastAPI. I'll start by searching for "EventSource" or "SSE" or "server sent events".
  - run_skill_script({"args": ["\"SSE\"", "\"Server Sent Event\"", "\"EventSource\""], "file_path": "scripts/find_code.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/find_code.py', 'stdout': "Your edits so far: none\nfind_code: 48 source files, 580 test files (paths relative to the repo root); terms: event, eventsource, sent, server, source, sse\nSource files (best first; similar scores = equall …[+1998 chars]
- **1** t+10.3 [2.007/0.0] 8134tok
  - thought: The most relevant file seems to be `fastapi/sse.py`. It contains `ServerSentEvent` and `format_sse_event`. Let's examine `fastapi/sse.py`.
  - read fastapi/sse.py
  - → ok: 150 lines TRUNCATED
- **2** t+12.3 [2.061/0.0] 9610tok
  - thought: I need to see the rest of `fastapi/sse.py`, especially `format_sse_event`.
  - read fastapi/sse.py L151-
  - → ok: 72 lines
- **3** t+14.4 [7.741/0.0] 10280tok
  - thought: The issue states: "If an app sets an `id` or `event` with multi-line content, I would consider that app broken... With this change, if any app sets invalid multi-line values... FastAPI will make it a server error". In `format_sse_event`, `event` and `id` are added as: ```python if event is not None: lines.append(f"event: {event}") # ... if id is not None: lines.append(f"id: {id …[+621 chars]
  - read fastapi/routing.py L495-575
  - → ok: 81 lines
- **4** t+22.1 [27.374/0.0] 11537tok
  - thought: In `fastapi/routing.py`, `_serialize_sse_item` uses `ServerSentEvent` and calls `format_sse_event`. If the user yields a `ServerSentEvent` object, the `ServerSentEvent` model's validators will run during instantiation. If we add validators to `ServerSentEvent`, it will catch the issue early. However, `format_sse_event` is a public function that could be called directly. But it' …[+3451 chars]
  - $ ls tests/test_sse.py
  - → exit=0: tests/test_sse.py
- **5** t+49.5 [1.031/0.0] 12748tok
  - thought: I'll read `tests/test_sse.py`.
  - read tests/test_sse.py
  - → ok: 150 lines TRUNCATED
- **6** t+50.6 [7.173/1.2] 14383tok
  - thought: I'll create a reproduction script that tries to create a `ServerSentEvent` with newlines in `event` or `id` and checks if it's allowed.
  - $ cat > /tmp/repro.py <<'EOF' from fastapi.sse import ServerSentEvent import pytest def test_sse_newline_event(): try: ServerSentEvent(event="greeting\nnewline", data="hello") print("FAILED: ServerSentEvent allowed newline in event") except ValueError as e: print(f"PASSED: Caught expected error for event newline: {e}") def test_sse_newline_id(): …[+332 chars]
  - → exit=0: FAILED: ServerSentEvent allowed newline in event FAILED: ServerSentEvent allowed newline in id
  ── compaction-summary-request @call 7
     summary the model will continue from: The conversation centers on a task to improve the validation of Server Sent Event (SSE) fields within the `fastapi/fastapi` repository. **Key Information:** * **Problem:** Applications passing multi-line content into the `id` or `event` fields of an SSE stream can send broken data, which may be interpreted as a vulnerability or lead to client-side errors. * **Goal:** Implement validation to ensure that `id` and `event` fields do not contain newline characters, treating such cases as server errors. **Decisions Made:** * The agent identified `fastapi/sse.py` as the core location for SSE handling, specifically the `ServerSentEvent` Pydantic model and the `format_sse_event` f …[+450 chars]
  ── context-reset (post-compaction) @call 8
- **8** t+72.3 [5.014/0.0] 7245tok {repeat#2}
  - thought: The reproduction script confirms that newlines are currently allowed in `event` and `id`. Now I will implement the validation in `fastapi/sse.py`. First, let's read `fastapi/sse.py` again to see where to add the validators.
  - read fastapi/sse.py
  - → ok: 150 lines TRUNCATED
- **9** t+77.3 [15.808/0.1] 8736tok
  - thought: I'll add a `_check_no_newlines` validator and apply it to `event` and `id`. ```python def _check_no_newlines(v: str | None) -> str | None: if v is not None and "\n" in v: raise ValueError("SSE field must not contain newline characters") return v ``` And update `ServerSentEvent`: ```python event: Annotated[ str | None, AfterValidator(_check_no_newlines), Doc( """ Optional event  …[+560 chars]
  - $ cat > /tmp/old.txt <<'OLD_EOF' def _check_id_no_null(v: str | None) -> str | None: if v is not None and "\0" in v: raise ValueError("SSE 'id' must not contain null characters") return v OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' def _check_id_no_null(v: str | None) -> str | None: if v is not None and "\0" in v: raise ValueError("SSE 'id' must not contain …[+591 chars]
  - → exit=0: edited, compiles
- **10** t+93.2 [12.571/0.1] 9447tok {tool-error}
  - thought: Now I'll update the `ServerSentEvent` model to use `_check_no_newlines`.
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None id: Annotated[ str | None, Afte …[+1441 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly
- **11** t+105.9 [1.992/0.0] 10136tok
  - thought: It seems I had a mismatch in the `OLD_EOF` block. Let me re-read the file to be sure about the indentation and content.
  - read fastapi/sse.py L60-95
  - → ok: 36 lines
- **12** t+107.9 [1.353/0.0] 10558tok
  - thought: I need to see more of the file.
  - read fastapi/sse.py L80-120
  - → ok: 41 lines
- **13** t+109.3 [14.3/0.1] 10981tok
  - thought: Ah, I see. The `id` field's docstring has `\\0` which might be escaped differently in the file. Let's try again, carefully. ```python event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None id: Annotated[ str | None, AfterValidator …[+472 chars]
  - $ cat > /tmp/old.txt <<'OLD_EOF' event: Annotated[ str | None, Doc( """ Optional event type name. Maps to `addEventListener(event, ...)` on the browser. When omitted, the browser dispatches on the generic `message` event. """ ), ] = None OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' event: A …[+711 chars]
  - → exit=0: edited, compiles
- **14** t+123.6 [8.985/0.1] 11636tok {tool-error}
  - thought: Now `id`:
  - $ cat > /tmp/old.txt <<'OLD_EOF' id: Annotated[ str | None, AfterValidator(_check_id_no_null), Doc( """ Optional event ID. The browser sends this value back as the `Last-Event-ID` header on automatic reconnection. **Must not contain null (`\0`) characters.** """ ), ] = None OLD_EO …[+801 chars]
  - → error: CommandError: Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly [exit=1] Traceback (most recent call last): File "<stdin>", line 3, in <module> AssertionError: OLD matched 0 times: re-read the lines and copy them exactly
- **15** t+132.7 [7.275/0.1] 12158tok
  - thought: I suspect the `\0` in the docstring is the problem. Let's use a smaller `OLD` block that doesn't include the docstring.
  - $ cat > /tmp/old.txt <<'OLD_EOF' id: Annotated[ str | None, AfterValidator(_check_id_no_null), Doc( OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' id: Annotated[ str | None, AfterValidator(_check_id_no_null), AfterValidator(_check_no_newlines), Doc( NEW_EOF python3 - <<'PY_EOF' import pathlib, py_compile; p = pathlib.Path("f …[+305 chars]
  - → exit=0: edited, compiles
- **16** t+140.1 [1.142/0.6] 12496tok
  - thought: Now let's run the reproduction script again to verify.
  - $ python3 /tmp/repro.py
  - → exit=0: PASSED: Caught expected error for event newline: 1 validation error for ServerSentEvent event Value error, SSE field must not contain newline characters [type=value_error, input_value='greeting\nnewline', input_type=str] For further information visit https://errors.pydantic.dev/2.13/v/value_error PASSED: Caught expected error for id newline: 1 validation error for ServerSentEvent id Value error, SSE field must not contain newline characters [type=value_error, input_value='1\n …[+102 chars]
- **17** t+141.8 [7.557/0.0] 12738tok
  - thought: The reproduction script now passes. I should also check if `format_sse_event` should have these checks. ```python def format_sse_event( *, data_str: Annotated[ str | None, Doc("..."), ] = None, event: Annotated[ str | None, Doc("..."), ] = None, id: Annotated[ str | None, Doc("..."), ] = None, retry: Annotated[ int | None, Doc("..."), ] = None, comment: Annotated[ str | None, D …[+432 chars]
  - $ sed -n '150,222p' fastapi/sse.py
  - → exit=0: ) return self def format_sse_event( *, data_str: Annotated[ str | None, Doc( """ Pre-serialized data string to use as the `data:` field. """ ), ] = None, event: Annotated[ str | None, Doc( """ Optional event type name (`event:` field). """ ), ] = None, id: Annotated[ str | None, Doc( """ Optional event ID (`id:` field). """ ), ] = None, retry: Annotated[ int | None, Doc( """ Optional reconnection time in millisecon …[+904 chars]
- **18** t+149.3 [18.603/0.1] 13602tok
  - thought: Wait, `format_sse_event` is just joining strings. If `event` contains a newline, it will produce multiple lines in the output, which might break the SSE protocol if not handled correctly by the client (or be interpreted as multiple fields). Actually, the SSE spec says: `event` field: "The event type... must not contain newline characters". `id` field: "The event ID... must not  …[+947 chars]
  - $ cat > /tmp/old.txt <<'OLD_EOF' if event is not None: lines.append(f"event: {event}") if data_str is not None: for line in data_str.splitlines(): lines.append(f"data: {line}") if id is not None: lines.append(f"id: {id}") OLD_EOF cat > /tmp/new.txt <<'NEW_EOF' if event is not None: _check_no_newlines(event) lin …[+614 chars]
  - → exit=0: edited, compiles
- **19** t+168.0 [10.837/0.6] 14421tok
  - thought: Now I'll update the reproduction script to also test `format_sse_event` directly.
  - $ cat > /tmp/repro.py <<'EOF' from fastapi.sse import ServerSentEvent, format_sse_event import pytest def test_sse_newline_event(): try: ServerSentEvent(event="greeting\nnewline", data="hello") print("FAILED: ServerSentEvent allowed newline in event") except ValueError as e: print(f"PASSED: Caught expected error for event newline: {e}") def test_ …[+1000 chars]
  - → exit=0: PASSED: Caught expected error for event newline: 1 validation error for ServerSentEvent event Value error, SSE field must not contain newline characters [type=value_error, input_value='greeting\nnewline', input_type=str] For further information visit https://errors.pydantic.dev/2.13/v/value_error PASSED: Caught expected error for id newline: 1 validation error for ServerSentEvent id Value error, SSE field must not contain newline characters [type=value_error, input_value='1\n …[+201 chars]
  ── compaction-summary-request @call 20
     summary the model will continue from: The conversation follows an AI agent (`swe_agent`) working to prevent the transmission of broken data in Server Sent Events (SSE) within the `fastapi/fastapi` repository. **Key Information:** * **The Problem:** The `id` and `event` fields of an SSE stream currently allow newline characters. According to the SSE protocol, this is invalid and can lead to client-side errors or be interpreted as a vulnerability. * **The Goal:** Ensure that any attempt to set multi-line content in the `id` or `event` fields results in a server error. **Decisions Made:** * **Validation Strategy:** The agent decided to implement validation within the `ServerSentEvent` Pydantic model in `fastapi/ …[+804 chars]
  ── context-reset (post-compaction) @call 21
- **21** t+198.3 [4.184/5.3] 6540tok {undeclared-tool}
  - thought: Everything looks good now. I'll run verify.py.
  - run_skill_script({"args": ["\"/tmp/repro.py\""], "file_path": "scripts/verify.py", "skill_name": "swe-kit"})
  - → success: {'skill_name': 'swe-kit', 'file_path': 'scripts/verify.py', 'stdout': 'Changed files: fastapi/sse.py\nImport check: 1 changed module(s)\nRepro (/tmp/repro.py): exit 0\n Value error, SSE field must not contain newline characters [type=value_error, input_value=\'greeting\\nnewline\ …[+1087 chars]
- **22** t+207.8 [3.099/0.0] 7038tok
  - thought: The verify script says "Note: ignored arguments that are not test files: \"/tmp/repro.py\"". This is because `verify.py` only runs tests from the `tests/` directory if provided as arguments. But it did run the repro script because it was at `/tmp/repro.py`. Wait, let me check the output of `verify.py` again. `Repro (/tmp/repro.py): exit 0` It did run the repro script. I'm confident now.
  - submit_patch()
  - → ok: {'patch_size': 1374, 'files_changed': 1}
- **23** t+210.9 [0.111/None] 7203tok fin=stop {no-tool-call}
  - (no tool call)
  - → empty: 
