#!/usr/bin/env python3
"""Compile the recovery zip the same way the harness does (dummy tools, local model registry)."""
from __future__ import annotations

import zipfile
from pathlib import Path

from adk_submission import (
    GenerationConstraints,
    ModelRegistry,
    NumericRange,
    SubmissionLimits,
    compile_submission,
)

ROOT = Path(__file__).resolve().parents[2]
ZIP = ROOT / "submissions" / "submission.zip"
OUT = ROOT / ".tmp" / "bundle_compile"


def dummy(*_a, **_k) -> str:
    return "ok"


def main() -> None:
    if OUT.exists():
        import shutil
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    with zipfile.ZipFile(ZIP) as z:
        z.extractall(OUT)
    names = [
        "run_command", "read_file", "edit_file", "write_file", "get_status",
        "submit_patch", "get_code_neighbors", "search_similar_code", "get_code_subgraph",
    ]
    tools = {n: dummy for n in names}
    models = ModelRegistry()
    models.register("gemma-4-31b-it-qat-w4a16-ct", "gemma-4-31b-it-qat-w4a16-ct")
    limits = SubmissionLimits(
        max_total_size_bytes=3 * 1024 * 1024 * 1024,
        allowed_file_extensions=frozenset(
            {".yaml", ".yml", ".md", ".txt", ".py", ".json", ".safetensors"}
        ),
    )
    gen = GenerationConstraints(
        max_output_tokens=NumericRange(1, 32768),
        thinking_budget=NumericRange(1, 32768),
        defaults={
            "max_output_tokens": 16384,
            "thinking_config": {"thinking_budget": 4096},
        },
    )
    agent = compile_submission(
        OUT, tools, models, limits=limits, generation_constraints=gen
    )
    print("compiled", type(agent).__name__, getattr(agent, "name", None))
    print("tools", [getattr(t, "__name__", type(t).__name__) for t in (getattr(agent, "tools", None) or [])])


if __name__ == "__main__":
    main()
