#!/usr/bin/env python3
"""Colab QLoRA stub. Do not train until a no-LoRA Kaggle score exists and host adapters load.

Expected Colab GPU: L4 (smoke) or A100 40GB (real SFT). Export PEFT into adapters/<name>/.
"""
from __future__ import annotations

import argparse


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="google/gemma-4-31b-it")
    p.add_argument("--data", default="data/trajectories/sft.jsonl")
    p.add_argument("--out", default="adapters/edit_lora")
    p.add_argument("--max-seq", type=int, default=2048)
    args = p.parse_args()
    print(
        "refusing to train locally: run this on Colab after trajectories exist.\n"
        f"planned: QLoRA {args.model} -> {args.out} seq={args.max_seq} data={args.data}"
    )


if __name__ == "__main__":
    main()
