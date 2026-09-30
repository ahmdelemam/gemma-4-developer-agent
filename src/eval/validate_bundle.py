#!/usr/bin/env python3
"""Static checks the harness will apply before any GPU time."""
from __future__ import annotations

import zipfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
ZIP = ROOT / "submissions" / "submission.zip"
ALLOWED = {".yaml", ".yml", ".md", ".txt", ".py", ".json", ".safetensors"}


def load_yaml(raw: bytes):
    class Loader(yaml.SafeLoader):
        pass

    Loader.add_constructor("!include", lambda loader, node: loader.construct_scalar(node))
    return yaml.load(raw, Loader)


def main() -> None:
    errors = []
    with zipfile.ZipFile(ZIP) as z:
        names = z.namelist()
        if "agent.yaml" not in names and "root_agent.yaml" not in names:
            errors.append("missing agent.yaml at zip root")
        for n in names:
            if n.endswith("/"):
                continue
            suf = Path(n).suffix.lower()
            if suf not in ALLOWED:
                errors.append(f"disallowed extension: {n}")
            if ".." in Path(n).parts:
                errors.append(f"path traversal: {n}")
        raw = z.read("agent.yaml")
        cfg = load_yaml(raw)
        if cfg.get("model") != "gemma-4-31b-it-qat-w4a16-ct":
            errors.append(f"bad model {cfg.get('model')}")
        if "adapter" in cfg:
            errors.append("root adapter set; sample adapters currently fail scoring")
        tools = cfg.get("tools") or []
        if "submit_patch" not in tools:
            errors.append("submit_patch not declared")
        ev = load_yaml(z.read("eval_config.yaml"))
        ev = (ev or {}).get("evaluation") or {}
        for k in ("timeout_seconds", "max_tool_calls", "max_time_minutes", "max_turns"):
            if k not in ev:
                errors.append(f"eval_config missing {k}")
        sampling = load_yaml(z.read("configs/sampling.yaml"))
        tc = (sampling or {}).get("thinking_config") or {}
        budget = tc.get("thinking_budget")
        if not isinstance(budget, int) or budget < 1:
            errors.append(
                f"thinking_budget={budget!r} fails host schema (must be int >= 1); "
                "0.00 LB was thinking_budget: 0"
            )
        if tc.get("thinking_level"):
            errors.append("thinking_level set; host starter omits it (LiteLLM maps to reasoning_effort)")
        if tc.get("include_thoughts") is not False:
            errors.append("include_thoughts must be false (Oleksii 0.10; high thinking_level scored 0.00)")
        # F1 (v15 forensics): 4/48 completions ran to the 8,192 cap and the largest USEFUL one was
        # 2,364 tokens, so 2,048 caps runaways without touching the useful band. Raise the floor only
        # with a run that shows repeated truncated-tool-call nudges.
        if int((sampling or {}).get("max_output_tokens") or 0) < 2048:
            errors.append("max_output_tokens too small; truncated tool calls")
        if int(ev.get("timeout_seconds") or 0) < 300:
            errors.append("timeout_seconds < 300; Phase-2 pytest uses this cap")
        if "adapters/" in " ".join(names) or any(n.startswith("adapters/") for n in names):
            errors.append("adapters/ in zip; sample LoRA still FAILS scoring")
        prompt = z.read("prompts/system.md").decode()
        if "rg -n" in prompt and "grep -rn" not in prompt:
            errors.append("prompt uses rg without grep fallback")
    if errors:
        print("FAIL")
        for e in errors:
            print("-", e)
        raise SystemExit(1)
    print("PASS", ZIP, "files", len(names))


if __name__ == "__main__":
    main()
