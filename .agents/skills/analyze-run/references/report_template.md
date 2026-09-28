# Report template

Save as `experiments/analysis/<run_id>.md`. Headings are fixed so reports from different runs can be compared; content
under each is yours. Delete a section only if it truly has nothing (say so in one line instead of leaving it empty).

```markdown
# Run analysis: <run_id>

*<date> · agent: <agent.yaml description / variant> · n=<tasks> · budget <tool calls>/<turns>/<minutes> · <GPU>*

## TL;DR
- Score: raw X/n (Y%); measurement-corrected X'/n' (tasks whose hidden tests could not run excluded) — and how many
  of the excluded patches look correct.
- 3–5 bullets: the findings that change what we do next, each with a number.
- Next run: the one change to test first, and the expected effect.

## 1. Measurement check
Env/infra problems, fidelity gaps vs Kaggle (budget, GPU, versions), noise level (1 task = N pts). What must be fixed
in the eval before trusting the next score.

## 2. Where the tasks went
Funnel table (gold file seen → opened → patch → gold file in patch → submitted → resolved) and the category table:
| Category | Tasks | IDs | Recoverable if fixed |

## 3. Root causes (ranked by recoverable tasks)
One subsection per cause: what happens (mechanism), evidence (counts + 1–2 concrete task/call citations, a short
quoted thought or raw arg if it makes it click), why the current config doesn't prevent it, what the research
reports say (cite section, with evidence strength).

## 4. Per-task table
| Task | Result | Category | First decisive mistake (call #) | Lever | Conf. |
Include resolved tasks (category "resolved", note any warning tags).

## 5. Near misses
Tasks closest to passing and exactly what was missing.

## 6. What worked
Traits of the resolved trajectories worth reinforcing (and usable as RFT data).

## 7. Recommended actions
| # | Change (file) | Targets (ids) | Expected +tasks | Confidence | Cost | Risk | Validate by |
Then for each of the top 3: the concrete diff/text, and the experiment design (which tasks to rerun, which digest
metric must move, what would falsify it).

## 8. Open questions / experiments
Things the data can't settle yet, and the smallest run that would settle each.

## Appendix: config as run
Key settings from the run's `analysis/config/` and any drift vs current `agent/`.
```
