#!/usr/bin/env python3
"""Colab VM eval: set up the VM (data + pinned wheels), then run vLLM + swegemma eval.
Refuses Mac/CPU. Do not Kaggle-submit from here. Started by `python scripts/colab.py launch`.

Mirrors the Kaggle scorer where it matters: budgets come from the submission's
eval_config.yaml, ADK compaction/cache use the scorer's values, and vLLM starts with
enable_thinking=True (the submission's include_thoughts decides per request).

Every finished task is written as one JSON bundle (trace, raw LLM calls, patch, test
output, gold patch) under <run dir>/tasks/ for the local debug page. Run dirs are
/content/results/runs/<RUN_ID> and, when RUNS_DIR is set (Drive), RUNS_DIR/<RUN_ID>.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path("/content") if Path("/content/agent/agent.yaml").is_file() else Path(__file__).resolve().parents[1]
TEXT_LIMIT = 30_000
# GOLD=1 (colab.py launch --gold): grade each task's reference patch with no model, to find
# tasks whose hidden tests cannot pass in this environment.
GOLD = os.environ.get("GOLD") == "1"


def write_progress(results: Path, payload: dict) -> None:
    results.mkdir(parents=True, exist_ok=True)
    path = results / "progress.json"
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())


def write_json(path: Path, payload: object) -> None:
    """Write via a temp file so a Drive sync never picks up a half-written file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_text(json.dumps(payload, indent=1, default=str), encoding="utf-8")
    os.replace(tmp, path)


def tool_count(result: object) -> int:
    raw = getattr(result, "tool_calls", None)
    if isinstance(raw, int) and not isinstance(raw, bool):
        return raw
    if isinstance(raw, (list, tuple)):
        return len(raw)
    return 0


def tail(text: str, limit: int = TEXT_LIMIT) -> str:
    text = text or ""
    return text if len(text) <= limit else f"[... {len(text) - limit} chars cut ...]\n" + text[-limit:]


def fetch_weights(handle: str) -> str:
    import kagglehub

    cache = Path.home() / ".cache" / "kagglehub" / "models" / "google" / "gemma-4"
    last: Exception | None = None
    for attempt in (1, 2):
        try:
            return kagglehub.model_download(handle)
        except Exception as exc:
            last = exc
            text = str(exc).lower()
            if attempt == 2 or ("checksum" not in text and "md5" not in text):
                raise
            if cache.exists():
                shutil.rmtree(cache)
            print("checksum mismatch, retrying weight download", flush=True)
    raise last if last else RuntimeError("weight download failed")


def load_eval_budget(sub: Path) -> dict:
    """Same four keys the Kaggle scorer reads from eval_config.yaml."""
    import yaml

    path = sub / "eval_config.yaml"
    data = yaml.safe_load(path.read_text()) if path.is_file() else {}
    ev = (data or {}).get("evaluation") or {}
    return {k: ev.get(k) for k in ("timeout_seconds", "max_tool_calls", "max_time_minutes", "max_turns")}


def config_snapshot(sub: Path) -> dict[str, str]:
    files = {}
    for p in sorted(sub.rglob("*")):
        if p.is_file() and p.suffix in (".yaml", ".yml", ".md", ".txt", ".py", ".json") and "variants" not in p.parts:
            try:
                files[p.relative_to(sub).as_posix()] = p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                files[p.relative_to(sub).as_posix()] = "<binary>"
    return files


class RawCapture:
    """LiteLLM callback that keeps every request/response the agent sends to vLLM.

    Messages are stored as a delta against the previous call (the unchanged prefix is
    kept by count) because every call repeats the whole history.
    """

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.calls: list[dict] = []
        self._last_messages: list = []
        self._last_tools: object = None

    def take(self) -> list[dict]:
        with self.lock:
            calls, self.calls = self.calls, []
            self._last_messages = []
            self._last_tools = None
            return calls

    @staticmethod
    def _plain(obj: object) -> object:
        try:
            return json.loads(json.dumps(obj, default=lambda o: getattr(o, "model_dump", lambda: str(o))()))
        except Exception:
            return str(obj)

    def record(self, kwargs: dict, response: object, start: object, end: object, error: str = "") -> None:
        messages = self._plain(kwargs.get("messages") or [])
        params = dict(kwargs.get("optional_params") or {})
        tools = self._plain(params.pop("tools", None))
        params = self._plain({k: v for k, v in params.items() if k != "api_key"})
        resp = None
        if response is not None:
            dump = getattr(response, "model_dump", None)
            resp = self._plain(dump() if callable(dump) else response)
        try:
            latency = round((end - start).total_seconds(), 3)
        except Exception:
            latency = None
        with self.lock:
            keep = 0
            for a, b in zip(self._last_messages, messages):
                if a != b:
                    break
                keep += 1
            entry = {
                "i": len(self.calls),
                "t_start": str(start),
                "latency_s": latency,
                "keep": keep,
                "append": messages[keep:],
                "n_messages": len(messages),
                "params": params,
                "response": resp,
                "error": error,
            }
            if tools != self._last_tools:
                entry["tools"] = tools
                self._last_tools = tools
            self._last_messages = messages
            self.calls.append(entry)


