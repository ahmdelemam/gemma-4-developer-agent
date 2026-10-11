# Fine-tuning plan and roadmap: RFT → SDFT → GRPO

Where we are, what each training stage does, and what comes next. Written 2026-10-11.

**Short version:** prompts and skills got us to **0.12** on the public leaderboard. Several of the model's bad
habits ignore the prompt, so we now change the model itself with a LoRA adapter. We do it in three stages.
Each stage costs more than the one before, and we start the next one only when the current one beats the
previous adapter on our local eval.

| Stage | Status | Modal cost |
|---|---|---|
| 0. Data: run our agent on SWE-Gym | done | 8 accounts (distillation runs) |
| 1. **RFT**: train on our own successful runs | data done, adapter trained | ~$30 (1 account) |
| 2. **SDFT**: learn from expert solutions, in our format | next | ~1 more account |
| 3. **GRPO**: reinforcement learning with test rewards | later | at least 1–2 accounts |

---

## 1. The big picture

```mermaid
flowchart LR
    G[SWE-Gym tasks<br/>real GitHub issues<br/>+ Docker images] --> D[Stage 0<br/>run our agent<br/>3 tries per task]
    D -->|keep solved,<br/>clean runs| R[Stage 1: RFT<br/>LoRA SFT]
    E[Expert trajectories<br/>Nebius / SWE-smith] -->|filter by our<br/>weak skills| S[Stage 2: SDFT]
    R --> S
    S --> P[Stage 3: GRPO<br/>reward = tests pass<br/>within Kaggle limits]
    R & S & P --> V{Local eval<br/>dev30 / fail21}
    V -->|better than before| K[Kaggle submit<br/>adapter in submission.zip]
    V -->|worse| X[fix data, retrain]
```

**Rules that apply to every stage:**
- Kaggle serves only `gemma-4-31b-it-qat-w4a16-ct`. All we can add is a **LoRA adapter** in `adapters/<name>/`,
  and the whole submission must be at most 3 GB.
- We train on `google/gemma-4-31B-it-qat-q4_0-unquantized`. It is the bf16 parent of the Kaggle model, because
  the compressed Kaggle file can't be trained directly. The adapter should behave almost the same on the Kaggle
  model, and we confirm that in our vLLM eval.
- Training data always uses **our agent exactly**: our system prompt, our tools, our chat template, our
  compaction. The model learns the format it will see on Kaggle.
- No Kaggle test repos and no dev-set tasks in training (decontamination).

---

## 2. Stage 1: RFT (rejection-sampling fine-tuning)

**What it is.** We let the model try many tasks, throw away the failures ("rejection sampling"), and fine-tune it
on the runs that solved the task. The model learns from its own best behaviour.

**Why.**
- The data is the model's own output, so the format already matches: no new style to learn, little risk.
- It turns the model's *best* behaviour into its *usual* behaviour. Today it solves a task on one try and fails the
  same task on the next. RFT makes the good path more likely.
- It is the cheapest stage: plain supervised training, no rollouts during training.

**Where the data comes from.**

| Step | Number |
|---|---|
| SWE-Gym tasks run (the 1,500 with the smallest reference fix) | 1,407 tasks, 3 tries each → 3,497 runs |
| Solved: every FAIL_TO_PASS and PASS_TO_PASS test passes | 581 runs (16.6%) on 337 tasks |
| Clean solved runs: no hint leak, no broken tool calls, no test edits | 341 runs on 216 tasks |
| Final dataset (`moazeldegwy/gemma-4-swe-gym-rft-trajectories`, private) | 843 conversations: 765 train, 78 val |

- One run can become several conversations, because compaction summarizes the context mid-run. Summary
  conversations are kept too, so the model also learns to summarize well.
- We train only on the good turns (`weight = 1`). Turns that are bad but needed for context are kept and masked:
  the model sees them but is not trained on them.
- Per task we keep at most 3 runs, shortest first, because Kaggle gives ~6 minutes per task.

**What the model learns.**
- Correct tool calls every time: fewer broken arguments (B1) and fewer tool calls written as text (B3).
- Our workflow: LOCATE → REPRO → FIX → VERIFY → SUBMIT, actually followed (B5).
- Calling `submit_patch` at the end, and not giving up with an empty patch (B7).
- Shorter, more direct runs, so more tasks finish inside 6 minutes.

The B numbers point to the behaviour log in `docs/moaz/model-behavior-issues.md`.

