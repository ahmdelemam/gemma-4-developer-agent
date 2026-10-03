"""swegemma sandbox backend on Modal Sandboxes, one per SWE-Gym task image.

swegemma talks to its sandbox through exec / copy_to / copy_from / start / stop (the same calls the
Docker backend serves), so the competition agent loop, tools, nudges and budgets run unchanged.
What differs from Kaggle: the workspace comes from the task image (/testbed moved to /workspace)
instead of a snapshot tarball, and dependencies come from the image's conda env, not /wheels.
"""
from __future__ import annotations

import shlex
import time
from pathlib import Path

import modal

from distill import swegym

APP_NAME = "gemma-distill"
CONDA = "/opt/miniconda3"
ENV = f"{CONDA}/envs/testbed"
# Every command sees the task env first, like `conda activate testbed` in SWE-bench eval scripts, and
# runs in /workspace: swegemma's run_command tool calls exec() without a cd and relies on the sandbox's
# working directory, which Kaggle's Docker backend sets to /workspace. Runs before 2026-10-04 started in
# / (the sandbox workdir), so relative paths in the agent's scripts failed (masked in the training data).
PRELUDE = (f"export PATH={ENV}/bin:{CONDA}/bin:$PATH CONDA_PREFIX={ENV} CONDA_DEFAULT_ENV=testbed "
           "PIP_NO_INDEX=1 PYTHONDONTWRITEBYTECODE=1; cd /workspace 2>/dev/null || true; ")
# /workspace becomes the repo with one commit and no history (Kaggle snapshots have no future
# commits either). Editable installs point at /testbed: repoint them, and keep /testbed as a link
# for build dirs (meson, setuptools develop) that hard-code it.
PREP = f"""set -e
git config --global user.email distill@local; git config --global user.name distill
git config --global --add safe.directory '*'
if [ ! -d /workspace/.git ]; then
  mv /testbed /workspace && ln -s /workspace /testbed
  SP=$({ENV}/bin/python -c 'import site; print(" ".join(site.getsitepackages()))')
  for d in $SP; do
    grep -rlI --include='*.pth' --include='*.egg-link' --include='__editable__*' --include='direct_url.json' \
      /testbed "$d" 2>/dev/null | xargs -r sed -i 's#/testbed#/workspace#g'
  done
  cd /workspace
  # versioneer / setuptools-scm read the version from the nearest tag: without it pandas reports
  # "0+untagged", pyarrow refuses it and pandas' conftest fails to import. Keep that one past tag.
  TAG=$(git describe --tags --abbrev=0 2>/dev/null || true)
  rm -rf .git && git init -q -b main
  git config core.fileMode false  # filesystem.write_bytes may not keep a file's exec bit
  git add -A && git commit -qm base --no-verify
  if [ -n "$TAG" ]; then git tag "$TAG"; fi
fi
"""
# Bump when PREP changes what the agent sees: attempts made with an older prep are re-run on resume.
# 2: the nearest release tag is kept (pandas/dask/modin/MONAI/bokeh versions were "0+untagged").
PREP_VERSION = 2

_IMAGES: dict[str, modal.Image] = {}


def task_image(instance_id: str, registry_secret: str = "") -> modal.Image:
    tag = swegym.image_tag(instance_id)
    if tag not in _IMAGES:
        kw = {"secret": modal.Secret.from_name(registry_secret)} if registry_secret else {}
        # add_python: Modal's sandbox runtime needs its own Python; commands still use the conda env.
        _IMAGES[tag] = modal.Image.from_registry(tag, add_python="3.11", **kw)
    return _IMAGES[tag]