def install_raw_capture() -> RawCapture:
    import litellm
    from litellm.integrations.custom_logger import CustomLogger

    cap = RawCapture()

    class _Logger(CustomLogger):
        async def async_log_success_event(self, kwargs, response_obj, start_time, end_time):
            cap.record(kwargs, response_obj, start_time, end_time)

        async def async_log_failure_event(self, kwargs, response_obj, start_time, end_time):
            cap.record(kwargs, response_obj, start_time, end_time, error=str(kwargs.get("exception", ""))[:2000])

    litellm.callbacks = list(getattr(litellm, "callbacks", None) or []) + [_Logger()]
    return cap


def kaggle_context_configs() -> tuple[object | None, object | None]:
    """Compaction and context-cache values from the Kaggle scoring script (HARNESS_README 7.2)."""
    compaction = cache = None
    try:
        from google.adk.apps.app import EventsCompactionConfig

        wanted = {"compaction_interval": 5, "overlap_size": 2, "token_threshold": 14336, "event_retention_size": 5}
        fields = getattr(EventsCompactionConfig, "model_fields", None) or {}
        dropped = [k for k in wanted if fields and k not in fields]
        if dropped:
            print(f"WARNING: EventsCompactionConfig has no {dropped}", flush=True)
        compaction = EventsCompactionConfig(**{k: v for k, v in wanted.items() if k not in dropped})
    except Exception as exc:
        print(f"WARNING: compaction config unavailable: {exc}", flush=True)
    try:
        from google.adk.agents.context_cache_config import ContextCacheConfig

        cache = ContextCacheConfig(min_tokens=2048, ttl_seconds=1800, cache_intervals=10)
    except Exception as exc:
        print(f"WARNING: context cache config unavailable: {exc}", flush=True)
    return compaction, cache


# --------------------------------------------------------------------------- task sandbox deps
# The subprocess sandbox's venv sees the VM's own packages (starlette 1.7 for vLLM, current
# Pygments), which break old snapshots: fastapi pins starlette<0.51, old rich tests expect
# Pygments<=2.15. Each task venv gets the snapshot's declared deps, pinned by its lock file
# when it has one, else as of the task date (uv --exclude-newer), shadowing the VM copies.
# Local sandbox only; Kaggle uses Docker.
# Test-only modules the hidden tests import that neither the VM nor data/wheels provides.
TEST_EXTRAS = {"fastapi/fastapi": ["inline-snapshot", "dirty-equals"]}
# Never shadow the VM's test runner and its plugins (same skip list as the Kaggle sandbox).
SKIP_DEPS = {"python", "pytest", "pluggy", "pip", "setuptools", "wheel"}
# fastapi tests pin request headers; with brotli/zstd importable httpx sends "accept-encoding:
# gzip, deflate, br, zstd". Kaggle has neither. They come with httpbin (installed for requests'
# tests), whose pytest plugin loads in every run and imports brotlicffi, so fastapi venvs also
# get a no-op pytest_httpbin (fastapi tests never use it).
HIDDEN_MODULES = {"fastapi/fastapi": ("brotli", "brotlicffi", "zstandard")}
NOOP_PACKAGES = {"fastapi/fastapi": ("pytest_httpbin",)}


def _req_name(req: str) -> str:
    return re.sub(r"[-_.]+", "-", re.split(r"[\s<>=!~;\[]", req.strip(), 1)[0]).lower()


def _poetry_spec(spec: str) -> str:
    spec = spec.replace(" ", "")
    if spec in ("", "*"):
        return ""
    if spec.startswith("^"):
        nums = [int(n) for n in re.findall(r"\d+", spec)]
        i = next((k for k, n in enumerate(nums) if n), len(nums) - 1)
        return f">={spec[1:]},<{'.'.join(map(str, nums[:i] + [nums[i] + 1]))}"
    return spec if spec[0] in "<>=!~" else "==" + spec


