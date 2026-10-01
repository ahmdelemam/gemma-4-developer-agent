---
name: swe-kit
description: Ranked code search for the repository in /workspace. Run scripts/find_code.py with issue terms to get the most likely source files and the functions/classes that match.
---

# swe-kit

Call the run_skill_script tool with three arguments: skill_name set to swe-kit, file_path set to
scripts/find_code.py, and args set to a list of 2-6 search terms.

- Terms: function/class/option names, module names, or a whole error message as one term.
- Output: up to 10 source files ranked by relevance. Under each file, the functions and
  classes (including async ones) whose names or bodies match, with line numbers.
- Test files are listed separately at the end.
- Then read the best candidates with read_file and a line range.
