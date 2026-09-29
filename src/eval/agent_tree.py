#!/usr/bin/env python3
"""One definition of "the agent tree", shared by the packers and the Kaggle runner.

`scripts/submission.py` (what we submit), `scripts/colab.py` (what a local run measures) and
`scripts/kaggle.py` (what a kernel run measures) must agree on two things:

* which files ship, and
* a hash of them, so a run can be proven to have measured the same tree that was submitted.

The rule for the hash is the whole agent directory minus `variants/` (a variant is a different agent).
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

# Extensions the host accepts (HARNESS_README 2.4); anything else is rejected at compile time.
ALLOWED = (".yaml", ".yml", ".md", ".txt", ".py", ".json", ".safetensors")


def is_packed(agent_dir: Path, path: Path) -> bool:
    rel = path.relative_to(agent_dir)
    if "variants" in rel.parts or "__pycache__" in rel.parts:
        return False
    if path.name in ("desktop.ini", ".DS_Store"):
        return False
    # Only suffixes the host accepts can ship (HARNESS_README 2.4). A stray .DS_Store, a .pyc or an
    # editor backup must not change the identity of an otherwise identical tree: two runs of the same
    # bytes have to hash the same, or "did this run measure what we submitted" becomes unanswerable.
    return path.is_file() and path.suffix.lower() in ALLOWED


def tree_digest(agent_dir: Path) -> str:
    """sha256 over (relative path, bytes) for every packed file, sorted: the run/submission identity."""
    h = hashlib.sha256()
    for p in sorted(agent_dir.rglob("*")):
        if is_packed(agent_dir, p):
            h.update(p.relative_to(agent_dir).as_posix().encode("utf-8"))
            h.update(p.read_bytes())
    return h.hexdigest()


def find_submission_files(agent_dir: Path) -> list[str]:
    """Files the root config reaches: `!include`, `config_path`, `skills:` (whole skill directories).

    Only these ship. An unreferenced file is not compiled by the host, so listing everything would be
    a lie about what runs; `skills:` is followed because a skill directory is a directory, not a file.
    """
    resolved = agent_dir.resolve()
    root_cfg = None
    for name in ("agent.yaml", "agent.yml", "root_agent.yaml", "root_agent.yml"):
        cand = resolved / name
        if cand.is_file():
            root_cfg = cand
            break
    if root_cfg is None:
        return [n for n in ("agent.yaml", "eval_config.yaml", "configs/sampling.yaml", "prompts/system.md")
                if (resolved / n).is_file()]

    collected: set[Path] = set()
    eval_cfg = resolved / "eval_config.yaml"
    if eval_cfg.is_file():
        collected.add(eval_cfg)

    def add_skill_dirs(text: str) -> None:
        """`skills:` is a YAML list of directories; every accepted file inside one is part of the submission.

        Parsed as YAML rather than by regex: the inline form `skills: [skills/demo]` and block lists with
        interleaved comments were both silently dropped (a skill directory that never ships while the
        agent still advertises it), and `!include` tags elsewhere in the file must not abort the parse.
        A malformed config falls back to the textual scan instead of shipping nothing.
        """
        names: list[str] = []
        try:
            import yaml

            class _Loader(yaml.SafeLoader):
                pass

            _Loader.add_multi_constructor(
                "", lambda loader, tag, node: loader.construct_scalar(node)
                if isinstance(node, yaml.ScalarNode) else None)
            doc = yaml.load(text, Loader=_Loader)  # noqa: S506 - SafeLoader subclass, !include only
            raw = doc.get("skills") if isinstance(doc, dict) else None
            if isinstance(raw, list):
                names = [str(x) for x in raw if x is not None]
            elif isinstance(raw, str):
                names = [raw]
        except Exception:
            names = []
        if not names:
            for m in re.finditer(r"(?m)^\s*skills:\s*(.*(?:\n[ \t]+-.*)*)", text):
                names += [x.strip("'\"") for x in re.findall(r"-\s*([^\s\n\r#\]]+)", m.group(1))]
        for name in names:
            skill_dir = (resolved / name.strip("'\"")).resolve()
            if skill_dir.is_dir() and skill_dir.is_relative_to(resolved):
                for f in sorted(skill_dir.rglob("*")):
                    if f.is_file() and f.suffix.lower() in ALLOWED:
                        collected.add(f)

    def scan_file(p: Path) -> None:
        if not p.is_file() or p in collected:
            return
        collected.add(p)
        if p.suffix.lower() not in (".yaml", ".yml"):
            return
        try:
            text = p.read_text(encoding="utf-8")
        except Exception:
            return
        for m in re.finditer(r"!include\s+([^\s\n\r#]+)", text):
            inc_path = (p.parent / m.group(1)).resolve()
            if inc_path.is_file() and inc_path.is_relative_to(resolved):
                scan_file(inc_path)
        for m in re.finditer(r"config_path:\s*([^\s\n\r#]+)", text):
            sub_path = (resolved / m.group(1)).resolve()
            if sub_path.is_file() and sub_path.is_relative_to(resolved):
                scan_file(sub_path)
        add_skill_dirs(text)

    scan_file(root_cfg)
    return [p.relative_to(resolved).as_posix() for p in sorted(collected)]
