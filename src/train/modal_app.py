"""Modal app for RFT LoRA training (deployed and driven by `python scripts/train.py`).

One `train` call = one run on one GPU, with the notebook's model, data and settings (rft.py). The base model
(~62 GB) is downloaded into the container at the start of each run; only what the run produces lives on the
`gemma-train` volume, committed as it lands, so a crashed or relaunched run resumes from its last checkpoint:

    /vol/runs/<run>/checkpoint-<step>/  Trainer checkpoints (one per epoch; best + last 3 kept)
    /vol/runs/<run>/log_history.json    every logged step and eval (refreshed every 10 steps)
    /vol/runs/<run>/curves.png          train vs eval loss (refreshed every 10 steps; `train.py pull` mid-run)
    /vol/runs/<run>/final/              best adapter (adapter_config.json + adapter_model.safetensors)
    /vol/runs/<run>/run_info.json       settings, best checkpoint and eval loss
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import modal

APP_NAME = "gemma-train"
VOL_MNT = "/vol"  # POSIX string: decorators run on the (Windows) laptop
# $/h, modal.com/pricing (2026-10). Only for the time / cost estimate in the logs.
GPU_PRICE = {"H100": 3.95, "H200": 4.54, "B200": 6.25, "B300": 7.10, "A100-80GB": 2.50, "RTX-PRO-6000": 3.03}

app = modal.App(APP_NAME)
vol = modal.Volume.from_name("gemma-train", create_if_missing=True)
secrets = [modal.Secret.from_name("hf")]

image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install("torch>=2.8", "transformers>=5.10.1", "peft>=0.19.0", "bitsandbytes", "datasets", "accelerate",
                    "matplotlib", "huggingface_hub[hf_xet]")
    .env({"HF_XET_HIGH_PERFORMANCE": "1", "PYTHONUNBUFFERED": "1", "TOKENIZERS_PARALLELISM": "false",
          "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"})
    .add_local_python_source("train")
)


# CPU / RAM are billed per hour too: 4 cores and 24 GB are enough (loading peaks ~12 GB, tokenizing uses 4 procs).
@app.function(image=image, gpu="H100", volumes={VOL_MNT: vol}, secrets=secrets, cpu=4, memory=24576,
              timeout=24 * 3600)
def train(opts: dict) -> dict:
    import glob
    import math
    import time

    import torch
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from transformers import (AutoModelForMultimodalLM, AutoTokenizer, BitsAndBytesConfig, EarlyStoppingCallback,
                              TrainerCallback, TrainingArguments)

    from train import rft

    t_start = time.time()
    # Stop cleanly (eval + save + push) half an hour before the job's hard time limit kills it.
    stop_at = t_start + max(float(opts.get("hours") or 24) - 0.5, 0.25) * 3600
    cfg = {**rft.CONFIG, **{k: v for k, v in opts.items() if k in rft.CONFIG}}
    run, max_steps, test = opts["run_name"], int(opts.get("max_steps") or -1), int(opts.get("max_steps") or -1) > 0
    out = Path(VOL_MNT) / "runs" / run
    out.mkdir(parents=True, exist_ok=True)

    tokenizer = AutoTokenizer.from_pretrained(rft.BASE_MODEL)
    ds = rft.load_tokenized(tokenizer, cfg["max_length"])
    if test:  # timing test: a few eval rows so the end-of-run eval does not dominate
        ds["validation"] = ds["validation"].select(range(8))

    model = AutoModelForMultimodalLM.from_pretrained(
        rft.BASE_MODEL, dtype=torch.bfloat16, device_map={"": 0},
        attn_implementation=rft.register_attention() if opts.get("attn", "chunks") == "chunks" else "sdpa",
        quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_use_double_quant=True,
                                               bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16,
                                               bnb_4bit_quant_storage=torch.bfloat16))
    model = prepare_model_for_kbit_training(model, gradient_checkpointing_kwargs={"use_reentrant": False})
    model = get_peft_model(model, LoraConfig(lora_alpha=cfg["lora_alpha"], lora_dropout=cfg["lora_dropout"],
                                             r=cfg["lora_r"], bias="none", task_type="CAUSAL_LM"))
    model.print_trainable_parameters()

    spe = rft.steps_per_epoch(len(ds["train"]), cfg)
    eval_steps = max(1, spe // cfg["evals_per_epoch"])
    total = max_steps if test else spe * cfg["epochs"]
    pace = rft.Pace(total, GPU_PRICE.get(opts.get("gpu", ""), 0.0))

    class Volume(TrainerCallback):
        """Logs pace; writes the curves every 10 steps, after each eval and save, and commits the volume."""

        def _curves(self, state):
            (out / "log_history.json").write_text(json.dumps(state.log_history, indent=1))
            rft.plot_curves(state.log_history, spe, state.best_model_checkpoint, str(out / "curves.png"))
            vol.commit()

        def on_log(self, args, state, control, logs=None, **kw):
            if logs and "loss" in logs:
                print(f"[{run}] " + pace.line(state.global_step, logs["loss"]), flush=True)
                if state.global_step % 10 == 0:
                    self._curves(state)
            if logs and "eval_loss" in logs:
                print(f"[{run}] eval at step {state.global_step}: eval_loss {logs['eval_loss']:.4f}", flush=True)
                self._curves(state)

        def on_save(self, args, state, control, **kw):
            self._curves(state)

        def on_step_end(self, args, state, control, **kw):
            if time.time() > stop_at and not control.should_training_stop:
                print(f"[{run}] time limit near: evaluating, saving and stopping at step {state.global_step}", flush=True)
                control.should_training_stop = control.should_evaluate = control.should_save = True

    args = TrainingArguments(
        output_dir=str(out), run_name=run, num_train_epochs=cfg["epochs"], max_steps=max_steps,
        per_device_train_batch_size=cfg["batch"], per_device_eval_batch_size=1,
        gradient_accumulation_steps=cfg["grad_accum"], optim="adamw_torch_fused", learning_rate=cfg["lr"],
        lr_scheduler_type="cosine", warmup_steps=math.ceil(cfg["warmup"] * spe * cfg["epochs"]), bf16=True,
        logging_steps=1, eval_strategy="steps", eval_steps=eval_steps, save_strategy="steps", save_steps=eval_steps,
        save_total_limit=cfg["save_total_limit"], load_best_model_at_end=True, metric_for_best_model="eval_loss",
        greater_is_better=False, prediction_loss_only=True, label_names=["labels"], remove_unused_columns=False,
        report_to="none",
    )
    trainer = rft.masked_loss_trainer()(
        model=model, args=args, train_dataset=ds["train"], eval_dataset=ds["validation"],
        data_collator=lambda rows: rft.collate(rows, tokenizer.pad_token_id),
        callbacks=[EarlyStoppingCallback(early_stopping_patience=cfg["early_stopping_patience"]), Volume()],
    )
    resume = bool(glob.glob(str(out / "checkpoint-*")))
    print(f"{run}: {spe} steps/epoch, eval + checkpoint every {eval_steps} steps, {total} steps, attention "
          f"{model.config._attn_implementation}, ready after {(time.time() - t_start) / 60:.0f} min"
          f"{' (resuming)' if resume else ''}", flush=True)
    trainer.train(resume_from_checkpoint=resume or None)

    best, best_loss = trainer.state.best_model_checkpoint, trainer.state.best_metric
    trainer.model.save_pretrained(str(out / "final"))  # load_best_model_at_end: the lowest eval_loss
    rft.plot_curves(trainer.state.log_history, spe, best, str(out / "curves.png"))
    (out / "log_history.json").write_text(json.dumps(trainer.state.log_history, indent=1))
    info = {"run": run, "gpu": opts.get("gpu"), "attn": opts.get("attn", "chunks"), "base_model": rft.BASE_MODEL, "dataset": rft.DATASET, "config": cfg,
            "max_steps": max_steps, "best_checkpoint": best, "best_eval_loss": best_loss}
    (out / "run_info.json").write_text(json.dumps(info, indent=1))
    vol.commit()
    if not test and best:
        from huggingface_hub import HfApi

        trainer.model.push_to_hub(rft.HUB_ADAPTER, private=True,
                                  commit_message=f"{run}: {Path(best).name}, eval_loss {best_loss:.4f}")
        for f in ("curves.png", "run_info.json"):
            HfApi().upload_file(path_or_fileobj=str(out / f), path_in_repo=f, repo_id=rft.HUB_ADAPTER)
        info["hub"] = rft.HUB_ADAPTER
    print(json.dumps(info, indent=1), flush=True)
    return info
