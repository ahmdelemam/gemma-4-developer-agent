#!/usr/bin/env python3
"""Kaggle eval CLI: run the full local eval on a Kaggle GPU kernel (a background kernel run).

    python scripts/kaggle.py quota                       # GPU hours left this week + the arithmetic for N tasks
    python scripts/kaggle.py probe                       # cheap CPU kernel (no GPU quota): mounts, disk, wheels
    python scripts/kaggle.py plan --tasks ALL            # shard split + worst-case wall time, launches nothing
    python scripts/kaggle.py run --run-id v5_all129 --tasks ALL --shards 2   # launch, follow, pull, analyze
    python scripts/kaggle.py launch --run-id v5_s1 --tasks experiments/tasks_cover32.txt
    python scripts/kaggle.py status|follow|pull|analyze --run-id v5_s1

Why this exists next to `colab.py`: the eval is identical (`scripts/run_eval.py` is the entrypoint on both), but
Kaggle has no shell and no VM to upload to. So instead of uploading files to a live VM, this CLI builds a kernel
source folder, pushes it with `kaggle kernels push` (which starts it running in the background), then polls
`kaggle kernels status`, streams `kaggle kernels logs -f`, and finally downloads `kaggle kernels output`.

Kaggle constraints this CLI designs around (checked, not guessed):
  * GPU notebooks stop at 12 h and the quota is 30 h/week (`python scripts/kaggle.py quota`), so a 129-task run
    is planned as shards and every shard gets its own kernel run.
  * Docker is not available inside a notebook: `run_eval.py` uses swegemma's `subprocess` sandbox, which is what
    our Colab runs already used.
  * Files placed next to `code_file` do **not** reach the kernel: `kaggle.py probe` showed `/kaggle/working`
    empty with marker.txt/run.env/agent/ all uploaded. So the kernel source is one self-contained file with the
    staging (agent tree, run.env, run_eval.py) embedded as a base64 tar.gz; task data, the wheelhouse and the
    model arrive as kernel sources (mounts) instead.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

LOCAL_DATA = ROOT / "data"
ENV_FILE = ROOT / ".env"
BUILD_ROOT = ROOT / ".tmp" / "kaggle"          # gitignored; one folder per run id
COMPETITION = "gemma-4-developer-agent"
COMPETITION_SOURCE = COMPETITION
WHEELHOUSE_DATASET = "metric/gemma-4-developer-agent-wheelhouse"
# Kaggle accelerator ids are a minefield (Sep 2026): an id the account may not use is either rejected
# (NvidiaL4 -> 400 Bad Request) or accepted and silently ignored (NvidiaL4X4 -> the default 2xT4, which
# cannot hold the 31B model). Verify with `scripts/kaggle.py probe --gpu --accelerator <id>`, which
# prints `nvidia-smi -L`. A100 is the verified-working shape for this model at max_model_len 32768.
ACCELERATOR_HINT = (
    "accelerator: an invalid/unavailable id is rejected (400) or silently downgraded to the default 2xT4,\n"
    "which cannot host the 31B QAT model (vLLM exits with 'Engine core initialization failed').\n"
    "Check the real shape with: python scripts/kaggle.py probe --gpu --accelerator <id>"
)
# model_sources needs {owner}/{model}/{framework}/{instance}/{version}: version 2 is the QAT w4a16 one
# (23.3 GB uncompressed - far too big for /kaggle/working, which is why it is mounted, not downloaded).
MODEL_SOURCE = "google/gemma-4/other/gemma-4-31b-it-qat-w4a16-ct/2"
KERNEL_PREFIX = "gemma-eval"
GPU_HOURS_PER_WEEK = 30.0
KERNEL_MAX_SECONDS = 43200                      # 12 h: Kaggle's notebook ceiling
SETUP_MINUTES = 25                              # pins + weights + vLLM start, measured on Colab
# Same pins as run_eval.py; kept in sync by test_kaggle_pins.
PINNED = ["vllm==0.19.1", "swegemma==0.2.7", "adk-submission==0.2.11", "google-adk==1.36.1",
          "transformers==5.13.1", "tokenizers==0.22.2"]
INSTRUMENTATOR = "prometheus-fastapi-instrumentator==8.1.0"


# --------------------------------------------------------------------------- helpers

def load_env() -> dict[str, str]:
    env = {}
    if ENV_FILE.is_file():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def kaggle_bin() -> str:
    for rel in ("bin/kaggle", "Scripts/kaggle.exe"):
        p = ROOT / ".venv" / rel
        if p.is_file():
            return str(p)
    return shutil.which("kaggle") or "kaggle"


def kaggle(args: list[str], *, check: bool = True, timeout: float = 300, hint: str = "") -> str:
    cmd = [kaggle_bin(), *args]
    print("+ kaggle", " ".join(args[:3]), flush=True)
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=timeout)
    except subprocess.TimeoutExpired:
        if check:
            raise SystemExit(f"kaggle {' '.join(args[:2])} timed out after {timeout:.0f}s")
        return ""
    out = ((proc.stdout or "") + (proc.stderr or "")).strip()
    if check and proc.returncode != 0:
        print(out[-2000:], flush=True)
        if hint:
            print(hint, flush=True)
        raise SystemExit(f"kaggle {' '.join(args[:2])} failed ({proc.returncode})")
    return out


def slug(text: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9-]+", "-", text.lower())).strip("-")


def kaggle_owner() -> str:
    """The account that owns the kernel: KAGGLE_OWNER, else the CLI's logged-in username."""
    owner = load_env().get("KAGGLE_OWNER") or os.environ.get("KAGGLE_OWNER", "")
    if not owner:
        for line in kaggle(["config", "view"], check=False, timeout=60).splitlines():
            if "username:" in line:
                owner = line.split("username:", 1)[1].strip()
                break
    if not owner:
        raise SystemExit("cannot determine the Kaggle username; set KAGGLE_OWNER in .env")
    return owner


def kernel_ref(run_id: str, shard: int | None = None) -> str:
    name = f"{KERNEL_PREFIX}-{slug(run_id)}" + (f"-s{shard}" if shard else "")
    return f"{kaggle_owner()}/{name}"