def task_requirements(ws: Path) -> list[str]:
    """Runtime deps the snapshot declares: PEP 621, Poetry, or a setup.py requirement list."""
    import tomllib

    reqs: list[str] = []
    try:
        meta = tomllib.loads((ws / "pyproject.toml").read_text(encoding="utf-8"))
    except Exception:
        meta = {}
    reqs += meta.get("project", {}).get("dependencies", [])
    for name, spec in meta.get("tool", {}).get("poetry", {}).get("dependencies", {}).items():
        if isinstance(spec, dict):
            if spec.get("optional") or "python" in spec:  # extras and old-Python backports
                continue
            spec = spec.get("version", "")
        reqs.append(name + _poetry_spec(str(spec)))
    setup_py = ws / "setup.py"
    if not reqs and setup_py.is_file():
        text = setup_py.read_text(encoding="utf-8", errors="replace")
        ref = re.search(r"install_requires\s*=\s*(\w+|\[)", text)
        if ref:
            head = r"install_requires\s*=\s*" if ref.group(1) == "[" else rf"^{ref.group(1)}\s*=\s*"
            body = re.search(head + r"\[(.*?)\]", text, re.S | re.M)
            reqs += re.findall(r"""["']([A-Za-z0-9_.\-]+\s*[<>=!~][^"']*)["']""", body.group(1)) if body else []
    locked: dict[str, str] = {}  # exact versions the repo's CI used (rich: poetry.lock pins Pygments)
    for lock in ("poetry.lock", "uv.lock"):
        try:
            text = (ws / lock).read_text(encoding="utf-8")
        except OSError:
            continue
        locked.update((_req_name(n), v) for n, v in re.findall(r'^name = "([^"]+)"\nversion = "([^"]+)"', text, re.M))
    reqs = [f"{_req_name(r)}=={locked[_req_name(r)]}" if _req_name(r) in locked else r for r in reqs]
    return [r for r in reqs if _req_name(r) not in SKIP_DEPS]


def install_task_deps(sandbox: object, sandbox_id: str, repo: str, created_at: str) -> None:
    """Install the task's deps into its sandbox venv, resolved as of created_at. Once per venv."""
    paths = sandbox.sandboxes.get(sandbox_id) or {}
    venv = paths.get("venv")
    if not venv or (venv / ".task_deps").exists():
        return
    reqs = task_requirements(paths["workspace"]) + TEST_EXTRAS.get(repo, [])
    (venv / ".task_deps").touch()
    for site in venv.glob("lib/python*/site-packages"):  # found before the VM's copies
        for mod in HIDDEN_MODULES.get(repo, ()):
            (site / f"{mod}.py").write_text('raise ImportError("not in the Kaggle sandbox")\n')
        for pkg in NOOP_PACKAGES.get(repo, ()):
            (site / pkg).mkdir(exist_ok=True)
            for name in ("__init__.py", "plugin.py"):
                (site / pkg / name).write_text("")
    if not reqs:
        return
    base = [sys.executable, "-m", "uv", "pip", "install", "-q", "--python", str(venv / "bin" / "python"), "--reinstall"]
    t0 = time.time()
    # Without the date as a fallback: the declared ranges (starlette<0.51) still apply.
    for date in dict.fromkeys([created_at, ""]):
        res = subprocess.run(base + (["--exclude-newer", date] if date else []) + reqs,
                             capture_output=True, text=True, timeout=300)
        if res.returncode == 0:
            print(f"  task deps ({len(reqs)}, as of {date[:10] or 'latest'}) in {time.time() - t0:.1f}s", flush=True)
            return
        print(f"  WARNING task deps as of {date[:10] or 'latest'} failed: {res.stderr.strip()[-300:]}", flush=True)
    print("  WARNING task deps not installed; the sandbox uses the VM's packages", flush=True)


# --------------------------------------------------------------------------- VM setup
# `colab.py launch` uploads this file with /content/run.env and starts `python3 run_eval.py`.
# setup() stages the selected tasks' data (Kaggle or Drive) and installs the scorer's pinned
# wheels, then the eval itself runs in a fresh interpreter so it imports the new versions.

VM = Path("/content")
RUN_ENV = VM / "run.env"
COMPETITION = "gemma-4-developer-agent"
WHEELHOUSE = "metric/gemma-4-developer-agent-wheelhouse"
# transformers/tokenizers: newer transformers (Colab ships 5.16) breaks vLLM 0.19.1 on Gemma 4
# (AmbiguousGlobalPerLayerAttributeError on head_dim).
PINNED = ["vllm==0.19.1", "swegemma==0.2.7", "adk-submission==0.2.12", "google-adk==1.36.1",
          "transformers==5.13.1", "tokenizers==0.22.2"]
# Installed in a second pip call: Colab's 7.1.0 with starlette 1.x makes every vLLM request fail
# ('_IncludedRouter' ... 'path'). 8.1.0 needs starlette>=1 while google-adk 1.36.1 declares
# starlette<1, so pip refuses them in one call; alone it only warns (the wheelhouse ships both).
INSTRUMENTATOR = "prometheus-fastapi-instrumentator==8.1.0"
PINS_OK = ("import swegemma, vllm, adk_submission, transformers as t, prometheus_fastapi_instrumentator as p; "
           "assert vllm.__version__ == '0.19.1' and t.__version__ == '5.13.1' and p.__version__ == '8.1.0' "
           "and adk_submission.__version__ == '0.2.12'")


def _run(cmd: list[str], check: bool = True, **kw) -> subprocess.CompletedProcess:
    print("+", " ".join(cmd), flush=True)
    return subprocess.run(cmd, check=check, **kw)


def _pip(*args: str, check: bool = True, **kw) -> subprocess.CompletedProcess:
    return _run([sys.executable, "-m", "pip", *args], check=check, **kw)


