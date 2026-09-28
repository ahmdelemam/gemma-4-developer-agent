# Run analysis: v2_rich11_eval_3

*2026-09-28 · agent: v2_hierarchical_graph_localizer · n=11 · budget 50 calls / 50 turns / 6 min · NVIDIA A100-SXM4-40GB*

## TL;DR
- **Score**: Raw **6/11 (54.5%)**; Measurement-corrected **7/10 (70.0%)**.
  - `rich_3067` flipped back from CRASH to **PASS** (+9.1%) with directory exclusions and anti-loop rules.
  - `rich_3454` maintained its clean **PASS** (10 tool calls, 51.8s) with test checkout guard.
  - `rich_3935` timed out after re-invoking the subagent and repeating queries.
  - `rich_3064` attempted an early return (`if self.header is None or self.body is None: return`) instead of rendering present sections defensively.
- **Key Findings**:
  1. **Directory Exclusions Fixed `rich_3067`**: By excluding `benchmarks/` and `docs/`, `rich_3067` did not get trapped in snippet logs and resolved cleanly.
  2. **Removal of `search_similar_code` Needed**: Semantic search queries against `data/embeddings/` consistently return squashed 0.999 cosine similarities that mislead the agent. As per user direction, we should rely exclusively on `data/graphs/` (`get_code_neighbors`, `get_code_subgraph`), grep, and direct AST inspection.
  3. **Partial Structure Rendering**: In `rich_3064`, early returning when an optional child element is missing breaks partial table rendering. Defensive independent `if` blocks for each section are required.
- **Next Run**: Strip `search_similar_code` completely from all agent configs/prompts, fix partial rendering guidance, and run the complete 48-task `rich_*` benchmark suite (`experiments/all_rich_tasks.txt`).

---

## 1. Measurement check
- **Eval-Env Artifacts (`suspect-preexisting-test-failure`)**:
  - `tests/test_markdown.py::test_inline_code` and `test_markdown_render` fail in both `rich_3130` and `rich_3064` due to sandbox pygments palette output differences.
  - In `rich_3130`, all 3 added target assertions passed.
- **Infra & Budgets**:
  - 0 tool call formatting errors (0/282 emitted = 0.0%).
  - 1 timeout: `rich_3935` reached the 6-minute cap after 43 calls.

---

## 2. Where the tasks went

### Funnel Table
| Stage | Tasks | % |
|---|---|---|
| Gold file appeared in tool output | 10 | 90.9% |
| Gold file opened / edited | 10 | 90.9% |
| Non-empty patch generated | 9 | 81.8% |
| Patch touches gold file | 9 | 81.8% |
| Called submit_patch | 10 | 90.9% |
| Resolved (raw) | 6 | 54.5% |
| Resolved (measurement-corrected) | 7 | 63.6% |

### Category Table
| Category | Tasks | IDs | Recoverable if fixed |
|---|---|---|---|
| Resolved | 6 | `rich_3882`, `rich_3905`, `rich_3518`, `rich_3454`, `rich_3067`, `rich_3006` | - |
| Env measurement failure (target tests pass) | 1 | `rich_3130` | 1 (`rich_3130`) |
| Partial structure early return | 1 | `rich_3064` | 1 (`rich_3064`) |
| Turn budget exhaustion / subagent re-invocation | 1 | `rich_3935` | 1 (`rich_3935`) |
| Border style regression | 1 | `rich_3718` | 1 (`rich_3718`) |
| Sparse issue description ("Fix #3104") | 1 | `rich_3105` | 0 |

---

## 3. Per-task table

| Task | Result | Category | First Decisive Mistake (call #) | Recommended Lever | Confidence |
|---|---|---|---|---|---|
| `rich_3006` | PASS | resolved | - | - | High |
| `rich_3067` | PASS | resolved | - | (Flipped to PASS via directory exclusions) | High |
| `rich_3454` | PASS | resolved | - | (Maintained PASS via test checkout) | High |
| `rich_3518` | PASS | resolved | - | - | High |
| `rich_3882` | PASS | resolved | - | - | High |
| `rich_3905` | PASS | resolved | - | - | High |
| `rich_3130` | FAIL* | env-measurement | None (all 3 target tests passed) | Pygments version pin | High |
| `rich_3064` | FAIL | wrong-fix | Call 9 (early returned instead of defensive render) | Prompt (`prompts/system.md`) | High |
| `rich_3935` | FAIL | timeout | Call 2 (re-invoked subagent, burned turns) | Remove embedding tool / enforce single subagent call | High |
| `rich_3718` | FAIL | wrong-fix | Call 23 (edited panel border instead of title border) | Prompt (`prompts/system.md`) | Medium |
| `rich_3105` | FAIL | no-patch | Call 1 (zero context, submitted empty patch) | Anti-loop rule verified | Low |

*\*Measurement-corrected: PASS.*

---

## 4. Recommended actions

| # | Action | Targets | Expected +Tasks | Confidence | Cost | Risk |
|---|---|---|---|---|---|---|
| 1 | **Remove `search_similar_code`**: Drop the noisy embedding tool entirely from all agent configs and prompts, relying exclusively on `data/graphs/` (`get_code_neighbors`, `get_code_subgraph`) and source grepping | All tasks | +1 | High | Low | Low |
| 2 | **Partial Structure Rendering Guidance**: Clarify in `system.md` that missing sub-elements must be guarded individually, not early-returned | `rich_3064` | +1 | High | Low | Low |
| 3 | **Execute Full 48-Task Benchmark**: Evaluate all `rich_*` tasks on the warm Colab VM to obtain broad coverage | All 48 `rich_*` | Benchmark | High | Med | Low |
