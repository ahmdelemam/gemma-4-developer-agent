"""RFT LoRA on gemma-4-swe-gym-rft-trajectories: data, loss and curves (same code as
notebooks/huggingface_text_finetune_qlora.ipynb; the Modal job in modal_app.py runs it).

Loss goes only on assistant turns with weight == 1 (thought + tool call + the <|tool_response> stop
token). A turn's span is the text between rendering the conversation up to the turn before and up
to that turn; the dataset is built so this always holds, and tokenize() stops on a row that breaks it.
"""
from __future__ import annotations

import json
import math
import time

BASE_MODEL = "google/gemma-4-31B-it-qat-q4_0-unquantized"  # bf16 parent of the served -qat-w4a16-ct
DATASET = "moazeldegwy/gemma-4-swe-gym-rft-trajectories"
HUB_ADAPTER = "moazeldegwy/gemma-4-31B-it-qat-w4a16-ct-rft-adaptor"

# The notebook's settings. Google's QLoRA defaults (r16 / a16, LR 2e-4, NF4) + what our data needs.
CONFIG = {
    "max_length": 22528,  # longest conversation is 21,475 tokens
    "lora_r": 16, "lora_alpha": 16, "lora_dropout": 0.05,
    "lr": 2e-4, "epochs": 3, "batch": 1, "grad_accum": 8, "warmup": 0.05,
    "evals_per_epoch": 1, "early_stopping_patience": 2, "save_total_limit": 3,
}
TURN_OPEN = "<|turn>model\n"  # added by the generation prompt, not generated


def clean(messages: list[dict]) -> list[dict]:
    out = []
    for m in messages:
        m = {k: v for k, v in m.items() if v is not None and k not in ("weight", "mask_reason")}
        if m.get("tool_calls"):  # the template needs arguments as a dict
            m["tool_calls"] = [{**tc, "function": {**tc["function"], "arguments": json.loads(tc["function"]["arguments"])}}
                               for tc in m["tool_calls"]]
        out.append(m)
    return out


def tokenize(row: dict, tokenizer, max_length: int) -> dict:
    """input_ids for the whole conversation, labels = -100 outside the weight-1 assistant turns."""
    tools = json.loads(row["tools"]) or None
    render = lambda ms: tokenizer.apply_chat_template(ms, tools=tools, tokenize=False, enable_thinking=True)  # noqa: E731
    msgs = clean(row["messages"])
    full = render(msgs)
    spans = []
    for i, m in enumerate(row["messages"]):
        if m["role"] == "assistant" and m["weight"] == 1:
            before, upto = render(msgs[:i]), render(msgs[:i + 1])
            assert upto.startswith(before) and full.startswith(upto), f"{row['id']}: turn {i} does not render prefix-stably"
            start = len(before) + (len(TURN_OPEN) if upto.startswith(TURN_OPEN, len(before)) else 0)
            spans.append((start, len(upto)))
    enc = tokenizer(full, add_special_tokens=False, return_offsets_mapping=True)  # the template adds <bos>
    ids = enc["input_ids"]
    assert spans and len(ids) <= max_length, f"{row['id']}: {len(spans)} trained turns, {len(ids)} tokens"
    labels, j = [-100] * len(ids), 0
    for t, (a, b) in enumerate(enc["offset_mapping"]):
        while j < len(spans) and spans[j][1] <= a:
            j += 1
        if j < len(spans) and spans[j][0] <= a < b <= spans[j][1]:
            labels[t] = ids[t]
    return {"input_ids": ids, "labels": labels}


def load_tokenized(tokenizer, max_length: int, num_proc: int = 4):
    from datasets import load_dataset

    ds = load_dataset(DATASET)
    ds = ds.map(tokenize, fn_kwargs={"tokenizer": tokenizer, "max_length": max_length},
                remove_columns=ds["train"].column_names, num_proc=num_proc)
    for split, d in ds.items():
        n = sum(map(len, d["input_ids"]))
        k = sum(sum(l != -100 for l in x) for x in d["labels"])
        print(f"{split}: {len(d)} conversations, {n:,} tokens, {k:,} trained ({k / n:.0%})", flush=True)
    return ds


ATTENTION = "sdpa_sliding_chunks"


def sliding_chunked_attention(module, q, k, v, attention_mask, dropout=0.0, scaling=None, sliding_window=None, **kw):
    """SDPA where each 1,024-query chunk of a sliding-window layer attends only to the keys in its window, instead
    of a full-length masked attention (50 of the 60 layers). Same output as sdpa (checked exactly in float64),
    ~18% faster per layer block at 12k tokens on an H100. Global layers: plain causal SDPA. q, k, v: (b, h, L, d);
    batch 1 without padding, so no attention mask is needed."""
    import torch
    import torch.nn.functional as F

    assert q.shape[0] == 1, "sliding_chunked_attention assumes batch size 1 (no padding)"
    rep = q.shape[1] // k.shape[1]
    if rep > 1:
        k, v = k.repeat_interleave(rep, 1), v.repeat_interleave(rep, 1)
    n = q.shape[2]
    if not sliding_window or n <= sliding_window:
        out = F.scaled_dot_product_attention(q, k, v, is_causal=True, scale=scaling)
    else:
        w, outs = sliding_window, []
        for s in range(0, n, w):
            e, ks = min(s + w, n), max(0, s - w + 1)
            qi = torch.arange(s, e, device=q.device)[:, None]
            ki = torch.arange(ks, e, device=q.device)[None, :]
            mask = (ki <= qi) & (ki > qi - w)  # transformers' sliding window: q - w < k <= q
            outs.append(F.scaled_dot_product_attention(q[:, :, s:e], k[:, :, ks:e], v[:, :, ks:e], attn_mask=mask,
                                                       scale=scaling))
        out = torch.cat(outs, 2)
    return out.transpose(1, 2).contiguous(), None