class ModalSandboxManager:
    """One manager per attempt; start() may be called twice (agent phase, then grading)."""

    # Sandbox CPU/memory cost 3x Function prices and are billed as max(request, usage): request the
    # minimum (an agent sandbox idles while the model thinks) and let pytest burst up to the limit.
    def __init__(self, instance_id: str, *, app: modal.App, cpu: tuple[float, float] = (0.125, 2.0),
                 memory: tuple[int, int] = (512, 6144), lifetime_s: int = 3600, registry_secret: str = "",
                 default_timeout: int = 300) -> None:
        self.instance_id = instance_id
        self.app = app
        self.kw = dict(cpu=cpu, memory=memory, timeout=lifetime_s, block_network=True, workdir="/")
        self.registry_secret = registry_secret
        self.default_timeout = default_timeout
        self.boxes: dict[str, modal.Sandbox] = {}

    # ---- lifecycle
    def start(self, *, network: bool = False) -> str:
        err = None
        for attempt in range(3):  # image pulls and capacity hiccups are transient
            try:
                sb = modal.Sandbox.create("sleep", "infinity", app=self.app,
                                          image=task_image(self.instance_id, self.registry_secret),
                                          **{**self.kw, "block_network": not network})
                break
            except Exception as exc:
                err = exc
                time.sleep(10 * (attempt + 1))
        else:
            raise RuntimeError(f"sandbox for {self.instance_id} failed to start: {err}")
        self.boxes[sb.object_id] = sb
        return sb.object_id

    def stop(self, sandbox_id: str) -> None:
        sb = self.boxes.pop(sandbox_id, None)
        if sb is not None:
            try:
                sb.terminate()
            except Exception:
                pass

    def cleanup_all(self) -> None:
        for sid in list(self.boxes):
            self.stop(sid)

    def prepare_workspace(self, sandbox_id: str) -> None:
        res = self.exec(sandbox_id, PREP, timeout=600)
        if res.exit_code != 0:
            raise RuntimeError(f"workspace prep failed ({res.exit_code}): {(res.stderr or res.stdout)[-800:]}")

    # ---- swegemma sandbox interface
    def exec(self, sandbox_id: str, command: str, *, timeout: int | None = None):
        from adk_eval_core.sandbox import ExecutionResult

        t = int(timeout or self.default_timeout)
        sb = self.boxes[sandbox_id]
        t0 = time.perf_counter()
        wrapped = f"timeout -k 5s {t} /bin/bash -c {shlex.quote(PRELUDE + command)}"
        try:
            proc = sb.exec("/bin/bash", "-c", wrapped, timeout=t + 60)
            stdout = proc.stdout.read()
            stderr = proc.stderr.read()
            code = proc.wait()
        except Exception as exc:
            return ExecutionResult(status="error", stdout="", stderr=f"sandbox exec failed: {exc}", exit_code=-1,
                                   duration_seconds=time.perf_counter() - t0)
        dur = time.perf_counter() - t0
        cap = 10 * 1024 * 1024
        stdout, stderr = stdout[:cap], stderr[:cap]
        timed_out = code == 124 and dur >= t - 1
        return ExecutionResult(status="timeout" if timed_out else ("ok" if code == 0 else "error"),
                               stdout=stdout, stderr=stderr, exit_code=int(code), duration_seconds=dur)

    def copy_to(self, sandbox_id, src, dst=None) -> None:
        src, dst = Path(src), str(dst)
        if dst.endswith("/"):
            dst += src.name
        sb = self.boxes[str(sandbox_id)]
        if src.is_dir():
            raise NotImplementedError("directory copy is not used by the SWE-Gym flow")
        sb.filesystem.write_bytes(src.read_bytes(), dst)

    def copy_from(self, sandbox_id, src, dst=None) -> None:
        """A missing remote file leaves `dst` absent; the tools turn that into FileNotFoundError."""
        sb = self.boxes[str(sandbox_id)]
        try:
            data = sb.filesystem.read_bytes(str(src))
        except Exception:
            return
        Path(dst).parent.mkdir(parents=True, exist_ok=True)
        Path(dst).write_bytes(data)

    def get_sandbox(self, sandbox_id: str, work_dir: str = "/workspace"):
        from swegemma.sandbox.base import ManagedSandbox

        return ManagedSandbox(manager=self, sandbox_id=sandbox_id, _work_dir=work_dir)

    # ---- grading in a fresh sandbox (SWE-bench rule: all FAIL_TO_PASS and PASS_TO_PASS pass)
    def grade_patch(self, row: dict, patch: str, *, test_timeout: int = 900, gold: bool = False) -> dict:
        # The agent's sandbox is offline like Kaggle's; grading may download test data (MONAI's tests fetch
        # their sample files), as SWE-Gym's own evaluation did.
        sid = self.start(network=True)
        try:
            self.prepare_workspace(sid)
            sb = self.boxes[sid]
            out: dict = {"applied": True}
            if patch.strip():
                sb.filesystem.write_bytes(patch.encode(), "/tmp/agent.patch")
                res = self.exec(sid, "cd /workspace && (git apply --whitespace=nowarn /tmp/agent.patch"
                                     " || git apply --whitespace=nowarn --recount --3way /tmp/agent.patch"
                                     " || patch -p1 --batch --forward -i /tmp/agent.patch)", timeout=120)
                if res.exit_code != 0:
                    return {"applied": False, "resolved": False, "error": (res.stderr or res.stdout)[-1500:]}
            test_files = _test_files(row["test_patch"])
            # The agent may have edited the target tests; grade against the task's own versions.
            reset = " ; ".join(f"(git checkout HEAD -- {shlex.quote(f)} 2>/dev/null || rm -f {shlex.quote(f)})"
                               for f in test_files)
            sb.filesystem.write_bytes(row["test_patch"].encode(), "/tmp/test.patch")
            res = self.exec(sid, f"cd /workspace && {reset or 'true'} ; git apply --whitespace=nowarn /tmp/test.patch",
                            timeout=120)
            if res.exit_code != 0:
                return {"applied": True, "resolved": False, "error": "test patch: " + (res.stderr or res.stdout)[-1500:]}
            f2p, p2p = list(row["FAIL_TO_PASS"]), list(row["PASS_TO_PASS"])
            res = self.exec(sid, "cd /workspace && " + swegym.test_command(test_files, f2p + p2p, by_file=False),
                            timeout=test_timeout)
            statuses = swegym.parse_pytest(res.stdout)
            if res.exit_code in (4, 5) and not statuses:  # a node id pytest could not find: run whole files
                res = self.exec(sid, "cd /workspace && " + swegym.test_command(test_files, [], by_file=True),
                                timeout=test_timeout)
                statuses = swegym.parse_pytest(res.stdout)
            out.update(swegym.grade(statuses, f2p, p2p, gold=gold), test_exit_code=res.exit_code,
                       test_output=(res.stdout + "\n" + res.stderr)[-20_000:])
            return out
        finally:
            self.stop(sid)


def _test_files(test_patch: str) -> list[str]:
    from swegemma.models import extract_test_files_from_patch

    return extract_test_files_from_patch(test_patch)
