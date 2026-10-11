#!/usr/bin/env python3
"""RFT LoRA training on Modal: the notebook's setup (notebooks/huggingface_text_finetune_qlora.ipynb)
as a job that runs on its own, with checkpoints on a Modal volume. Code: src/train/.

    python scripts/train.py setup  --profile acc4                    # HF_TOKEN secret + deploy
    python scripts/train.py launch --profile acc4 --gpu B200 --max-steps 3   # timing test (run name gets -steps3-B200)
    python scripts/train.py launch --profile acc4 --gpu B200 --run-name rft-r16a16-ep3
    python scripts/train.py logs   --profile acc4                    # stream the job's logs (pace, losses, cost)
    python scripts/train.py stop   --profile acc4 --run-name rft-r16a16-ep3
    python scripts/train.py pull   --profile acc4 --run-name rft-r16a16-ep3   # volume -> data/adapters/<run>/

The logs show loss and pace per step; curves.png is refreshed on the volume every 10 steps (`pull` it
any time). A relaunch with the same --run-name resumes from the last checkpoint. The best adapter is pushed (private) to the HF repo in src/train/rft.py.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# scripts/ also holds modal.py: drop it from the path so `import modal` finds the SDK.
sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != ROOT / "scripts"]

APP = "gemma-train"
VOLUME = "gemma-train"
CALLS = ROOT / "data" / "train_calls.json"  # run -> Modal call id, for `stop` (gitignored with data/)


def _env(profile: str) -> dict:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    if profile:
        env["MODAL_PROFILE"] = profile
    return env


def _modal_cli(args: list[str], profile: str, **kw) -> subprocess.CompletedProcess:
    print("+ modal", " ".join(a.split("=")[0] + "=***" if "=" in a else a for a in args), flush=True)
    return subprocess.run([sys.executable, "-m", "modal", *args], cwd=ROOT / "src", env=_env(profile), **kw)


def _sdk(profile: str):
    if profile:
        os.environ["MODAL_PROFILE"] = profile
    import modal

    return modal


def _deploy(profile: str) -> None:
    _modal_cli(["deploy", "-m", "train.modal_app"], profile, check=True)


def _calls() -> dict:
    return json.loads(CALLS.read_text()) if CALLS.is_file() else {}


def cmd_setup(args: argparse.Namespace) -> int:
    """Per account, once: the hf secret from the environment, then deploy."""
    hf = os.environ.get("HF_TOKEN", "")
    if not hf:
        raise SystemExit("set HF_TOKEN (write access) in the environment first")
    _modal_cli(["secret", "create", "hf", f"HF_TOKEN={hf}", "--force"], args.profile, check=True, capture_output=True)
    _deploy(args.profile)
    return 0


def cmd_launch(args: argparse.Namespace) -> int:
    run = args.run_name + (f"-steps{args.max_steps}-{args.gpu}" if args.max_steps > 0 else "")
    _deploy(args.profile)
    modal = _sdk(args.profile)
    fn = modal.Function.from_name(APP, "train").with_options(gpu=args.gpu, timeout=int(args.hours * 3600))
    opts = {"run_name": run, "gpu": args.gpu, "max_steps": args.max_steps, "hours": args.hours, "attn": args.attn}
    opts |= {k: v for k, v in (("epochs", args.epochs), ("lr", args.lr), ("lora_r", args.lora_r),
                               ("lora_alpha", args.lora_alpha)) if v is not None}
    call = fn.spawn(opts)
    calls = _calls()
    calls[f"{args.profile or 'default'}/{run}"] = call.object_id
    CALLS.parent.mkdir(parents=True, exist_ok=True)
    CALLS.write_text(json.dumps(calls, indent=1))
    print(f"spawned {run} on {args.gpu} (stops after {args.hours:g} h at most)\n"
          f"logs:   python scripts/train.py logs --profile {args.profile}\n"
          f"curves: python scripts/train.py pull --profile {args.profile} --run-name {run}")
    return 0


def cmd_logs(args: argparse.Namespace) -> int:
    return _modal_cli(["app", "logs", APP], args.profile).returncode


def cmd_stop(args: argparse.Namespace) -> int:
    cid = _calls().get(f"{args.profile or 'default'}/{args.run_name}")
    if not cid:
        raise SystemExit(f"no launched call for {args.run_name} on this profile")
    modal = _sdk(args.profile)
    modal.FunctionCall.from_id(cid).cancel()
    print(f"cancelled {args.run_name}; checkpoints stay on the volume (relaunch resumes)")
    return 0


def cmd_pull(args: argparse.Namespace) -> int:
    """Best adapter, curves and logs (not the checkpoints) -> data/adapters/<run>/."""
    modal = _sdk(args.profile)
    vol = modal.Volume.from_name(VOLUME)
    dst = ROOT / "data" / "adapters" / args.run_name
    n = 0
    for e in vol.listdir(f"/runs/{args.run_name}", recursive=True):
        rel = e.path.split(f"runs/{args.run_name}/", 1)[-1]
        if e.type != modal.volume.FileEntryType.FILE or rel.startswith("checkpoint-"):
            continue
        out = dst / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("wb") as f:
            vol.read_file_into_fileobj(e.path, f)
        n += 1
    print(f"{n} files -> {dst}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="RFT LoRA training on Modal")
    ap.add_argument("--profile", default=os.environ.get("MODAL_PROFILE", ""), help="Modal profile = account")
    prof = argparse.ArgumentParser(add_help=False)
    prof.add_argument("--profile", default=argparse.SUPPRESS, help="Modal profile = account")
    sub = ap.add_subparsers(dest="cmd", required=True)
    _add = sub.add_parser
    sub.add_parser = lambda *a, **kw: _add(*a, parents=[prof], **kw)  # type: ignore[method-assign]

    sub.add_parser("setup", help="hf secret, then deploy").set_defaults(func=cmd_setup)
    s = sub.add_parser("launch", help="spawn a training run")
    s.add_argument("--run-name", default="rft-r16a16-ep3")
    s.add_argument("--gpu", default="B200", help="Modal GPU: H100, H200, B200, B300, ...")
    s.add_argument("--max-steps", type=int, default=-1, help="timing test: stop after N optimizer steps (no HF push)")
    s.add_argument("--hours", type=float, default=10,
                   help="hard time limit for the job; training stops cleanly (eval, save, push) 30 min before it")
    s.add_argument("--attn", default="chunks", choices=["chunks", "sdpa"],
                   help="chunks: sliding-window layers attend only inside their window (same output, ~18%% faster)")
    s.add_argument("--epochs", type=int, default=None)
    s.add_argument("--lr", type=float, default=None)
    s.add_argument("--lora-r", type=int, default=None)
    s.add_argument("--lora-alpha", type=int, default=None)
    s.set_defaults(func=cmd_launch)
    sub.add_parser("logs", help="stream the training logs").set_defaults(func=cmd_logs)
    for name, fn, hlp in (("stop", cmd_stop, "cancel a run"), ("pull", cmd_pull, "download a run's adapter + curves")):
        s = sub.add_parser(name, help=hlp)
        s.add_argument("--run-name", required=True)
        s.set_defaults(func=fn)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