def _setup_progress(phase: str, message: str) -> None:
    write_progress(Path(os.environ["RESULTS_DIR"]), {
        "phase": phase, "index": 0, "total": 0, "instance_id": "", "resolved_so_far": 0,
        "tasks": [], "resolution": "", "message": message, "run_id": os.environ.get("RUN_ID", ""),
    })


def _load_run_env() -> None:
    """run.env holds KEY=<shell-quoted value> lines written by colab.py launch."""
    for line in RUN_ENV.read_text(encoding="utf-8").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            parts = shlex.split(value)
            os.environ[key.strip()] = parts[0] if parts else ""
    os.environ["LD_LIBRARY_PATH"] = "/usr/lib64-nvidia:" + os.environ.get("LD_LIBRARY_PATH", "")
    os.environ.setdefault("DRIVE_DATA", "/content/drive/MyDrive/gemma/gemma-swe-competition/data")
    os.environ.setdefault("DATA_SOURCE", "drive")
    os.environ.setdefault("RUNS_DIR", "/content/drive/MyDrive/gemma/runs")  # "" (kaggle mode): VM only
    os.environ.update(DATA_DIR=str(VM / "data"), SUBMISSION_DIR=str(VM / "agent"),
                      RESULTS_DIR=str(VM / "results"), PYTHONUNBUFFERED="1", MAX_MODEL_LEN="32768")
    os.environ["KAGGLE_API_TOKEN"] = Path("/root/.kaggle/token").read_text().strip()
    weights = VM / "gemma_weights.txt"
    if not os.environ.get("GEMMA_WEIGHTS") and weights.is_file():
        os.environ["GEMMA_WEIGHTS"] = weights.read_text().strip()


def _stage_kaggle(dst: Path) -> None:
    """Download only the files listed in kaggle_files.txt ("path<TAB>bytes"), skipping ones already
    on the VM at the right size. Kaggle rate-limits bursts (429): few workers, long backoff."""
    import tarfile
    from concurrent.futures import ThreadPoolExecutor

    _pip("install", "-q", "-U", "kaggle")
    from kaggle.api.kaggle_api_extended import KaggleApi

    if (VM / "wheels.tgz").is_file():  # uploaded by the launcher; saves ~124 Kaggle calls
        with tarfile.open(VM / "wheels.tgz") as tar:
            tar.extractall(dst, filter="data")
    wanted = dict(l.split("\t") for l in (VM / "kaggle_files.txt").read_text().splitlines() if l.strip())

    def have(rel: str) -> bool:
        return (dst / rel).is_file() and (dst / rel).stat().st_size == int(wanted[rel])

    todo = [rel for rel in wanted if not have(rel)]
    print(f"kaggle: {len(wanted) - len(todo)} of {len(wanted)} files already on the VM, fetching {len(todo)}", flush=True)

    # No stdout/stderr redirection: it is process-global and not thread-safe (it swallowed errors).
    def fetch(rel: str) -> str:
        out = dst / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        api = KaggleApi()
        err = "size mismatch"
        for attempt in range(6):
            try:
                api.authenticate()  # inside the retry: a network blip on the token check must not kill setup
                api.competition_download_file(COMPETITION, rel, path=str(out.parent), force=True, quiet=True)
                if have(rel):
                    return rel
            except Exception as e:
                err = f"{type(e).__name__}: {e}"
            wait = 60 * 2 ** attempt if "429" in err else 5 * 2 ** attempt
            print(f"retry {rel} in {wait}s ({err[:120]})", flush=True)
            time.sleep(wait)
        raise RuntimeError(f"kaggle download failed: {rel} ({err})")

    with ThreadPoolExecutor(4) as pool:
        for i, rel in enumerate(pool.map(fetch, todo), 1):
            print(f"[{i}/{len(todo)}] {rel}", flush=True)
    print("DATA_OK", len(wanted), "files", flush=True)


def _stage_drive(dst: Path) -> None:
    src = Path(os.environ["DRIVE_DATA"])
    if not (src / "tasks.jsonl").is_file():
        raise RuntimeError(f"Drive data not found at {src} (is Drive mounted?)")
    # Only after the Drive check: creating RUNS_DIR on an unmounted /content/drive blocks drive.mount().
    if os.environ.get("RUNS_DIR"):
        Path(os.environ["RUNS_DIR"]).mkdir(parents=True, exist_ok=True)
    _setup_progress("starting_vllm", "copying task data from Drive")
    ids = [x.strip() for x in os.environ["EVAL_TASK_IDS"].split(",") if x.strip()]
    rows = [json.loads(l) for l in (src / "tasks.jsonl").read_text().splitlines() if l.strip()]
    if ids == ["ALL"]:
        ids = [r["instance_id"] for r in rows]
    (dst / "tasks.jsonl").write_text((src / "tasks.jsonl").read_text())
    for sub in ("snapshots", "graphs", "embeddings"):
        (dst / sub).mkdir(parents=True, exist_ok=True)

    def copy(a: Path, b: Path) -> None:
        if b.is_file() and b.stat().st_size == a.stat().st_size:
            return
        shutil.copyfile(a, b.with_suffix(b.suffix + ".part"))
        os.replace(b.with_suffix(b.suffix + ".part"), b)

    for row in rows:
        if row["instance_id"] not in ids:
            continue
        iid, commit = row["instance_id"], row["base_commit"]
        copy(src / "snapshots" / f"{iid}.tgz", dst / "snapshots" / f"{iid}.tgz")
        for sub, ext in (("graphs", "json"), ("embeddings", "npz")):
            for p in (src / sub).glob(f"*_{commit}.{ext}"):
                copy(p, dst / sub / p.name)
        print("staged", iid, flush=True)
    if not (dst / "wheels").is_dir():
        shutil.copytree(src / "wheels", dst / "wheels", ignore=shutil.ignore_patterns("desktop.ini"))
    print("DATA_OK", flush=True)