**What it can't do.** RFT can't teach a skill the model never showed. If the base model never localizes well in
big repos, there is nothing to copy. That is SDFT's job.

**Effect on the Kaggle score.** We expect fewer "silly" losses: format errors, timeouts, no submit. That is a
moderate gain. The risk is low because the data is on-policy.

**Design.**

| | |
|---|---|
| Method | QLoRA: NF4 4-bit base, bf16 compute, LoRA r=16, α=16 (Google's defaults), LR 2e-4 cosine |
| Length | Up to 22,528 tokens per conversation (the longest is 21,475) |
| Loss | Only on assistant tokens with weight 1, including the thinking and the tool call |
| Speed | Sliding-window layers compute attention only inside their 1,024-token window (same result, ~2× faster) |
| Where | Modal H100, ~103 s per step; 2 epochs ≈ 6 h ≈ $26 |
| Safety | Checkpoints on a Modal volume (resume after a crash), loss curves, eval each epoch, best checkpoint kept, time guard |
| Output | Best adapter pushed to HF: `moazeldegwy/gemma-4-31B-it-qat-w4a16-ct-rft-adaptor` (private) |

---

## 3. Stage 2: SDFT (self-distillation fine-tuning)

**What it is.** The model plays two roles.
- The **student** solves the task alone, in our harness, like on Kaggle.
- The **teacher** is the same model, but with a short **expert demonstration** in its context: how a stronger
  agent solved this task.

The student is trained to match what the teacher would say at each step. In effect, the model learns "what I
would do if I already knew how this was solved", written in its own words and format. (Paper: Shenfeld et al.,
*Self-Distillation Enables Continual Learning*.)

**Why not plain SFT on the expert data?** Expert trajectories come from other agents: Qwen3-Coder 480B on
OpenHands, and Claude on SWE-agent. They use other tools, other prompts, 30–64 turns, and no time limit. Copying
them directly teaches a foreign format and habits a 31B model can't afford in 6 minutes. SDFT keeps everything
in our format and only transfers the *knowledge*. The paper also shows it forgets less than SFT.

**Where the data comes from.**
1. **Find our weak skills first.** Run the RFT adapter on dev30/fail21 and label every failure: wrong file, right
   file but wrong fix, out of time, never submits, breaks other tests, format errors.
