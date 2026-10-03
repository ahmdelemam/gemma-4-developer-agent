---
name: swe-kit
description: Code search and patch verification for the repository in /workspace. scripts/find_code.py ranks the source files for issue terms; scripts/verify.py checks a patch (imports, forbidden files, missed sites, repro, covering tests) before submit.
---

# swe-kit

Call the run_skill_script tool with three arguments: skill_name set to swe-kit, file_path set to the script, and
args set to a list of strings.

scripts/find_code.py (args: 2-6 search terms)
- Terms: function/class/option names, module names, or a whole error message as one term.
- Output: your edits so far, terms earlier searches found in no .py file, up to 10 source files ranked by relevance
  with their matching functions and line numbers, terms found in no file, a `sed -n` read command for each of the
  top 3, and related test files.
- Files marked "about equal to #1" are as likely as #1: read them before choosing.

scripts/verify.py (args: [] or a list of test files)
- Run it after your last edit. It lists the changed files, checks that changed modules import, flags edited
  test/config files and scratch files, shows where the code you replaced still exists, lists code calling the
  functions you changed and the existing messages next to a message you added, runs /tmp/repro.py (and, when it
  passes, on the original code too) and the tests that cover the change, and reruns failing test files on the
  original code so only failures you caused count.
- Ends with OK, UNVERIFIED (no test ran: pass the covering test files as args; or the repro gives the same result on
  the original code: make it assert the expected behaviour) or PROBLEMS (repro still failing, new test failures,
  import errors, forbidden/scratch files, or a replaced name still used elsewhere).