def _install_packages() -> None:
    if subprocess.run([sys.executable, "-c", PINS_OK], capture_output=True).returncode == 0:
        return
    _setup_progress("starting_vllm", "installing scorer wheels (vllm 0.19.1, swegemma 0.2.7)")
    _pip("install", "-q", "-U", "kagglehub")
    # Last line only: on Colab kagglehub prints "Using Colab cache ..." to stdout before the path.
    out = _run([sys.executable, "-c", f"import kagglehub; print(kagglehub.dataset_download({WHEELHOUSE!r}))"],
               capture_output=True, text=True).stdout.strip().splitlines()
    wh = out[-1] if out else ""
    if not Path(wh).is_dir():
        raise RuntimeError(f"bad wheelhouse path: {wh!r}")
    print("WHEELHOUSE", wh, flush=True)
    if _pip("install", "--find-links", wh, *PINNED, check=False).returncode != 0:
        print("WARNING: pinned vllm 0.19.1 failed to install; falling back to latest vllm (differs from Kaggle)", flush=True)
        _pip("install", "-U", "vllm")
        _pip("install", "--find-links", wh, "swegemma==0.2.7", "adk-submission==0.2.12", "google-adk==1.36.1")
    _pip("install", "--find-links", wh, INSTRUMENTATOR)
    _pip("install", "-q", "--force-reinstall", "protobuf==6.33.6", "mcp>=2,<3")
    _pip("install", "-q", "pytest-httpbin", "httpbin")
    _run(["bash", "-c", "apt-get update -qq && apt-get install -y -qq python3.13-venv"], check=False)
    _pip("uninstall", "-y", "torchaudio", check=False, capture_output=True)


def _install_sandbox_tools() -> None:
    """uv resolves each task's period-correct deps (install_task_deps). Separate from the pins
    check so VMs that already have the pins still get it."""
    if subprocess.run([sys.executable, "-m", "uv", "--version"], capture_output=True).returncode != 0:
        _pip("install", "-q", "uv")


def setup() -> int:
    """VM entry point: stage data, install pins, then run main() in a fresh interpreter."""
    _load_run_env()
    dst = Path(os.environ["DATA_DIR"])
    Path(os.environ["RESULTS_DIR"]).mkdir(parents=True, exist_ok=True)
    dst.mkdir(parents=True, exist_ok=True)
    try:
        if os.environ["DATA_SOURCE"] == "kaggle":
            _setup_progress("starting_vllm", "downloading task data from Kaggle")
            _stage_kaggle(dst)
        else:
            _stage_drive(dst)
        _install_packages()
        _install_sandbox_tools()
    except Exception as exc:
        import traceback

        traceback.print_exc()
        _setup_progress("error", f"setup failed: {str(exc)[:300]} (see bootstrap.log)")
        return 1
    _setup_progress("starting_vllm", "downloading weights / starting vLLM")
    code = subprocess.run([sys.executable, __file__, "--no-setup"]).returncode
    print(f"EVAL_EXIT {code}" if code else "EVAL_DONE", flush=True)
    return code


