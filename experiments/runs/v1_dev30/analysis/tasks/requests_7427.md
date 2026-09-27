# requests_7427 — FAILED · wrong-fix (target tests fail)

- repo `psf/requests` · end `submitted`
- labels: wrong-fix (target tests fail)
- budget: tool calls counted 10 / emitted 12 (malformed 0) · LLM calls 13 · wall 49.2s (LLM 39.2s, tools 2.4s)
- context: max prompt 7976 tok · max completion 352 · compactions 0 · nudges 0 · no-tool turns 1 · length stops 0
- work: first edit at call 4 · edits 2/2 ok · tests run 1 (1 after last edit) · max identical streak 1
- visible reasoning in 1/13 responses · agent tool results with env errors: 0
- command mix: search=2, write-scratch=2, edit_file=2, compile=2, read_file=1, test=1, get_status=1, submit_patch=1
- files: gold ['src/requests/utils.py'] (+4/-2) · agent ['src/requests/utils.py'] (+1/-1)
  - `src/requests/utils.py`: first seen call 0, read 1, edited 4, in patch True
- hidden tests: {'failed': 1, 'passed': 215, 'skipped': 13} · target tests (added by test_patch): 2 · failed target 1 · failed other 0
  - FAILED `tests/test_utils.py::test_should_bypass_proxies_no_proxy_domain_boundary[http://www.newdomain.com:1234/-True]` (target)

## Issue
```text
Port bpo-39057 to Requests

This PR ports a [fix](https://bugs.python.org/issue39057) from CPython to constrain no_proxy behavior to domain boundaries. This was originally undefined behavior when Requests implemented `no_proxy` support but has since had bug fixes released in both CPython and Curl. We'll follow suit to conform with ecosystem expectations and resolve long standing issue #4795.
```
## Gold patch
```diff
--- a/src/requests/utils.py
+++ b/src/requests/utils.py
@@ -851,9 +851,11 @@ def get_proxy(key: str) -> str | None:
                 host_with_port += f":{parsed.port}"
 
             for host in no_proxy_hosts:
+                host = host.lstrip(".")
+                if hostname == host or host_with_port == host:
+                    return True
+                host = "." + host
                 if hostname.endswith(host) or host_with_port.endswith(host):
-                    # The URL does match something in no_proxy, so we don't want
-                    # to apply the proxies on this URL.
                     return True
 
     with set_environ("no_proxy", no_proxy_arg):
```
## Hidden-test expectations (added test_patch lines that pin exact behavior)
```text
assert should_bypass_proxies(url, no_proxy=no_proxy) == expected
```
## Agent patch
```diff
diff --git a/src/requests/utils.py b/src/requests/utils.py
index e69ad0d7..47c3eb96 100644
--- a/src/requests/utils.py
+++ b/src/requests/utils.py
@@ -851,7 +851,7 @@ def should_bypass_proxies(url: str, no_proxy: str | None) -> bool:
                 host_with_port += f":{parsed.port}"
 
             for host in no_proxy_hosts:
-                if hostname.endswith(host) or host_with_port.endswith(host):
+                if host == hostname or host == host_with_port or hostname.endswith(f".{host}") or host_with_port.endswith(f":{host}") or (host.startswith(".") and (hostname.endswith(host) or host_with_port.endswith(host))):
                     # The URL does match something in no_proxy, so we don't want
                     # to apply the proxies on this URL.
                     return True

```
## Hidden-test failure excerpt
```text
>       assert should_bypass_proxies(url, no_proxy=no_proxy) == expected
E       AssertionError: assert False == True
E        +  where False = should_bypass_proxies('http://www.newdomain.com:1234/', no_proxy='localhost, anotherdomain.com, newdomain.com:1234, .d.o.t')
tests/test_utils.py:867: AssertionError
```
## Timeline
`call t+s [llm_s/tool_s] ptok` then action → result. Flags in {braces}. Thought text is the model's visible reasoning.
- **0** t+0.0 [2.198/0.0] 3668tok
  - $ grep -rn "no_proxy" src/requests | head -30
  - → exit=0: src/requests/sessions.py:840: no_proxy = proxies.get("no_proxy") if proxies is not None else None src/requests/sessions.py:841: env_proxies = get_environ_proxies(url, no_proxy=no_proxy) src/requests/utils.py:765: Very simple check of the cidr format in no_proxy variable. src/requests/utils.py:810:def should_bypass_proxies(url: str, no_proxy: str | None) -> bool: src/requests/utils.py:822: # First check whether no_proxy is defined. If it is, check that the URL src/requests/uti …[+178 chars]
