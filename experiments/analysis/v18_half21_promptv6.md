# v18 half-set verification: prompt v6 + cap 2048 (plan Phase 2)

- Run: `v18_half21_v6_colab_0930_2119` · tree `3621f3396d02` (prompt v6 `e0fb1f6`, cap 2048, penalty 0.2 kept)
- Set: `experiments/tasks_v6_half.txt` — 11 guard (resolved on v15) + 10 no-commit (0/10 resolved, 10/10 empty on v15)
- A100@32k, vllm 0.19.1, swegemma 0.2.7, wheelhouse v25 (v26 404s — see `2a9c581`); run relaunched once after the wheelhouse fix
- **Verdict: NOT submitted.** Pre-declared bar: no-commit >= 3/10 resolved (got 0/10) and <= 2 empty (got 6/10). Guard clause passed (10/11).
- Note: the day's Kaggle slot was used by a **non-team-pipeline submission** (`56717830`, "v7a: ... temp 0.5, ...; fail21 5/21 raw, 7/21 adj", 22:13 CEST) — not from this run.

## Result

| | v18 | v15 (same tasks) | v15 (48-rich) |
|---|---|---|---|
| resolved (21-set) | **10/21** | 11/21 | 11/48 |
| guard | 10/11 (3777 lost) | 11/11 | 11/11 |
| no-commit resolved | 0/10 | 0/10 | — |
| no-commit empty | 6/10 | 10/10 | 21/48 empty |
| achievable basis | 10/20 (3472 is oracle-unwinnable) | 11/20 | 11/43 |

Flips (v15 → v18, 21 shared): **gained 0, lost 1** (rich_3777). Empty→patched: 3180, 3470, 3472, 3934. Still empty: 3006, 3278, 3486, 3521, 3938, 4079 (3521 = turn-limit).

## M1 metrics: every v6 target moved, resolves did not

| metric | v18 | v15 | reading |
|---|---|---|---|
| zero-count ranked searches | 0 (of 46) | 18 (of 89) | F5 recipe adopted — a miss now prints nothing |
| malformed calls | 3/858 | 78/~1878 | F4 (nl/sed reads + simpler shapes) worked |
| runaway completions | 0 | 4 | F1 cap 2048 works |
| hung calls | 0 | 2 | F9 timeout rule works |
| no-bug conclusions | 1 (4079) | 11 | the invariant changed the words of most empties |
| first-edit call (median) | 22 | 34 | earlier edits, still after heavy search |
| tasks with no edit attempt | 5/21 | 21/48 empty-never-edited | |
| no-commit patches landed | 4/10 | 0/10 | 3934(455B) 3180(487B) 3470(543B) 3472(838B) |
| mean tool calls | 35.5 | ~39 | |
| no-tool tasks | 0 | 0 | early gate passed (27.4 mean over first 7) |

## Why the resolves stayed flat

1. **The loop-to-cap class survived intact.** Six failures never edited anything; five ran to the 50-tool cap and submitted empty. rich_3777: *"identical call and result repeated 14 more time(s): calls 37–50"*; rich_3006: alternating pair to repeat#17; rich_3486/3278: repeats + tool errors to the cap. At temperature 0.2 with thinking off, the v6 anti-repeat text is ignored exactly as the plan predicted (RC2: "loops are a decoding fixed point; nothing in the stack breaks them"). This is now THE binding constraint on the no-commit set.
2. **Incomplete multi-file fixes** (the other v6 target): 3180 patched `cells.py`, never `_wrap.py`; 3934 patched `live.py`, never `live_render.py` — both stopped after the first file despite the SCOPE-IT-FIRST item.
3. **Content failures**: 3470 wrong fix on console.py; 3472 wrong fix (and unwinnable anyway — `test_attrs_broken_310` fails with gold, per the oracle).
4. 3521 burned all 80 turns on malformed-free but unproductive calls (4 tests run, no patch landed).

## Implications for the plan

- **Promote F2/F3 (Phase 3 arms) to the next runs.** Rendering/malformed/hang classes are now cheap-fixed; the remaining points sit in loop-then-empty behavior, which only decoding changes target. F2 (temp 0.7/top_k 64) on this same 21-set is the cheapest next measurement (~6 CU).
- **F8 (edit mechanism) is less urgent than the plan assumed**: when the model edits, edits land (29 attempts, 3 malformed, 0 edit-tool errors); the problem is starting the edit at all.
- The empty-patch invariant does not stop an out-of-budget model from calling submit_patch empty (5×). If F2/F3 don't move empties much, a hard runtime mechanism (not prompt text) is the fallback.
- read_file is still the model's default for ranged reads (175 calls, 3 malformed) even though v6 stopped teaching it; detaching it remains an open smoke test.

## Provenance

- Supervisor log + bar: `~/.hermes/cache/scratch/v18_half21_report.md`; digest: `analysis/summary.md` (this dir).
- Execution order followed `data/tasks.jsonl` (not the task-file comment order): 4079, 3718, 3934, ... — relevant when reading progress.json.
- Cost: 6.96 CU (19.39 → 12.43), including the failed first setup; VM stopped.