# --------------------------------------------------------------------------- eval
def main() -> int:
    os.environ["LD_LIBRARY_PATH"] = "/usr/lib64-nvidia:" + os.environ.get("LD_LIBRARY_PATH", "")
    try:
        from dotenv import load_dotenv

        load_dotenv(ROOT / ".env", override=False)
    except ImportError:
        pass
    os.environ.setdefault("DATA_DIR", str(ROOT / "data"))
    os.environ.setdefault("SUBMISSION_DIR", str(ROOT / "agent"))
    os.environ.setdefault(
        "EVAL_TASK_IDS",
        "fastapi_15589,fastapi_15280,requests_7505,requests_7309,rich_4070,httpx_3672,rich_3675",
    )
    if shutil.which("nvidia-smi") is None:
        print("NO_CUDA: Colab L4/A100 only. ADC login first, then colab --auth=adc new -s gemma-eval --gpu L4")
        return 2

    sys.path.insert(0, str(ROOT / "src"))
    os.chdir(ROOT)

    data = Path(os.environ.get("DATA_DIR", str(ROOT / "data")))
    sub = Path(os.environ.get("SUBMISSION_DIR", str(ROOT / "agent")))
    results = Path(os.environ.get("RESULTS_DIR", "/content/results"))
    if sub.is_dir():
        for p in sub.rglob("._*"):
            try:
                p.unlink(missing_ok=True)
            except Exception:
                pass
    raw_ids = [x.strip() for x in os.environ.get("EVAL_TASK_IDS", "").split(",") if x.strip()]
    if not raw_ids or raw_ids == ["ALL"]:
        tasks_file = data / "tasks.jsonl"
        if tasks_file.is_file():
            ids = [json.loads(line)["instance_id"] for line in tasks_file.read_text().splitlines() if line.strip()]
        else:
            ids = ["fastapi_15589", "fastapi_15280", "requests_7505", "requests_7309", "rich_4070", "httpx_3672", "rich_3675"]
    else:
        ids = raw_ids
    progress = {
        "phase": "starting_vllm",
        "index": 0,
        "total": len(ids),
        "instance_id": "",
        "resolved_so_far": 0,
        "tasks": [],
        "resolution": "",
        "message": "loading",
        "run_id": os.environ.get("RUN_ID", ""),
    }
    write_progress(results, progress)
    probe = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True)
    if probe.returncode != 0:
        message = (probe.stderr or probe.stdout or "nvidia-smi failed").strip()[:500]
        progress.update(phase="error", message=message)
        write_progress(results, progress)
        print("NO_CUDA:", message)
        return 2

    try:
        handle = os.environ.get("GEMMA_KAGGLEHUB", "google/gemma-4/other/gemma-4-31b-it-qat-w4a16-ct")
        weights = os.environ.get("GEMMA_WEIGHTS", "")
        if GOLD:
            print("GOLD mode: grading the reference patches, no model", flush=True)
        elif not weights or not Path(weights).exists():
            progress["message"] = "downloading weights"
            write_progress(results, progress)
            weights = fetch_weights(handle)
            print("downloaded", weights)
        return _eval(data, sub, results, ids, progress, str(weights), probe.stdout.strip())
    except Exception as exc:
        import traceback

        traceback.print_exc()
        progress["phase"] = "error"
        progress["message"] = str(exc)[:500]
        write_progress(results, progress)
        print("EVAL_ERROR", progress["message"])
        return 1


