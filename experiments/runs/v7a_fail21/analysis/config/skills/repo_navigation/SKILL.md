---
name: repo_navigation
description: Rank likely source files from issue identifiers, then grep if needed.
---

Pass distinctive issue tokens (backticked names, `foo.py`, class/function ids) to `scripts/locate_files.py`.
If ranked output is empty, run `scripts/rg_search.py` with one symbol pattern.
Use `search_similar_code` only on a symbol from those hits — not on the full issue text.