def run_dir(run_id: str) -> Path:
    return ROOT / "experiments" / "runs" / run_id


def load_ids(tasks: str) -> list[str]:
    """A file with one id per line, a comma list, or ALL (the whole public set from data/tasks.jsonl)."""
    path = ROOT / tasks
    raw = path.read_text(encoding="utf-8") if path.is_file() else tasks
    raw = "\n".join(line.split("#", 1)[0] for line in raw.splitlines())
    ids = [t for t in re.split(r"[\s,]+", raw) if t]
    if [i.upper() for i in ids] == ["ALL"]:
        rows = (LOCAL_DATA / "tasks.jsonl")
        if not rows.is_file():
            raise SystemExit(f"--tasks ALL needs {rows}")
        return [json.loads(l)["instance_id"] for l in rows.read_text(encoding="utf-8").splitlines() if l.strip()]
    known = set()
    if (LOCAL_DATA / "tasks.jsonl").is_file():
        known = {json.loads(l)["instance_id"] for l in (LOCAL_DATA / "tasks.jsonl").read_text().splitlines() if l.strip()}
    unknown = [i for i in ids if known and i not in known]
    if unknown:
        raise SystemExit(f"unknown task ids: {', '.join(unknown[:8])}")
    return ids


def agent_budget(agent_dir: Path) -> dict:
    """The four keys the Kaggle scorer reads from eval_config.yaml (and this eval uses as budgets)."""
    import yaml

    path = agent_dir / "eval_config.yaml"
    ev = ((yaml.safe_load(path.read_text()) or {}) if path.is_file() else {}).get("evaluation") or {}
    return {k: ev.get(k) for k in ("timeout_seconds", "max_tool_calls", "max_time_minutes", "max_turns")}


def wall_estimate(n_tasks: int, budget: dict, *, worst: bool) -> float:
    """Hours. worst = every task burns its cap; likely = 2.2 min/task, the p90 of our Colab runs on slower GPUs."""
    per_task = float(budget.get("max_time_minutes") or 6) if worst else 2.2
    return (SETUP_MINUTES + n_tasks * per_task) / 60.0