def _eval(data: Path, sub: Path, results: Path, ids: list[str], progress: dict, weights: str, gpu_line: str) -> int:
    import asyncio

    import torch
    from adk_submission import VllmConfig, VllmServer
    from swegemma.config import EvalConfig, build_submission_limits
    from swegemma.evaluate import Evaluator
    from swegemma.models import load_tasks

    run_id = os.environ.get("RUN_ID") or dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    progress["run_id"] = run_id
    run_dirs = [results / "runs" / run_id]
    if os.environ.get("RUNS_DIR"):
        run_dirs.append(Path(os.environ["RUNS_DIR"]) / run_id)
    work = results / "work" / run_id  # swegemma's own artifacts (traces/, logs/, patches/)

    gpus = torch.cuda.device_count() if torch.cuda.is_available() else 1
    tp = 4 if gpus >= 4 else (2 if gpus >= 2 else 1)
    mem_gb = 0.0
    if torch.cuda.is_available():
        mem_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)
    # Host scoring is 4x L4 / 32k. One 22GB L4 OOMs 31B QAT. A100 40GB fits 32k with one sequence.
    if gpus >= 4:
        default_len, extra = "32768", []
    elif mem_gb >= 35:
        default_len, extra = "32768", ["--max-num-seqs", "1", "--limit-mm-per-prompt", '{"image":0}']
    else:
        default_len, extra = "4096", [
            "--enforce-eager", "--max-num-seqs", "1", "--limit-mm-per-prompt", '{"image":0}'
        ]
    max_len = int(os.environ.get("MAX_MODEL_LEN", default_len))
    gpu_mem = float(os.environ.get("GPU_MEMORY_UTILIZATION", "0.80"))
    print(f"gpus={gpus} tp={tp} mem_gb={mem_gb:.1f} max_model_len={max_len} gpu_mem={gpu_mem}")

    cfg = VllmConfig(
        model=str(weights),
        port=8000,
        host="127.0.0.1",
        tool_call_parser="gemma4",
        reasoning_parser="gemma4",
        # Kaggle's default. The submission's include_thoughts overrides it per request.
        default_chat_template_kwargs={"enable_thinking": True},
        max_model_len=max_len,
        gpu_memory_utilization=gpu_mem,
        extra_args=extra,
        enable_auto_tool_choice=True,
        enable_lora=False,
        tensor_parallel_size=tp,
        startup_timeout=60 * 20,
    )
    import socket
    _sock = socket.socket()
    _running = False
    try:
        _sock.connect(("127.0.0.1", 8000))
        _running = True
        _sock.close()
    except Exception:
        pass

    server = VllmServer(cfg, adapter_manifest=None)
    if not _running and not GOLD:
        progress["message"] = "starting vllm"
        write_progress(results, progress)
        server.start()
    else:
        print("vLLM already running on port 8000; connecting to existing instance", flush=True)
    progress["message"] = "vllm_ready"
    write_progress(results, progress)
    models = server.create_model_registry(
        aliases=["gemma-4-31b-it-qat-w4a16-ct"],
        model_prefix="openai/",
        api_key="EMPTY",
    )
    limits, gen = build_submission_limits()
    rows = {}
    for line in (data / "tasks.jsonl").read_text().splitlines():
        if line.strip():
            row = json.loads(line)
            rows[row["instance_id"]] = row
    tasks = [t for t in load_tasks(data / "tasks.jsonl") if t.instance_id in ids]
    if not tasks:
        progress.update(phase="error", message="no matching tasks")
        write_progress(results, progress)
        try:
            server.stop()
        except Exception:
            pass
        return 1

    budget = load_eval_budget(sub)
    compaction, cache = kaggle_context_configs()
    eval_cfg = EvalConfig(
        tasks_path=data / "tasks.jsonl",
        snapshots_dir=data / "snapshots",
        results_dir=work,
        submission_dir=sub,
        models=models,
        sandbox="subprocess",
        timeout_seconds=budget["timeout_seconds"],
        max_time_minutes=budget["max_time_minutes"],
        max_tool_calls=budget["max_tool_calls"],
        max_turns=budget["max_turns"],
        limits=limits,
        generation_constraints=gen,
        graph_dir=str(data / "graphs"),
        embeddings_dir=str(data / "embeddings"),
        wheels_dir=data / "wheels",
        verbose=True,
        task_ids=ids,
        enable_sandbox_testing=True,
        context_cache_config=cache,
        events_compaction_config=compaction,
    )

    # The subprocess sandbox does not put src/ layouts on PYTHONPATH the way Kaggle's
    # Docker editable install does. This corrects the local sandbox, not the agent.
    import swegemma.sandbox.subprocess as sw_sub
    _orig_build_env = sw_sub.build_sanitized_env

    def _patched_build_sanitized_env(*, work_dir, tmp_dir, extra_env=None):
        env = _orig_build_env(work_dir=work_dir, tmp_dir=tmp_dir, extra_env=extra_env)
        src_dir = Path(work_dir) / "src"
        if src_dir.is_dir():
            curr = env.get("PYTHONPATH", "")
            if str(src_dir) not in curr:
                env["PYTHONPATH"] = f"{src_dir}:{curr}" if curr else str(src_dir)
        return env

    sw_sub.build_sanitized_env = _patched_build_sanitized_env

    # swegemma skips dependency installs for the subprocess sandbox; add period-correct task deps
    # in both the agent and the grading sandbox. Tasks run one at a time, so current[] is safe.
    import swegemma.evaluate as sw_eval
    import swegemma.harness.agent_runner as sw_agent
    import swegemma.harness.container_setup as sw_setup
    import swegemma.harness.verification as sw_verify

    current = {"created_at": ""}
    _orig_install = sw_setup.install_test_dependencies

    def _install_test_dependencies(docker, container_id, repo="", **kw):
        _orig_install(docker, container_id, repo, **kw)
        if isinstance(docker, sw_sub.SubprocessManager):
            install_task_deps(docker, container_id, repo, current["created_at"])

    for mod in (sw_setup, sw_agent, sw_verify, sw_eval):
        mod.install_test_dependencies = _install_test_dependencies

    capture = install_raw_capture()
    versions = {}
    for mod in ("vllm", "swegemma", "adk_submission", "google.adk", "litellm", "torch"):
        try:
            versions[mod] = getattr(__import__(mod, fromlist=["__version__"]), "__version__", "?")
        except Exception:
            versions[mod] = "missing"
    manifest = {
        "run_id": run_id,
        "description": os.environ.get("RUN_DESC", ""),
        "label": os.environ.get("RUN_LABEL", ""),
        "mode": "gold" if GOLD else "agent",
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "status": "running",
        "task_ids": [t.instance_id for t in tasks],
        "budget": budget,
        "compaction": {"interval": 5, "overlap": 2, "token_threshold": 14336, "retention": 5} if compaction else None,
        "env": {
            "gpu": gpu_line,
            "max_model_len": max_len,
            "tp": tp,
            "python": platform.python_version(),
            "versions": versions,
            "sandbox": "subprocess",
            "task_deps": "declared deps via uv --exclude-newer <task created_at>",
        },
        "config": config_snapshot(sub),
        "results": [],
    }
    for d in run_dirs:
        write_json(d / "manifest.json", manifest)

    ev = Evaluator(eval_cfg)
    if GOLD:  # submit task.patch instead of running the agent; grading is unchanged
        from adk_eval_core.tracing import SessionTrace

        async def _gold_patch(task, *args, **kwargs):
            return task.patch, None, SessionTrace()

        ev._run_agent_sandbox = _gold_patch
    resolved = 0
    detailed_report = []
    for i, task in enumerate(tasks, 1):
        print(f"[{i}/{len(tasks)}] {task.instance_id}", flush=True)
        progress.update(
            phase="task",
            index=i,
            total=len(tasks),
            instance_id=task.instance_id,
            resolved_so_far=resolved,
            message="",
        )
        write_progress(results, progress)
        capture.take()
        current["created_at"] = rows.get(task.instance_id, {}).get("created_at", "")
        t0 = time.time()
        crash = ""
        try:
            result = asyncio.run(ev.evaluate_task(task=task, task_index=i, total_tasks=len(tasks)))
        except Exception:
            import traceback

            result, crash = None, traceback.format_exc()
            print(crash, flush=True)
        wall = round(time.time() - t0, 1)
        ok = bool(getattr(result, "resolved", False))
        resolved += int(ok)
        patch = getattr(result, "agent_patch", "") or ""
        error_msg = (getattr(result, "error", "") or "") + (f"\nRUNNER CRASH\n{crash}" if crash else "")
        test_out = getattr(result, "test_output", "") or ""
        exit_code = getattr(result, "test_exit_code", -1)
        calls = tool_count(result)

        trace_path = Path(getattr(result, "trace_json_path", None) or work / "traces" / f"trace_{task.instance_id}.json")
        try:
            trace_data = json.loads(trace_path.read_text())
            try:
                from adk_eval_core.tracing.trace import SessionTrace

                trace_data = SessionTrace.from_dict(trace_data).to_dict(format="legacy")
            except Exception as exc:
                print(f"  trace kept as ATIF: {exc}", flush=True)
        except Exception as exc:
            trace_data = {"entries": [{"type": "error", "content": f"trace unavailable: {exc}"}]}
        log_path = work / "logs" / f"{task.instance_id}.log"
        agent_log = tail(log_path.read_text(errors="replace"), 60_000) if log_path.is_file() else ""

        row = rows.get(task.instance_id, {})
        summary = {
            "instance_id": task.instance_id,
            "repo": task.repo,
            "resolved": ok,
            "tool_calls": calls,
            "llm_calls": getattr(result, "total_llm_calls", None),
            "patch_length": len(patch),
            "wall_seconds": wall,
            "duration_seconds": getattr(result, "duration_seconds", None),
            "exit_code": exit_code,
            "error": error_msg[:300] if error_msg else None,
        }
        bundle = {
            "run_id": run_id,
            "summary": summary,
            "task": {
                "problem_statement": row.get("problem_statement", task.problem_statement),
                # swegemma shows non-empty hints_text to the agent as a "## Hints:" prompt section.
                "hints_text": row.get("hints_text", "") or "",
                "gold_patch": row.get("patch", ""),
                "test_patch": row.get("test_patch", ""),
                "created_at": row.get("created_at", ""),
            },
            "result": {
                "agent_patch": patch,
                "error": error_msg,
                "test_exit_code": exit_code,
                "test_output": tail(test_out),
            },
            "trace": trace_data,
            "llm_calls": capture.take(),
            "agent_log": agent_log,
        }
        manifest["results"].append(summary)
        for d in run_dirs:
            write_json(d / "tasks" / f"{task.instance_id}.json", bundle)
            write_json(d / "manifest.json", manifest)

        progress["tasks"].append({k: summary[k] for k in ("instance_id", "resolved", "tool_calls", "llm_calls", "patch_length", "error")})
        progress["resolved_so_far"] = resolved
        write_progress(results, progress)
        detailed_report.append({**summary, "patch": patch, "test_output": test_out})
        with (results / "eval_report.json").open("w", encoding="utf-8") as f:
            json.dump(detailed_report, f, indent=2)

        print(f"  resolved={ok} tools={calls} patch={len(patch)} wall={wall}s", flush=True)
        if not ok and error_msg:
            print(f"  failure_reason: {error_msg[:300]}", flush=True)

    resolution = f"{resolved}/{len(tasks)}"
    progress.update(
        phase="done",
        index=len(tasks),
        total=len(tasks),
        instance_id="",
        resolved_so_far=resolved,
        resolution=resolution,
        message="",
    )
    write_progress(results, progress)
    manifest.update(
        status="done",
        resolution=resolution,
        finished_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    )
    for d in run_dirs:
        write_json(d / "manifest.json", manifest)
    n = max(len(tasks), 1)
    print(f"RESOLUTION {resolution} ({resolved / n:.2%})  beat_0.13={resolved / n > 0.13}")
    if os.environ.get("KEEP_VLLM_ALIVE", "1") != "1":
        try:
            server.stop()
        except Exception:
            pass
    return 0 if tasks else 1


if __name__ == "__main__":
    # On the VM (run.env present) set up first; setup() re-runs this file with --no-setup.
    if "--no-setup" not in sys.argv and RUN_ENV.is_file():
        raise SystemExit(setup())
    raise SystemExit(main())