2. **Pick expert runs that show those skills.** The main source is
   [nebius/SWE-rebench-openhands-trajectories](https://huggingface.co/datasets/nebius/SWE-rebench-openhands-trajectories):
   real issues, 1,823 repos, 32k solved runs, runnable Docker images, function-calling format.
   [SWE-smith](https://huggingface.co/datasets/SWE-bench/SWE-smith-trajectories) is the second source.
3. **Filter hard:** solved, ended with submit, tools that map to ours, no test edits, short runs first, and runs
   whose own tests caught the bug. Drop anything that overlaps our dev sets.
4. **Condense each demonstration to 2–4k tokens:** the files the expert read and what it learned, how it
   reproduced the bug, the final patch, and how it verified it. Not just the patch: a teacher that sees only the
   answer would teach the student to guess instead of explore.
5. **Remove leaks:** the student must never say "as the reference shows…". We already saw this with SWE-Gym hints
   (1,096 of 3,497 runs mentioned the hint).

**What the model learns.** The skills it lacks: finding the right file in a large repo, the right fix pattern,
real verification (running the covering tests, not just `py_compile`), and handling every place that needs the
change (B4, B6, B8, B9, B13, B16).

**Effect on the Kaggle score.** Possibly the biggest gain, because it raises the ceiling, while RFT only raises
the floor. Kaggle's tasks are from unseen repos, and Nebius' 1,823 repos help with that much more than
SWE-Gym's 11.

**Design (planned).**
- Start from the RFT adapter.
- **Cheap version first (offline):** the teacher runs the task in our harness with the condensed demo in context.
  We keep the solved runs, remove the demo, and SFT on them. This reuses our Modal distillation code and the
  `src/train/` training code almost unchanged.
- **Full version, only if the cheap one helps:** an on-policy loop where the student generates and the teacher
  scores each token, trained with a KL loss. It costs about 2.5× the compute of SFT, plus sandbox rollouts.
- A small trial first: 50–100 tasks, SDFT vs plain SFT on converted trajectories, compared on the same dev sets.
- **Needs:** a SWE-rebench sandbox image loader in `src/distill/`, a demo condenser, a leak filter, and an SDFT
  mode in `src/train/`.

---

## 4. Stage 3: GRPO (reinforcement learning)

**What it is.** For each task the model makes a group of 4–8 tries. Each try gets a reward from the tests. The
model is pushed toward the tries that scored above the group average and away from the ones below it. No
example answers are needed, only a reward.

**Why last.**
- RL needs a model that already succeeds *sometimes*. If every try fails, there is nothing to learn from. RFT and
  SDFT get us there.
- It is the most expensive stage: many full rollouts per task, then training a 31B model between rounds.

**Where the data comes from.** Tasks in the "learnable zone": solved by some tries but not all. From our SWE-Gym
data, **118 tasks** are solved 1/3 or 2/3 of the time. Re-measure this with the SDFT adapter, plus SWE-rebench
tasks.

**What the model learns.** The real goal, directly: solve the task within Kaggle's limits. RL generalizes better
than SFT because it rewards results, not surface patterns.

**Reward design (draft).**

| Outcome | Reward |
|---|---|
| All FAIL_TO_PASS and PASS_TO_PASS pass, submitted | 1.0 |
| Solved but slow (close to the call or turn limit) | a bit less than 1 |
| Patch applies, tests fail | 0 |
| No submit, empty patch, timeout | small penalty |
| Edited test files | 0 (tests are reset before grading anyway) |

- Use step and token budgets for time, not wall-clock time: GPU sharing makes wall-clock time noisy.
- Rollouts run in the exact Kaggle loop: 35 tool calls, 60 turns, compaction, our prompt.

**Effect on the Kaggle score.** It optimizes the actual metric, so it can add a further gain on top of SDFT. The
risks are cost, unstable training on long episodes, and reward hacking. Start small: a few hundred tasks, a few
rounds.

**A cheap alternative we can do any time: iterative RFT.** Serve the newest adapter, rerun SWE-Gym, keep the new
solved runs, and retrain. It is "RL on a budget" and reuses everything we have.

---

## 5. Roadmap

```mermaid
flowchart TD
    A[✅ RFT data<br/>843 conversations on HF] --> B[✅ RFT adapter<br/>trained on Modal, on HF]
    B --> C[Local eval: adapter vs no adapter<br/>dev30 + fail21 on Colab vLLM<br/>+ determinism check on -ct]
    C -->|better| D[Kaggle submit with the adapter]
    C -->|worse| B2[Fix data / settings, retrain]
    C --> E[Failure analysis on the 30 tasks<br/>analyze-run skill + dashboard<br/>→ list of weak skills]
    E --> F[SDFT data: pick + filter + condense<br/>Nebius / SWE-smith runs for those skills]
    F --> G[SDFT trial 50–100 tasks<br/>SDFT vs plain SFT]
    G --> H[SDFT full training, Modal]
    H --> I[Local eval → Kaggle submit]
    I --> J[GRPO: reward + rollout harness<br/>learnable-zone tasks]
    J --> K[GRPO training, local eval, Kaggle submit]
```

| # | Step | Output | Done when |
|---|---|---|---|
| 1 | ✅ Build RFT data | HF dataset | — |
| 2 | ✅ RFT training on Modal | adapter on HF | — |
| 3 | Load the adapter in our Colab vLLM eval (LoRA on `-ct`), run dev30 + fail21 | scores vs no adapter | adapter ≥ baseline |
| 4 | Determinism / stability check of LoRA on the 4-bit `-ct` model | same output on repeat | no garbage, no drift |
| 5 | Kaggle submission with the adapter (fits in 3 GB) | LB score | above 0.12 |
| 6 | Failure analysis of the 30 tasks with the adapter | ranked list of weak skills | each failure labelled |
| 7 | SDFT data: load SWE-rebench tasks, filter Nebius runs for the weak skills, condense the demos, leak filter | SDFT dataset | ~1–3k runs |
| 8 | SDFT training mode in `src/train/` | script | small trial runs |
| 9 | SDFT trial (50–100 tasks) vs plain SFT | decision | one clearly wins |
| 10 | Full SDFT training, eval, Kaggle submit | adapter v2 | beats RFT locally |
| 11 | GRPO: reward function + group rollouts in the Kaggle loop | RL harness | works on 10 tasks |
| 12 | GRPO training, eval, Kaggle submit | adapter v3 | beats SDFT locally |

Between any two steps, an extra round of **iterative RFT** is an option if credits are left over.

**Budget.**
- Stage 0 data used 8 Modal accounts.
- RFT training used ~$30 of free Modal credit (one account).
- SDFT needs ~1 more account: data generation in sandboxes plus training.
- GRPO needs at least 1–2 accounts, more if the trial looks good.

---

## 6. The agent

```mermaid
flowchart LR
    T[Task: issue text<br/>+ repo in /workspace] --> L
    subgraph Kaggle["Kaggle harness (adk-submission / swegemma)"]
        L[ADK agent loop<br/>1 tool call per turn<br/>thinking on, budget 2048] <--> M[vLLM<br/>Gemma 4 31B w4a16-ct<br/>+ our LoRA adapter]
        L <--> TL[Tools<br/>run_command · read_file · edit_file<br/>get_status · submit_patch]
        L <--> SK[swe-kit skill<br/>find_code.py · verify.py]
        L --> CP[Compaction<br/>summarize when context is long]
    end
    L -->|submit_patch| P[git diff] --> H[Hidden pytest tests → score]
```

**Workflow in the system prompt** (`agent/prompts/system.md`):
1. **LOCATE:** `find_code.py` ranks the files for the issue's terms. Then `grep` with an explicit "NO MATCH".
2. **REPRO:** save the issue's example to `/tmp/repro.py` and run it with a timeout.
3. **FIX:** the smallest change, in the style of the nearby code.
4. **VERIFY:** `verify.py` checks imports, forbidden files, missed sites, the repro and the covering tests.
5. **SUBMIT:** `submit_patch` once verify says OK.

**Why this design.**
- **One simple loop, not several agents:** a 31B model loses track when handing off between agents. One loop is
  easier to debug and to train on.
- **Search first, with our own ranking script:** the built-in code-graph tools were unreliable, while grep plus
  ranking is fast and predictable.
- **Skills do the hard checks for the model:** `verify.py` does in one call what the model kept skipping or doing
  wrong (B6, B9, B13).
- **Budgets: 35 tool calls, 60 turns, 6 minutes per task.** Kaggle runs ~120 tasks one after another within
  12 hours, and going over the limit fails the whole submission. 6 minutes is the safe maximum.
- **Thinking on (budget 2048):** v10b with thinking scored 0.12, against 0.08 without.
- **Fine-tuning is next** because the remaining failures (B1–B21) are model habits that prompt changes did not
  fix.

---

## 7. Our environment

| Part | What it does | Where |
|---|---|---|
| **Eval harness (Colab)** | Runs the real Kaggle agent on our task sets with vLLM on an A100, logs every model call and tool call | `scripts/colab.py`, `scripts/run_eval.py`, `src/eval/` |
| **Task sets** | dev30 (30 public tasks) and fail21 (21 tasks we used to fail) | `experiments/` |
| **Run storage** | Every eval run and score snapshot is committed, so we can compare versions | `experiments/runs/`, `experiments/scores/` |
| **Dashboard** | Live Colab status, scores, per-task debugging, plus distilled-data tabs to filter and audit training data | `scripts/ui/server.py` |
| **Run analysis** | Digest of a run for failure analysis | `.claude/skills/analyze-run/` |
| **SWE-Gym harness (Modal)** | Same agent at scale: vLLM on a B200 plus up to 48 sandboxes in parallel, graded with SWE-bench rules, hang watchdog, resumable | `scripts/modal.py`, `src/distill/` |
| **Dataset builder** | Unify, filter, mask and export the trajectories, then push to HF | `src/distill/dataset.py` |
| **Fine-tuning (Modal)** | QLoRA training job: checkpoints on a volume, curves, eval per epoch, best adapter pushed to HF | `scripts/train.py`, `src/train/` |
| **Fine-tuning (Colab)** | The same training as a notebook | `notebooks/huggingface_text_finetune_qlora.ipynb` |
| **Submission** | Pack `agent/` (+ adapter) and submit to Kaggle | `scripts/submission.py` |

```mermaid
flowchart LR
    A[agent/] --> C[Colab eval<br/>dev30 / fail21] --> UI[Dashboard]
    A --> M[Modal SWE-Gym<br/>distillation] --> DS[dataset.py → HF dataset]
    DS --> TR[train.py on Modal<br/>or Colab notebook] --> AD[LoRA adapter → HF]
    AD --> C
    AD --> SUB[submission.py → Kaggle]
    A --> SUB
```
