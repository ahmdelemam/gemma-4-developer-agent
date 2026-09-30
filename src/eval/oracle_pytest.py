#!/usr/bin/env python3
"""Oracle fail2pass: apply gold+test patches and pytest using the competition wheelhouse.

Mac ARM cannot install manylinux wheels. Use --docker (Colima linux/amd64) or Colab.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "data" / "tasks.jsonl"
SNAPS = Path(os.environ.get("SNAPSHOTS_DIR", ROOT / "data" / "snapshots"))
WHEELS = Path(os.environ.get("WHEELS_DIR", ROOT / "data" / "wheels"))


def load_task(instance_id: str) -> dict:
    for raw in TASKS.read_text().splitlines():
        if not raw.strip():
            continue
        row = json.loads(raw)
        if row["instance_id"] == instance_id:
            return row
    raise SystemExit(f"unknown task {instance_id}")


def patch_files(patch: str) -> list[str]:
    return [ln[6:] for ln in (patch or "").splitlines() if ln.startswith("+++ b/")]


def apply_patch(ws: Path, text: str, name: str) -> None:
    p = ws / name
    p.write_text(text if text.endswith("\n") else text + "\n")
    r = subprocess.run(
        ["patch", "-p1", "--forward", "-i", str(p)],
        cwd=ws,
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        raise SystemExit(f"{name} apply failed: {r.stderr or r.stdout}")


def prepare_workspace(instance_id: str, dest: Path) -> tuple[Path, list[str]]:
    tgz = SNAPS / f"{instance_id}.tgz"
    if not tgz.is_file():
        raise SystemExit(f"missing snapshot {tgz}")
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    with tarfile.open(tgz) as tf:
        tf.extractall(dest)
    roots = [p for p in dest.iterdir() if p.is_dir()]
    ws = roots[0] if len(list(dest.iterdir())) == 1 and roots else dest
    task = load_task(instance_id)
    apply_patch(ws, task["patch"], "gold.patch")
    test_patch = task.get("test_patch") or ""
    if test_patch.strip():
        apply_patch(ws, test_patch, "tests.patch")
    targets = [f for f in patch_files(test_patch) if f.endswith(".py")]
    return ws, targets


def docker_pytest(ws: Path, targets: list[str]) -> int:
    inner = (
        "pip install -q --no-index --find-links=/wheels pytest urllib3 charset_normalizer certifi idna "
        "; pip install -q --no-index --find-links=/wheels pygments==2.20.0 pydantic==2.13.4 'starlette==0.45.3' anyio typing_extensions annotated_types sniffio markdown_it_py mdurl || true "
        "&& PYTHONPATH=/workspace:/workspace/src python -m pytest -q --tb=line "
        "-p no:cacheprovider -W ignore::DeprecationWarning "
        f"{' '.join(targets) if targets else 'tests'}"
    )
    # markdown_it_py + mdurl: rich's test_markdown.py needs them for collection (the gold run of
    # rich_3130 errored on ModuleNotFoundError without them); both ship in data/wheels.
    cmd = [
        "docker", "run", "--rm", "--platform", "linux/amd64",
        "-v", f"{ws.resolve()}:/workspace",
        "-v", f"{WHEELS.resolve()}:/wheels:ro",
        "-w", "/workspace",
        os.environ.get("ORACLE_IMAGE", "gemma-oracle:local"),
        "bash", "-lc", inner,
    ]
    print("docker pytest", ws, targets)
    return subprocess.run(cmd).returncode


def main() -> None:
    args = [a for a in sys.argv[1:] if a != "--docker"]
    use_docker = "--docker" in sys.argv[1:]
    instance_id = args[0] if args else ""
    if not instance_id:
        print("usage: oracle_pytest.py [--docker] INSTANCE_ID")
        raise SystemExit(2)
    dest = ROOT / ".tmp" / f"oracle_{instance_id}"
    ws, targets = prepare_workspace(instance_id, dest)
    print("workspace", ws)
    print("pytest targets", targets)
    if use_docker:
        raise SystemExit(docker_pytest(ws, targets))
    if sys.platform != "linux":
        print("skip pytest: pass --docker (Colima linux/amd64) or run on Colab", file=sys.stderr)
        return
    py = sys.executable
    subprocess.run(
        [py, "-m", "pip", "install", "-q", "--no-index", f"--find-links={WHEELS}", "pytest"],
        check=False,
    )
    subprocess.run(
        [
            py, "-m", "pip", "install", "-q", "--no-index", f"--find-links={WHEELS}",
            "--no-build-isolation", "-e", str(ws),
        ],
        check=False,
    )
    r = subprocess.run([py, "-m", "pytest", "-q", "--tb=line"] + (targets or ["tests"]), cwd=ws)
    raise SystemExit(r.returncode)


if __name__ == "__main__":
    main()