def register_attention() -> str:
    """Register sliding_chunked_attention (and a no-op mask builder) with transformers; returns its name."""
    from transformers import AttentionInterface
    from transformers.masking_utils import AttentionMaskInterface

    AttentionInterface.register(ATTENTION, sliding_chunked_attention)
    AttentionMaskInterface.register(ATTENTION, lambda *a, **k: None)
    return ATTENTION


def collate(rows: list[dict], pad_id: int) -> dict:
    import torch

    n = max(len(r["input_ids"]) for r in rows)
    ids = torch.full((len(rows), n), pad_id)
    labels = torch.full((len(rows), n), -100)
    mask = torch.zeros((len(rows), n), dtype=torch.long)
    for i, r in enumerate(rows):
        k = len(r["input_ids"])
        ids[i, :k], labels[i, :k], mask[i, :k] = torch.tensor(r["input_ids"]), torch.tensor(r["labels"]), 1
    return {"input_ids": ids, "labels": labels, "attention_mask": mask}


def masked_loss_trainer():
    """Trainer whose loss runs lm_head (+ Gemma's final logit soft-capping) only at trained positions,
    2k tokens at a time: full logits for 22k tokens x 262k vocab would need ~23 GB. The loss is the mean
    over all trained tokens of an optimizer step."""
    import torch
    import torch.nn.functional as F
    from torch.utils.checkpoint import checkpoint
    from transformers import Trainer

    class MaskedLossTrainer(Trainer):
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            self.model_accepts_loss_kwargs = True  # the loss below is already divided by num_items_in_batch

        def compute_loss(self, model, inputs, return_outputs=False, num_items_in_batch=None):
            lm = model.get_base_model()  # LoRA layers live inside it
            hidden = lm.model(input_ids=inputs["input_ids"], attention_mask=inputs["attention_mask"],
                              use_cache=False).last_hidden_state
            labels = inputs["labels"][:, 1:]
            keep = labels != -100
            h, y = hidden[:, :-1][keep], labels[keep]
            cap = lm.config.get_text_config().final_logit_softcapping

            def chunk_loss(h_, y_):
                logits = lm.lm_head(h_.to(lm.lm_head.weight.dtype)).float()
                if cap:
                    logits = torch.tanh(logits / cap) * cap
                return F.cross_entropy(logits, y_, reduction="sum")

            loss = sum(checkpoint(chunk_loss, h[i:i + 2048], y[i:i + 2048], use_reentrant=False)
                       for i in range(0, len(y), 2048))
            loss = loss / (num_items_in_batch if num_items_in_batch is not None else len(y))
            return (loss, {}) if return_outputs else loss

    return MaskedLossTrainer


def plot_curves(log_history: list[dict], steps_per_epoch: int, best_checkpoint: str | None, path: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    train = [(h["step"], h["loss"]) for h in log_history if "loss" in h]
    evals = [(h["step"], h["eval_loss"]) for h in log_history if "eval_loss" in h]
    if not train:
        return
    plt.figure(figsize=(10, 4.5))
    s, l = zip(*train)
    k = 10  # moving average: per-step loss is noisy
    plt.plot(s, l, alpha=.25, label="train")
    plt.plot(s, [sum(l[max(0, i - k + 1):i + 1]) / len(l[max(0, i - k + 1):i + 1]) for i in range(len(l))],
             label=f"train ({k}-step avg)")
    if evals:
        plt.plot(*zip(*evals), "o-", label="eval")
    if best_checkpoint:
        plt.axvline(int(best_checkpoint.rsplit("-", 1)[1]), ls="--", c="gray", label="best")
    for e in range(1, max(s) // max(steps_per_epoch, 1) + 1):
        plt.axvline(e * steps_per_epoch, c="k", alpha=.1)
    plt.xlabel("step"); plt.ylabel("loss on trained tokens"); plt.legend(); plt.grid(alpha=.3)
    plt.savefig(path, dpi=120, bbox_inches="tight")
    plt.close()


def steps_per_epoch(n_rows: int, cfg: dict) -> int:
    return math.ceil(n_rows / (cfg["batch"] * cfg["grad_accum"]))


class Pace:
    """Seconds per optimizer step and the projected time / cost of the whole run, for the logs."""

    def __init__(self, total_steps: int, usd_per_hour: float):
        self.total, self.usd, self.t0, self.start = total_steps, usd_per_hour, None, 0

    def line(self, step: int, loss: float) -> str:
        now = time.time()
        if self.t0 is None:
            self.t0, self.start = now, step - 1
        per = (now - self.t0) / max(step - self.start, 1)
        left = (self.total - step) * per / 3600
        return (f"step {step}/{self.total}  loss {loss:.4f}  {per:.0f} s/step  "
                f"~{left:.1f} h left (~${left * self.usd:.0f} GPU, evals not included)")