- **1** t+2.2 [1.202/0.0] 4397tok
  - read src/requests/utils.py L810-870
  - → ok: 61 lines
- **2** t+3.4 [5.641/0.2] 5145tok
  - $ cat > /tmp/repro.py <<'EOF' import requests import os # Mocking environment variables for no_proxy os.environ['no_proxy'] = 'example.com' # This should be bypassed because it matches example.com print(f"Bypass example.com: {requests.utils.should_bypass_proxies('http://example.com', None)}") # This should NOT be bypassed because it's a different domain (subdomain is okay, but …[+401 chars]
  - → exit=0: Bypass example.com: True Bypass notexample.com: True Bypass sub.example.com: True
- **3** t+9.3 [7.653/0.2] 5462tok
  - $ cat > /tmp/repro.py <<'EOF' import requests import os # Mocking environment variables for no_proxy os.environ['no_proxy'] = 'example.com' # This should be bypassed because it matches example.com print(f"Bypass example.com: {requests.utils.should_bypass_proxies('http://example.com', None)}") # This should NOT be bypassed because it's a different domain print(f"Bypass notexamp …[+700 chars]
  - → exit=0: Bypass example.com: True Bypass notexample.com: True Bypass sub.example.com: True Bypass example.com with .example.com: True Bypass sub.example.com with .example.com: True Bypass notexample.com with .example.com: False
- **4** t+17.1 [4.839/0.0] 5926tok
  - edit src/requests/utils.py old=5L/285c new=5L/438c
  - → ok: occurrences=1 strategy=exact
- **5** t+22.0 [1.175/0.1] 6408tok {tool-error}
  - $ python3 -m py_compile src/requests/utils.py && python3 /tmp/repro.py
  - → error: CommandError: File "src/requests/utils.py", line 854 if host == hostname or host == host_with_port or hostname.endswith(f\".{host}\") or host_with_port.endswith(f\":{host}\") or (host.startswith(\".\") and (hostname.endswith(host) or host_with_port.endswith(host))): ^ SyntaxError: unexpected character after line continuation character [exit=1] File "src/requests/utils.py", line 854 if host == hostname or host == host_with_port or hostname.endswith(f\".{host}\") or host_with_p …[+28 chars]
- **6** t+23.3 [5.813/0.0] 6743tok
  - edit src/requests/utils.py old=5L/438c new=5L/432c
  - → ok: occurrences=1 strategy=exact
- **7** t+29.1 [1.167/0.3] 7323tok {repeat#2}
  - $ python3 -m py_compile src/requests/utils.py && python3 /tmp/repro.py
  - → exit=0: Bypass example.com: True Bypass notexample.com: False Bypass sub.example.com: True Bypass example.com with .example.com: True Bypass sub.example.com with .example.com: True Bypass notexample.com with .example.com: False
- **8** t+30.5 [0.81/0.0] 7477tok
  - $ grep -rln "should_bypass_proxies" tests | head -10
  - → exit=0: tests/test_utils.py
- **9** t+31.3 [0.962/1.6] 7559tok
  - $ timeout 100 python -m pytest tests/test_utils.py -x -q -p no:cacheprovider
  - → exit=0: ..s..................................................................... [ 32%] ........................................................................ [ 65%] ...........................................................sssssssssss.. [ 98%] ...s [100%] 207 passed, 13 skipped in 0.30s [stderr] [2026-09-27 10:54:00,272] WARNING in core: flasgger is not installed; serving the static landing page at / and skipping the Swagger UI and /spec.json.
- **10** t+33.9 [0.339/0.0] 7766tok
  - get_status()
  - → ok: {'tool_calls_used': 10, 'patch_submitted': False, 'patch_size': 0, 'tool_calls_remaining': 30, 'max_tool_calls': 40, 'time_seconds_remaining': 325.701998687, 'max_time_minutes': 6, 'agent_elapsed_seconds': 34.298002175999954, 'max_turns': 60, 'command_timeout_seconds': 120}
- **11** t+34.3 [0.34/0.0] 7926tok
  - submit_patch()
  - → ok: {'patch_size': 805, 'files_changed': 1}
- **12** t+34.7 [7.065/None] 7976tok fin=stop {no-tool-call}
  - thought: The issue was that `should_bypass_proxies` in `src/requests/utils.py` used a simple `.endswith(host)` check, which allowed domains like `notexample.com` to be incorrectly bypassed when `no_proxy` was set to `example.com`. I have updated the logic to ensure that the bypass only occurs if: 1. The host matches exactly. 2. The host ends with `.{host}` (ensuring it's a subdomain). 3 …[+777 chars]
  - (no tool call)
  - → text: 