def auto_shards(ids: list[str], budget: dict, shard_minutes: int = 600) -> int:
    """How many kernel runs a task list needs: ceil((setup + n * max_time_minutes) / shard_minutes).

    600 min leaves ~2 h of the 12 h kernel ceiling for setup drift, retries and the tail task.
    """
    per_task = float(budget.get("max_time_minutes") or 6)
    total = SETUP_MINUTES + len(ids) * per_task
    return max(1, min(len(ids), int(-(-total // shard_minutes))))


def shards(ids: list[str], count: int) -> list[list[str]]:
    """Round-robin: consecutive ids are often the same repo, so this spreads repos across shards."""
    count = max(1, min(count, len(ids)))
    out: list[list[str]] = [[] for _ in range(count)]
    for i, iid in enumerate(ids):
        out[i % count].append(iid)
    return [s for s in out if s]


# --------------------------------------------------------------------------- kernel source

BOOTSTRAP = '''#!/usr/bin/env python3
"""Kaggle kernel entrypoint. Generated by scripts/kaggle.py - do not edit.

The whole eval staging is embedded below as a base64 tar.gz because files uploaded next to `code_file` do
not reach the kernel (verified with `kaggle.py probe`: /kaggle/working stayed empty although marker.txt,
run.env, agent/ and kgeval/ were in the pushed folder). The archive holds
kgeval/{run.env,run_eval.py,kernel_main.py} and kgeval/agent/**.
"""
import base64
import io
import runpy
import tarfile
from pathlib import Path

PAYLOAD = "{payload}"


def main() -> int:
    work = Path("/kaggle/working")
    work.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(base64.b64decode(PAYLOAD)), mode="r:gz") as tar:
        tar.extractall(work, filter="data")
    runpy.run_path(str(work / "kgeval" / "kernel_main.py"), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def payload_tar(agent_dir: Path, run_env: str) -> bytes:
    """kgeval/{agent/**,run.env,run_eval.py,kernel_main.py} as a tar.gz: everything the kernel needs."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        def add_bytes(name: str, data: bytes) -> None:
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = 0o644
            tar.addfile(info, io.BytesIO(data))

        add_bytes("kgeval/run.env", run_env.encode("utf-8"))
        add_bytes("kgeval/run_eval.py", (ROOT / "scripts" / "run_eval.py").read_bytes())
        add_bytes("kgeval/kernel_main.py", KERNEL_RUN.encode("utf-8"))
        n = 0
        for p in sorted(agent_dir.rglob("*")):
            rel = p.relative_to(agent_dir)
            # Same rule as colab.py pack_agent: the submission tree minus variants/.
            if p.is_file() and "variants" not in rel.parts and p.name != "desktop.ini":
                add_bytes(f"kgeval/agent/{rel.as_posix()}", p.read_bytes())
                n += 1
        print(f"payload: {n} agent files, run.env, run_eval.py, kernel_main.py")
    return buf.getvalue()


KERNEL_RUN = '''#!/usr/bin/env python3
"""Runs inside the Kaggle kernel: locate the mounts, install the pins, then run the eval.

Generated by scripts/kaggle.py; the values in run.env are what the launcher chose. Everything it prints goes
to `kaggle kernels logs`, so keep the diagnostics short and the progress lines frequent.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

WORK = Path("/kaggle/working")
KG = WORK / "kgeval"
INPUT = Path("/kaggle/input")
LOG = WORK / "bootstrap.log"


def log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(line + "\\n")


PIP_STEP_TIMEOUT = 600      # one resolver step
PINS_TOTAL_TIMEOUT = 1500   # after this the kernel aborts rather than holding a GPU idle


def run_cmd(cmd: list, *, timeout: int, label: str) -> int:
    """Run with a hard timeout. A hung dependency resolver must never hold a GPU for hours: one smoke
    kernel sat in `pip install vllm==0.19.1 ...` for 105 minutes on this image and had to be killed."""
    log(f"+ {label}: {' '.join(str(c) for c in cmd[:7])}")
    started = time.time()
    try:
        code = subprocess.run(cmd, timeout=timeout).returncode
    except subprocess.TimeoutExpired:
        log(f"{label}: TIMEOUT after {timeout}s")
        return 124
    log(f"{label}: exit {code} in {time.time() - started:.0f}s")
    return code


def installer(links: list) -> list:
    """uv resolves this dependency set in seconds; pip's backtracker can spend hours on it."""
    uv = shutil.which("uv") or str(Path(sys.executable).with_name("uv"))
    if Path(uv).exists():
        return [uv, "pip", "install", "--system", "--break-system-packages", "-q", *links]
    return [sys.executable, "-m", "pip", "install", "-q", "--no-input", "--disable-pip-version-check", *links]


def env_file(path: Path) -> dict[str, str]:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def mounts(levels: int = 3) -> list[str]:
    rows = []
    if not INPUT.is_dir():
        return rows
    root_len = len(INPUT.parts)
    for p in sorted(INPUT.rglob("*")):
        rel = p.relative_to(INPUT)
        if len(rel.parts) > levels:
            continue
        rows.append(("/" if p.is_dir() else " ") + str(rel))
    return rows[:400]


def find_data() -> Path:
    """The competition source, wherever Kaggle mounted it: the dir that holds tasks.jsonl."""
    for base in (KG / "data", INPUT, WORK / "data"):
        if (base / "tasks.jsonl").is_file():
            return base
        if base.is_dir():
            for p in base.rglob("tasks.jsonl"):
                return p.parent
    raise SystemExit("no tasks.jsonl under /kaggle/input - is competition_sources set?")


def find_weights() -> str:
    """The model source, or download it. Returns the dir passed to vLLM as GEMMA_WEIGHTS."""
    want = "gemma-4-31b-it-qat-w4a16-ct"
    for base in (INPUT, WORK):
        for cfg in base.rglob("config.json"):
            if want in str(cfg) or any(p.suffix == ".safetensors" for p in cfg.parent.iterdir()):
                if (cfg.parent / "config.json").is_file() and any(
                        p.suffix in (".safetensors", ".bin") for p in cfg.parent.iterdir()):
                    return str(cfg.parent)
    log("weights not mounted; downloading with kagglehub")
    import kagglehub

    return kagglehub.model_download(os.environ.get("GEMMA_KAGGLEHUB", "google/gemma-4/other/gemma-4-31b-it-qat-w4a16-ct"))


def pin_wheels(data: Path) -> list[Path]:
    """--find-links dirs: the mounts' loose wheels as they are, plus any wheelhouse zip expanded once.

    The dataset ships the wheelhouse both unpacked and as a zip; copying 165 loose wheels (~1.7 GB) into
    /kaggle/working would eat the 20 GB the results need, so the loose dirs are used in place.
    """
    import zipfile

    dirs = sorted({whl.parent for base in (INPUT, data) for whl in base.rglob("*.whl")})
    xw = WORK / "wheels"
    for base in (INPUT, WORK, data):
        for z in sorted(base.rglob("*.zip")):
            try:
                with zipfile.ZipFile(z) as zf:
                    names = [n for n in zf.namelist() if n.endswith(".whl")]
                    if not names:
                        continue
                    xw.mkdir(exist_ok=True)
                    for n in names:
                        dst = xw / Path(n).name
                        if not dst.exists():
                            dst.write_bytes(zf.read(n))
                    dirs.append(xw)
                    log(f"expanded {len(names)} wheels from {z.name}")
            except Exception as exc:
                log(f"zip {z.name} not expanded: {exc}")
    have = {w.name for d in dirs for w in d.glob("*.whl")}
    vllm = sorted(n for n in have if n.startswith("vllm-0.19.1"))
    log(f"find-links: {len(dirs)} dirs, {len(have)} wheels, vllm-0.19.1={vllm or 'MISSING'}")
    return dirs


def pip(*args: str, check: bool = True) -> int:
    cmd = [sys.executable, "-m", "pip", "install", "-q", *args]
    log("+ pip " + " ".join(args[:6]))
    code = subprocess.run(cmd).returncode
    if check and code != 0:
        log(f"pip failed ({code})")
    return code


def install_pins(wheel_dirs: list) -> None:
    """Install the scorer pins, fastest resolver first, every step timed and logged.

    Order: uv (seconds) -> uv without --find-links -> pip with the wheelhouse -> pip alone. Each step
    has a hard timeout, and the kernel aborts if the import check fails, so a broken environment ends
    the run in minutes instead of idling on a GPU for hours.
    """
    links: list[str] = []
    for d in wheel_dirs:
        links += ["--find-links", str(d)]
    pins = ["vllm==0.19.1", "swegemma==0.2.7", "adk-submission==0.2.11", "google-adk==1.36.1",
            "transformers==5.13.1", "tokenizers==0.22.2"]
    started = time.time()
    if not shutil.which("uv"):
        run_cmd([sys.executable, "-m", "pip", "install", "-q", "uv"], timeout=300, label="install uv")
    pinned = False
    for label, cmd in (("pins (uv, find-links)", installer(links) + pins),
                       ("pins (uv)", installer([]) + pins),
                       ("pins (pip, find-links)", [sys.executable, "-m", "pip", "install", "-q",
                                                   "--no-input", "--disable-pip-version-check",
                                                   *links, *pins])):
        if run_cmd(cmd, timeout=PIP_STEP_TIMEOUT, label=label) == 0:
            pinned = True
            break
        if time.time() - started > PINS_TOTAL_TIMEOUT:
            break
    for label, cmd in (("instrumentator", installer(links) + ["prometheus-fastapi-instrumentator==8.1.0"]),
                       ("protobuf+mcp", installer([]) + ["--reinstall", "protobuf==6.33.6", "mcp>=2,<3"]),
                       ("test extras", installer([]) + ["pytest-httpbin", "httpbin"])):
        run_cmd(cmd, timeout=300, label=label)
    check = ("import swegemma, vllm, adk_submission, transformers as t; "
             "assert vllm.__version__ == '0.19.1' and t.__version__ == '5.13.1'; print('PINS_OK')")
    out = subprocess.run([sys.executable, "-c", check], capture_output=True, text=True)
    if "PINS_OK" not in out.stdout:
        log(f"PINS_FAILED pinned={pinned} after {time.time() - started:.0f}s: "
            f"{(out.stderr or '').strip()[-300:]}")
        raise SystemExit("pins did not import; ending the kernel instead of holding a GPU idle")
    log(f"PINS_OK after {time.time() - started:.0f}s")


def main() -> int:
    cfg = env_file(KG / "run.env")
    log(f"run_id={cfg.get('RUN_ID')} tasks={len(cfg.get('EVAL_TASK_IDS', '').split(','))} label={cfg.get('RUN_LABEL')}")
    log(f"python={sys.version.split()[0]} nvidia-smi={'yes' if shutil.which('nvidia-smi') else 'no'}")
    df = subprocess.run(["df", "-h", "/kaggle/working", "/tmp"], capture_output=True, text=True).stdout
    log("disk:\\n" + df.strip())
    log("mounts:\\n" + "\\n".join(mounts()))

    data = find_data()
    log(f"data dir: {data}")
    wheels = pin_wheels(data)
    install_pins(wheels)

    weights = os.environ.get("GEMMA_WEIGHTS") or cfg.get("GEMMA_WEIGHTS") or ""
    if not weights or not Path(weights).exists():
        weights = find_weights()
    log(f"weights: {weights}")

    if (KG / "agent").is_dir():
        shutil.rmtree(WORK / "agent", ignore_errors=True)
        shutil.copytree(KG / "agent", WORK / "agent")
    results = WORK / "results"
    results.mkdir(exist_ok=True)
    for stale in ("progress.json",):
        (results / stale).unlink(missing_ok=True)

    env = {**os.environ, **cfg,
           "DATA_DIR": str(data), "SUBMISSION_DIR": str(WORK / "agent"),
           "RESULTS_DIR": str(results), "GEMMA_WEIGHTS": str(weights),
           "RUNS_DIR": "", "PYTHONUNBUFFERED": "1",
           # MAX_MODEL_LEN / GPU_MEMORY_UTILIZATION are deliberately NOT defaulted here: see the
           # pass-through below.
           # Caches on the big overlay, not on the 20 GB /kaggle/working that has to hold the results.
           "XDG_CACHE_HOME": "/tmp/gemma-cache", "HF_HOME": "/tmp/gemma-cache/hf",
           "VLLM_CACHE_ROOT": "/tmp/gemma-cache/vllm", "TRITON_CACHE_DIR": "/tmp/gemma-cache/triton",
           "TORCHINDUCTOR_CACHE_DIR": "/tmp/gemma-cache/inductor"}
    # Only pass through knobs the caller actually declared. run_eval.py owns their defaults - it
    # sizes max_model_len from the VRAM ladder of the card it was actually given - so inventing
    # 32768 at this layer overrode that ladder on every Kaggle run: a 2xT4 has ~0.7 GiB of KV
    # cache left after the weights and cannot serve 32k, so vLLM aborted with "estimated maximum
    # model length is 1696" while the caller's --max-model-len never took effect.
    for _key in ("MAX_MODEL_LEN", "GPU_MEMORY_UTILIZATION"):
        _value = cfg.get(_key) or os.environ.get(_key)
        if _value:
            env[_key] = _value
    log("starting run_eval.py")
    code = subprocess.run([sys.executable, str(KG / "run_eval.py"), "--no-setup"], env=env, cwd=str(WORK)).returncode
    log(f"run_eval.py exited {code}")
    manifest = results / "runs" / str(cfg.get("RUN_ID")) / "manifest.json"
    if manifest.is_file():
        m = json.loads(manifest.read_text())
        n = len(m.get("results") or [])
        ok = sum(1 for r in m["results"] if r.get("resolved"))
        log(f"RESULT {ok}/{n} resolved ({ok / n:.1%})" if n else "RESULT no tasks")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
'''

PROBE_KERNEL = '''#!/usr/bin/env python3
"""CPU-only probe: what does a Kaggle kernel actually see? Costs no GPU quota."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

INPUT = Path("/kaggle/input")
print("python", sys.version.split()[0])
print("env:", json.dumps({k: v for k, v in sorted(os.environ.items())
                          if k.startswith(("KAGGLE", "RUN_", "SWE_"))}, indent=0))
print("cwd", os.getcwd())
print("uploaded files next to the script:", sorted(p.name for p in Path(".").iterdir())[:20])
for probe in ("marker.txt", "run.env", "agent/agent.yaml", "kgeval/run_eval.py"):
    hits = [str(p) for p in Path("/kaggle/working").rglob(Path(probe).name)][:4]
    print(f"  {probe}: {hits}")
print("nvidia-smi:", shutil.which("nvidia-smi"))
if shutil.which("nvidia-smi"):
    print(subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout)
print(subprocess.run(["df", "-h", "/kaggle/working", "/tmp", "/kaggle/input"], capture_output=True, text=True).stdout)
print("top-level /kaggle/input:", sorted(p.name for p in INPUT.iterdir()) if INPUT.is_dir() else "MISSING")
for p in sorted(INPUT.iterdir()) if INPUT.is_dir() else []:
    kids = sorted(x.name for x in p.iterdir())[:12] if p.is_dir() else []
    print(f"  {p.name}/ -> {len(list(p.rglob('*')))} entries; sample {kids}")
found = [str(q.relative_to(INPUT)) for q in INPUT.rglob("tasks.jsonl")][:5]
print("tasks.jsonl:", found)
whl = [q.name for q in INPUT.rglob("*.whl")]
print("wheels:", len(whl))
print("  vllm 0.19.1:", [w for w in whl if w.startswith("vllm-0.19.1")][:3])
print("  wheel dirs:", sorted({str(q.parent.relative_to(INPUT)) for q in INPUT.rglob("*.whl")})[:6])
zips = [str(q.relative_to(INPUT)) for q in INPUT.rglob("*.zip")]
print("zips:", zips[:6])
cfgs = [str(q.parent.relative_to(INPUT)) for q in INPUT.rglob("config.json")]
print("config.json dirs:", cfgs[:6])
print("PROBE_DONE")
'''


def agent_digest(agent_dir: Path) -> str:
    """Alias of the shared helper: one definition of "the agent tree" for packers and runs."""
    from eval.agent_tree import tree_digest

    return tree_digest(agent_dir)


def max_model_len_env(value: str | None) -> dict[str, str]:
    """Forward a context length only when the caller actually asked for one.

    Sending a default from here is what defeated run_eval.py's VRAM ladder - the layer that
    knows what the card can serve. An unset flag must mean "you decide", not "32768".
    """
    return {"MAX_MODEL_LEN": str(value)} if value else {}


def write_kernel(run_id: str, ids: list[str], agent_dir: Path, *, label: str, desc: str,
                 shard: int | None = None, accelerator: str = "NvidiaL4X4", internet: bool = True,
                 timeout_s: int = KERNEL_MAX_SECONDS, extra_env: dict[str, str] | None = None) -> tuple[Path, str]:
    ref = kernel_ref(run_id, shard)
    build = BUILD_ROOT / run_id / (f"s{shard}" if shard else "main")
    if build.exists():
        shutil.rmtree(build)
    build.mkdir(parents=True)
    env_lines = {
        "RUN_ID": run_id, "RUN_DESC": desc, "RUN_LABEL": label,
        "EVAL_TASK_IDS": ",".join(ids), **(extra_env or {}),
    }
    # Forward the utilisation only when the caller set it; run_eval.py defaults it otherwise, and
    # a value invented here would be one more knob no caller can turn.
    if os.environ.get("GPU_MEMORY_UTILIZATION"):
        env_lines["GPU_MEMORY_UTILIZATION"] = os.environ["GPU_MEMORY_UTILIZATION"]
    env_text = "".join(f"{k}={v}\n" for k, v in env_lines.items())
    payload = payload_tar(agent_dir, env_text)
    (build / "kaggle_run.py").write_text(
        BOOTSTRAP.replace("{payload}", base64.b64encode(payload).decode("ascii")),
        encoding="utf-8", newline="\n")
    meta = {
        "id": ref, "title": f"Gemma eval {run_id}" + (f" shard {shard}" if shard else ""),
        "code_file": "kaggle_run.py", "language": "python", "kernel_type": "script",
        "is_private": "true", "enable_gpu": "true", "enable_tpu": "false",
        "enable_internet": str(bool(internet)).lower(),
        # machine_shape in the metadata AND --accelerator on push: the CLI docs warn that some IDs
        # (NvidiaL4X4) are competition-only, and a wrong value is silently ignored (we got the default
        # 2xT4 and vLLM could not fit the 31B model, so the whole run was wasted).
        "machine_shape": accelerator,
        "dataset_sources": [WHEELHOUSE_DATASET], "competition_sources": [COMPETITION_SOURCE],
        "kernel_sources": [], "model_sources": [MODEL_SOURCE],
    }
    (build / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8", newline="\n")
    print(f"kernel source {build}: 1 file, self-contained payload {len(payload) / 1024:.0f} KB, {len(ids)} tasks")
    # The payload hash identifies exactly what the kernel ran (agent tree + run_eval.py at launch time);
    # it is copied into the run dir so two runs can be proven identical or not.
    digest = hashlib.sha256(payload).hexdigest()
    (build / "payload.sha256").write_text(digest + "\n", encoding="utf-8", newline="\n")
    dest = run_dir(run_id)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "tree.sha256").write_text(digest + "\n", encoding="utf-8", newline="\n")
    agent_hash = agent_digest(agent_dir)
    (dest / "agent.sha256").write_text(agent_hash + "\n", encoding="utf-8", newline="\n")
    print(f"payload sha256 {digest}")
    print(f"agent tree sha256 {agent_hash}  (must equal `scripts/submission.py pack`'s agent hash)")
    return build, ref


# --------------------------------------------------------------------------- commands

def cmd_quota(args: argparse.Namespace) -> int:
    print(kaggle(["quota"], timeout=60))
    print(f"weekly GPU budget: {GPU_HOURS_PER_WEEK:.0f} h; a 12 h kernel run is "
          f"{12 / GPU_HOURS_PER_WEEK:.0%} of it")
    return 0


def cmd_probe(args: argparse.Namespace) -> int:
    """Push a kernel that prints what the mounts and the GPU shape look like.

    CPU by default (costs no GPU quota); `--gpu` spends ~2 min of GPU quota and prints `nvidia-smi -L`,
    which is how we check whether an accelerator id was accepted (a wrong id is silently ignored).
    """
    build = BUILD_ROOT / "probe"
    if build.exists():
        shutil.rmtree(build)
    build.mkdir(parents=True)
    (build / "probe.py").write_text(PROBE_KERNEL, encoding="utf-8", newline="\n")
    # The probe also answers "do files uploaded next to code_file reach the kernel?" - the real launcher
    # depends on that for agent/, kgeval/run_eval.py and run.env.
    (build / "marker.txt").write_text("marker\n", encoding="utf-8", newline="\n")
    (build / "run.env").write_text("RUN_ID=probe\nEVAL_TASK_IDS=rich_3882\n", encoding="utf-8", newline="\n")
    (build / "agent").mkdir(exist_ok=True)
    (build / "agent" / "agent.yaml").write_text("name: probe\n", encoding="utf-8", newline="\n")
    (build / "kgeval").mkdir(exist_ok=True)
    (build / "kgeval" / "run_eval.py").write_text("# probe\n", encoding="utf-8", newline="\n")
    meta = {
        "id": kernel_ref("probe"), "title": "Gemma eval probe", "code_file": "probe.py",
        "language": "python", "kernel_type": "script", "is_private": "true",
        "enable_gpu": str(bool(args.gpu)).lower(), "enable_tpu": "false",
        "enable_internet": "true", "machine_shape": args.accelerator if args.gpu else "",
        "dataset_sources": [WHEELHOUSE_DATASET], "competition_sources": [COMPETITION_SOURCE],
        "kernel_sources": [], "model_sources": [MODEL_SOURCE],
    }
    (build / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8", newline="\n")
    push = ["kernels", "push", "-p", str(build)]
    if args.gpu:
        push += ["--accelerator", args.accelerator]
    print(kaggle(push, timeout=600, hint=ACCELERATOR_HINT))
    follow_kernel(kernel_ref("probe"), timeout_s=1800, stream=False)
    out = run_dir("kaggle_probe")
    print(kaggle(["kernels", "output", kernel_ref("probe"), "-p", str(out / "vm")], timeout=600))
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    ids = load_ids(args.tasks)
    agent_dir = (ROOT / args.agent).resolve()
    budget = agent_budget(agent_dir)
    n_shards = args.shards or auto_shards(ids, budget)
    print(f"tasks: {len(ids)}  budget: {budget}")
    print(f"worst case (every task burns max_time_minutes): {wall_estimate(len(ids), budget, worst=True):.1f} h"
          f"  (12 h kernel ceiling)")
    print(f"likely (2.2 min/task, p90 of our Colab runs):    {wall_estimate(len(ids), budget, worst=False):.1f} h")
    print(f"shards: {n_shards}")
    for i, shard in enumerate(shards(ids, n_shards), 1):
        print(f"  s{i}: {len(shard)} tasks, worst {wall_estimate(len(shard), budget, worst=True):.1f} h"
              f" -> {kernel_ref(args.run_id or 'plan', i if n_shards > 1 else None)}")
    if wall_estimate(len(ids), budget, worst=True) > 11.0 and n_shards == 1:
        print("WARNING: worst case is over 11 h; raise --shards or lower max_time_minutes in agent/eval_config.yaml")
    return 0


def cmd_launch(args: argparse.Namespace) -> int:
    ids = load_ids(args.tasks)
    agent_dir = (ROOT / args.agent).resolve()
    if not (agent_dir / "agent.yaml").is_file():
        raise SystemExit(f"no agent.yaml in {agent_dir}")
    build, ref = write_kernel(args.run_id, ids, agent_dir, label=args.agent, desc=args.desc,
                              accelerator=args.accelerator, internet=not args.no_internet,
                              timeout_s=args.timeout, extra_env=max_model_len_env(args.max_model_len))
    out = kaggle(["kernels", "push", "-p", str(build), "--accelerator", args.accelerator,
                  "--timeout", str(args.timeout)], timeout=900, hint=ACCELERATOR_HINT)
    print(out)
    print(f"kernel {ref} started in the background ({len(ids)} tasks).")
    print(f"watch:  python scripts/kaggle.py follow --run-id {args.run_id}"
          f"   |   python scripts/kaggle.py logs --run-id {args.run_id}")
    return 0


def _status(ref: str) -> str:
    return kaggle(["kernels", "status", ref], check=False, timeout=120)


def kernel_state(ref: str) -> tuple[str, bool, bool]:
    """(raw status, ended, failed). Kaggle prints KernelWorkerStatus.<STATE>, so match case-insensitively."""
    raw = _status(ref)
    low = raw.lower()
    ended = any(k in low for k in ("complete", "error", "cancel", "fail"))
    failed = any(k in low for k in ("error", "cancel", "fail")) or "complete" not in low
    return raw, ended, failed


def stream_flag(args: argparse.Namespace) -> bool:
    """Whether this subcommand asked for kernel-log streaming.

    Every path that follows a kernel (`launch`, `run`, `follow`) ends in
    `follow_kernel(..., stream=...)`. The flag used to be defined on `follow` only, so `run`
    raised AttributeError *after* the kernel had been pushed successfully — the eval kept
    running on Kaggle with nothing watching it and nothing pulled. Read it through one
    accessor: a subcommand that reaches a kernel without declaring the flag means "no
    streaming", never a traceback.
    """
    return bool(getattr(args, "stream", False))


def follow_kernel(ref: str, *, timeout_s: float, stream: bool) -> str:
    """Poll until the kernel run ends. `kaggle kernels logs -f` streams, so a poll is just a status check."""
    t0 = time.time()
    last = ""
    while time.time() - t0 < timeout_s:
        state, ended, _failed = kernel_state(ref)
        if state != last:
            print(f"{time.strftime('%H:%M:%S')} {state}", flush=True)
            last = state
        if ended:
            return state
        if stream:
            print(kaggle(["kernels", "logs", "-f", ref], check=False, timeout=60)[-4000:], flush=True)
        time.sleep(60)
    return "timeout"


def _kaggle_api():
    """The real `kaggle` package's KaggleApi.

    This file is named kaggle.py, so `import kaggle` would find this script instead of the package
    (scripts/ is sys.path[0]); drop the script's own directory for the import and restore it after.
    """
    from pathlib import Path as _P

    here = _P(__file__).resolve().parent
    saved = list(sys.path)
    try:
        sys.path[:] = [p for p in sys.path if not p or _P(p).resolve() != here]
        from kaggle.api.kaggle_api_extended import KaggleApi

        return KaggleApi
    finally:
        sys.path[:] = saved


def cmd_stop(args: argparse.Namespace) -> int:
    """End a running kernel run and free its GPU.

    Why delete: `kaggle kernels` has no stop/cancel, and the API's `cancel_kernel_session` needs a
    session id that neither the CLI nor the API exposes by slug. Deleting the kernel ends the session;
    already-pulled artifacts in experiments/runs/<run_id>/ are untouched. One stuck smoke kernel held
    4xL4 for ~2 h before this command existed.
    """
    from kagglesdk.kernels.types import kernels_api_service as K

    n = args.shards or 1
    refs = [kernel_ref(args.run_id, i if n > 1 else None) for i in range(1, n + 1)]
    if not args.yes:
        print("would delete (this ends the running session and frees the GPU):")
        for ref in refs:
            print(f"  {ref}  status: {_status(ref).strip()}")
        print("rerun with --yes to actually stop them")
        return 0
    api = _kaggle_api()()
    api.authenticate()
    with api.build_kaggle_client() as client:
        kernels = client.kernels.kernels_api_client
        for ref in refs:
            owner, slug = ref.split("/", 1)
            req = K.ApiDeleteKernelRequest()
            req.user_name = owner
            req.kernel_slug = slug
            try:
                kernels.delete_kernel(req)
                print(f"deleted {ref} (session ended)")
            except Exception as exc:
                print(f"{ref}: {type(exc).__name__}: {exc}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    n = args.shards or 1
    for i in range(1, n + 1):
        ref = kernel_ref(args.run_id, i if n > 1 else None)
        print(f"{ref}: {_status(ref)}")
    return 0


def cmd_logs(args: argparse.Namespace) -> int:
    n = args.shards or 1
    for i in range(1, n + 1):
        ref = kernel_ref(args.run_id, i if n > 1 else None)
        print(f"===== {ref}")
        print(kaggle(["kernels", "logs", ref], check=False, timeout=300)[-args.tail:], flush=True)
    return 0


def cmd_follow(args: argparse.Namespace) -> int:
    n = args.shards or 1
    for i in range(1, n + 1):
        ref = kernel_ref(args.run_id, i if n > 1 else None)
        print(f"--- following {ref}")
        state = follow_kernel(ref, timeout_s=args.timeout, stream=stream_flag(args))
        print(f"{ref}: {state}")
        if args.pull:
            cmd_pull(argparse.Namespace(run_id=args.run_id, shards=None, force=False, probe=False))
    if args.analyze:
        return cmd_analyze(argparse.Namespace(run_id=args.run_id, quiet=False))
    return 0


def copy_into(src: Path, dst: Path) -> None:
    """Copy `src` to `dst`, treating "already the same file" as a no-op.

    `kaggle kernels output` can place an artefact at its final path by itself, and for a
    single-shard pull `sub` IS `dest/vm`, so `bootstrap.log` was being copied onto itself.
    `shutil.copy2` raises SameFileError for that, which turned a *successful* pull into a
    traceback at the end of `run`/`follow`/`pull`.
    """
    if src.resolve() == dst.resolve():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def cmd_pull(args: argparse.Namespace) -> int:
    """kernels output -> experiments/runs/<run_id>/ (manifest.json, tasks/*.json), which is what the digest reads."""
    dest = run_dir(args.run_id)
    vm = dest / "vm"
    vm.mkdir(parents=True, exist_ok=True)
    ref = kernel_ref(args.run_id) if getattr(args, "probe", False) else None
    n_shards = int(args.shards or 1)
    refs = [ref] if ref else [kernel_ref(args.run_id, i if n_shards > 1 else None) for i in range(1, n_shards + 1)]
    merged: dict[str, dict] = {}
    bundle_count = 0
    seen_results = 0
    for i, ref in enumerate(refs, 1):
        # One subdir per shard: two shards write the same results/runs/<RUN_ID>/manifest.json, so pulling
        # them into one folder would let the last shard overwrite the first shard's manifest.
        sub = vm if len(refs) == 1 else vm / f"s{i}"
        sub.mkdir(parents=True, exist_ok=True)
        print(kaggle(["kernels", "output", ref, "-p", str(sub)], check=False, timeout=1800))
        runs = sub / "results" / "runs"
        src = next((p for p in runs.glob("*") if p.is_dir()), None) if runs.is_dir() else None
        if src is None:
            print(f"{ref}: no results in {sub} (kernel still running, or it failed before the eval started)")
            continue
        for p in sorted(src.rglob("*")):
            if p.is_file():
                out = dest / p.relative_to(src)
                out.parent.mkdir(parents=True, exist_ok=True)
                copy_into(p, out)
                bundle_count += 1
        man = src / "manifest.json"
        if man.is_file():
            m = json.loads(man.read_text())
            merged.setdefault("_head", {k: v for k, v in m.items() if k != "results"})
            for r in m.get("results") or []:
                merged[r.get("instance_id") or f"_anon{len(merged)}"] = r
                seen_results += 1
        for extra in ("progress.json", "bootstrap.log"):
            p = sub / "results" / extra if extra.endswith(".json") else sub / extra
            if p.is_file():
                copy_into(p, dest / "vm" / (f"{extra}" if len(refs) == 1 else f"s{i}-{extra}"))
    if not merged.get("_head"):
        print(f"nothing pulled into {dest}; check `python scripts/kaggle.py logs --run-id {args.run_id}`")
        return 1
    head = merged.pop("_head")
    head["results"] = list(merged.values())
    head["shards"] = len(refs)
    (dest / "manifest.json").write_text(json.dumps(head, indent=2), encoding="utf-8", newline="\n")
    print(f"saved to {dest} ({bundle_count} files, {len(merged)} task bundles from {seen_results} results, "
          f"{len(refs)} shard(s))")
    return 0


def cmd_analyze(args: argparse.Namespace) -> int:
    """Digest the pulled run (the analyze-run skill's script) and print the headline."""
    dest = run_dir(args.run_id)
    if not (dest / "manifest.json").is_file():
        raise SystemExit(f"no manifest in {dest}; run `pull` first")
    digest = ROOT / ".agents" / "skills" / "analyze-run" / "scripts" / "digest.py"
    if not digest.is_file():
        digest = ROOT / ".claude" / "skills" / "analyze-run" / "scripts" / "digest.py"
    out = subprocess.run([sys.executable, str(digest), "summary", args.run_id],
                         capture_output=True, text=True, cwd=str(ROOT), encoding="utf-8", errors="replace")
    text = out.stdout or ""
    print(text[:6000] if not args.quiet else "\n".join(
        l for l in text.splitlines() if l.startswith(("**resolved", "| resolved", "- malformed"))))
    if out.returncode != 0:
        print(out.stderr[-1000:])
        return 1
    print(f"\nfull digest: {dest / 'analysis' / 'summary.md'}")
    print("next: ask Hermes for the run report (experiments/analysis/<run_id>.md)")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    """The whole chain in the background: launch each shard, follow it, pull it, then analyze."""
    ids = load_ids(args.tasks)
    n = args.shards or auto_shards(ids, agent_budget((ROOT / args.agent).resolve()))
    parts = shards(ids, n)
    print(f"{len(ids)} tasks in {len(parts)} shard(s)", flush=True)
    for i, part in enumerate(parts, 1):
        shard = i if len(parts) > 1 else None
        build, ref = write_kernel(args.run_id, part, (ROOT / args.agent).resolve(), label=args.agent,
                                  desc=args.desc, shard=shard, accelerator=args.accelerator,
                                  timeout_s=args.timeout, extra_env=max_model_len_env(args.max_model_len))
        print(kaggle(["kernels", "push", "-p", str(build), "--accelerator", args.accelerator,
                      "--timeout", str(args.timeout)], timeout=900, hint=ACCELERATOR_HINT), flush=True)
        print(f"shard {i}/{len(parts)} running as {ref} ({len(part)} tasks)", flush=True)
        state = follow_kernel(ref, timeout_s=args.timeout + 1800, stream=stream_flag(args))
        print(f"{ref}: {state}", flush=True)
        cmd_pull(argparse.Namespace(run_id=args.run_id, shards=len(parts), force=False, probe=False))
        dest = run_dir(args.run_id)
        manifest = dest / "manifest.json"
        if not manifest.is_file():
            # A failed shard almost always fails the same way in the next one: stop before spending more
            # GPU hours, and show the bootstrap log (the kernel's own stdout) so the cause is visible.
            log = dest / "vm" / "bootstrap.log"
            print(f"shard {i} produced no manifest; stopping the chain", flush=True)
            if log.is_file():
                print(log.read_text(errors="replace")[-3000:], flush=True)
            else:
                print(kaggle(["kernels", "logs", ref], check=False, timeout=300)[-4000:], flush=True)
            return 1
        m = json.loads(manifest.read_text())
        res = m.get("results") or []
        done = sum(1 for r in res if r.get("resolved"))
        print(f"shard {i} pulled: {done}/{len(res)} resolved", flush=True)
    return cmd_analyze(argparse.Namespace(run_id=args.run_id, quiet=False))


def main() -> int:
    ap = argparse.ArgumentParser(description="Kaggle eval CLI (launch, follow, pull, analyze)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("quota", help="weekly GPU hours left and what a run costs")
    p.set_defaults(func=cmd_quota)

    p = sub.add_parser("probe", help="kernel that dumps mounts/disk/wheels; --gpu also prints the GPU shape")
    p.add_argument("--gpu", action="store_true", help="run on a GPU (costs ~2 min of quota) to check the id")
    p.add_argument("--accelerator", default=os.environ.get("KAGGLE_ACCELERATOR", "NvidiaL4X4"))
    p.set_defaults(func=cmd_probe)

    p = sub.add_parser("plan", help="shard split and wall-clock estimate; launches nothing")
    p.add_argument("--run-id", default="plan")
    p.add_argument("--agent", default="agent")
    p.add_argument("--tasks", default="ALL")
    p.add_argument("--shards", type=int, default=0)
    p.set_defaults(func=cmd_plan)

    for name, fn in (("launch", cmd_launch), ("run", cmd_run)):
        p = sub.add_parser(name, help="push a kernel for these tasks" + (" and run the whole chain" if name == "run" else ""))
        p.add_argument("--run-id", required=True)
        p.add_argument("--desc", default="")
        p.add_argument("--agent", default="agent", help="submission dir to evaluate")
        p.add_argument("--tasks", default="ALL", help="file with ids, a comma list, or ALL")
        p.add_argument("--shards", type=int, default=0, help="split into N kernel runs (0 = decide from the budget)")
        p.add_argument("--accelerator", default=os.environ.get("KAGGLE_ACCELERATOR", "NvidiaL4X4"))
        p.add_argument("--timeout", type=int, default=KERNEL_MAX_SECONDS, help="kernel run limit (s, max 43200)")
        p.add_argument("--max-model-len", dest="max_model_len", default=None,
                       help="context length for the served model; omit to let run_eval size it "
                            "from the card's VRAM ladder (32768 on 4xL4, much less on one T4)")
        # launch and run both end in follow_kernel(stream=...), so the flag has to exist on both,
        # not only on `follow`.
        p.add_argument("--stream", action="store_true", help="also print the kernel log each poll")
        p.add_argument("--accelerator-internet", dest="no_internet", action="store_true", help=argparse.SUPPRESS)
        p.set_defaults(func=fn)

    p = sub.add_parser("status", help="kernel state per shard")
    p.add_argument("--run-id", required=True)
    p.add_argument("--shards", type=int, default=0)
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("stop", help="end a running kernel run and free its GPU (needs --yes)")
    p.add_argument("--run-id", required=True)
    p.add_argument("--shards", type=int, default=0)
    p.add_argument("--yes", action="store_true", help="actually delete/stop; without it, only list")
    p.set_defaults(func=cmd_stop)

    p = sub.add_parser("logs", help="last lines of the kernel log per shard")
    p.add_argument("--run-id", required=True)
    p.add_argument("--shards", type=int, default=0)
    p.add_argument("--tail", type=int, default=4000)
    p.set_defaults(func=cmd_logs)

    p = sub.add_parser("follow", help="poll until the kernel ends, then optionally pull/analyze")
    p.add_argument("--run-id", required=True)
    p.add_argument("--shards", type=int, default=0)
    p.add_argument("--timeout", type=int, default=KERNEL_MAX_SECONDS + 3600)
    p.add_argument("--stream", action="store_true", help="also print the kernel log each poll")
    p.add_argument("--no-pull", dest="pull", action="store_false", default=True)
    p.add_argument("--no-analyze", dest="analyze", action="store_false", default=True)
    p.set_defaults(func=cmd_follow)

    p = sub.add_parser("pull", help="download kernel output into experiments/runs/<run_id>/")
    p.add_argument("--run-id", required=True)
    p.add_argument("--shards", type=int, default=0)
    p.set_defaults(func=cmd_pull)

    p = sub.add_parser("analyze", help="digest the pulled run like the analyze-run skill")
    p.add_argument("--run-id", required=True)
    p.add_argument("--quiet", action="store_true")
    p.set_defaults(func=cmd_analyze)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
