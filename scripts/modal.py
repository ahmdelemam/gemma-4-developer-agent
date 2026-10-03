#!/usr/bin/env python3
"""Modal CLI for SWE-Gym self-distillation: run our agent on SWE-Gym tasks with Gemma 4 31B QAT and
keep every trajectory for SFT (the Modal counterpart of colab.py).

    python scripts/modal.py setup  [--profile acc1]          # secrets + deploy + weights/data prefetch (CPU)
    python scripts/modal.py launch --profile acc1 --run-id sg_s1 --shard 1/5 [--attempts 5] [--gpu H100]
                                   [--concurrency 24] [--budget-usd 27] [--no-hints] [--limit N] [--gold]
    python scripts/modal.py status --profile acc1 --run-id sg_s1   # progress, $ spent, attempts/hour
    python scripts/modal.py logs   --profile acc1                  # stream the app's logs
    python scripts/modal.py stop   --profile acc1 --run-id sg_s1   # cancel the session (resumable)
    python scripts/modal.py pull   --profile acc1 --run-id sg_s1   # volume -> data/distilled_data/sg_s1/
    python scripts/modal.py follow --profile acc1 --run-id sg_s1   # status + sync results until the session ends
    python scripts/modal.py tasks --max-files 2 --count 1650       # SWE-Gym subset file for launch --tasks
    python scripts/modal.py export [--resolved-only] [--max-kaggle-minutes 6]  # bundles -> SFT jsonl
    python scripts/modal.py export --hf data/gemma-4-swe-gym-rft-trajectories [--push <user>/gemma-4-swe-gym-rft-trajectories]   # RFT set as a Hugging Face dataset

One account = one Modal profile (`modal token set --token-id ... --token-secret ... --profile acc1`).
Each account has its own volumes, so give each session its own --run-id and --shard.
The session runs on Modal (spawned, not attached): closing the laptop does not stop it, and a
relaunch with the same --run-id skips every attempt already saved. Code: src/distill/.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# This file is named modal.py: drop scripts/ from the path so `import modal` finds the SDK.
sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != ROOT / "scripts"]
sys.path.insert(0, str(ROOT / "src"))

APP = "gemma-distill"
VOLUME = "distilled-data"
LOCAL_OUT = ROOT / "data" / "distilled_data"  # gitignored with the rest of data/
# Workers per GPU: enough agents to keep the GPU busy while others wait on tools, few enough that
# each agent still decodes at Kaggle-like speed (its 6 min budget is wall-clock).
CONCURRENCY = {"H100": 24, "H200": 40, "A100-80GB": 20, "A100-40GB": 10, "L40S": 12, "B200": 48}  # B200: KV cache was 31% full at 31 agents (sg_b200)


def _env(profile: str) -> dict:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    if profile:
        env["MODAL_PROFILE"] = profile
    return env


def _modal_cli(args: list[str], profile: str, *, check: bool = True, **kw) -> subprocess.CompletedProcess:
    print("+ modal", " ".join(a if "TOKEN" not in a else a.split("=")[0] + "=***" for a in args), flush=True)
    return subprocess.run([sys.executable, "-m", "modal", *args], cwd=ROOT / "src", env=_env(profile),
                          check=check, **kw)


def _sdk(profile: str):
    if profile:
        os.environ["MODAL_PROFILE"] = profile
    import modal

    return modal


def _deploy(profile: str, gpu: str) -> None:
    env = _env(profile) | {"DISTILL_GPU": gpu}
    print(f"+ modal deploy distill.modal_app (gpu {gpu})", flush=True)
    subprocess.run([sys.executable, "-m", "modal", "deploy", "-m", "distill.modal_app"], cwd=ROOT / "src",
                   env=env, check=True)


def pack_agent(agent_dir: Path) -> bytes:
    """Same file set as colab.pack_agent: no variants/, no __pycache__."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for p in sorted(agent_dir.rglob("*")):
            parts = p.relative_to(agent_dir).parts
            if p.is_file() and "variants" not in parts and "__pycache__" not in parts and p.name != "desktop.ini":
                tar.add(p, arcname="agent/" + p.relative_to(agent_dir).as_posix())
    return buf.getvalue()


def _read_json(profile: str, path: str) -> dict | None:
    modal = _sdk(profile)
    try:
        vol = modal.Volume.from_name(VOLUME)
        return json.loads(b"".join(vol.read_file(path)))
    except (modal.exception.NotFoundError, FileNotFoundError):
        return None


def cmd_setup(args: argparse.Namespace) -> int:
    """Per account, once: Kaggle secret (wheelhouse + weights), deploy, then download weights and
    SWE-Gym into the account's volumes on a CPU container (no GPU billed)."""
    token = os.environ.get("KAGGLE_API_TOKEN", "")
    if not token:
        raise SystemExit("KAGGLE_API_TOKEN is not set (the image build and the weight download need it)")
    _modal_cli(["secret", "create", "kaggle", f"KAGGLE_API_TOKEN={token}", "--force"], args.profile,
               capture_output=True)
    user, pw = os.environ.get("DOCKERHUB_USERNAME", ""), os.environ.get("DOCKERHUB_TOKEN", "")
    if user and pw:  # optional: avoids Docker Hub's anonymous pull limit on the 2.4k SWE-Gym images
        _modal_cli(["secret", "create", "dockerhub", f"REGISTRY_USERNAME={user}", f"REGISTRY_PASSWORD={pw}",
                    "--force"], args.profile, capture_output=True)
    _deploy(args.profile, args.gpu)
    modal = _sdk(args.profile)
    print("prefetching weights (~20 GB) and SWE-Gym on a CPU container ...", flush=True)
    print(modal.Function.from_name(APP, "prefetch").remote())
    return 0


def cmd_launch(args: argparse.Namespace) -> int:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", args.run_id):
        raise SystemExit("run id: letters, digits, _ . - only")
    agent_dir = (ROOT / args.agent).resolve()
    if not (agent_dir / "agent.yaml").is_file():
        raise SystemExit(f"no agent.yaml in {agent_dir}")
    task_ids = None
    if args.tasks:
        p = ROOT / args.tasks
        raw = p.read_text() if p.is_file() else args.tasks
        task_ids = [t for t in re.split(r"[\s,]+", "\n".join(l.split("#", 1)[0] for l in raw.splitlines())) if t]
    opts = {
        "run_id": args.run_id, "desc": args.desc, "shard": args.shard, "task_ids": task_ids, "limit": args.limit,
        "seed": args.seed, "attempts": args.attempts, "hints": not args.no_hints, "gold_check": not args.no_gold_check,
        "concurrency": args.concurrency or CONCURRENCY.get(args.gpu, 16), "budget_usd": args.budget_usd, "gpu": args.gpu,
        "time_minutes": args.time_minutes, "registry_secret": "dockerhub" if args.dockerhub else "",
        "hang_since": args.hang_since,
    }
    # Two sessions on one run would both write its ledger: stop a previous one that still runs (and its
    # sandboxes, which would otherwise idle until their 1 h lifetime). Its unfinished attempts re-run.
    if _call_state(args.profile, args.run_id) == "running":
        print(f"{args.run_id} is still running: stopping it first (its finished attempts are kept)", flush=True)
        cmd_stop(args)
        _modal_cli(["app", "stop", APP, "-y"], args.profile, check=False, capture_output=True)
    _deploy(args.profile, args.gpu)
    modal = _sdk(args.profile)
    fn = modal.Function.from_name(APP, "gold" if args.gold else "distill")
    call = fn.spawn(opts, pack_agent(agent_dir))
    LOCAL_OUT.mkdir(parents=True, exist_ok=True)
    calls_file = LOCAL_OUT / "calls.json"
    calls = json.loads(calls_file.read_text()) if calls_file.is_file() else {}
    calls[f"{args.profile or 'default'}/{args.run_id}"] = call.object_id
    calls_file.write_text(json.dumps(calls, indent=1))
    print(f"spawned {'gold check' if args.gold else 'distill'} {args.run_id} ({call.object_id}) "
          f"on {'CPU' if args.gold else args.gpu}, {opts['concurrency']} workers")
    print(f"watch: python scripts/modal.py status --profile {args.profile} --run-id {args.run_id}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    p = _read_json(args.profile, f"/{args.run_id}/progress.json")
    if not p:
        calls_file = LOCAL_OUT / "calls.json"
        calls = json.loads(calls_file.read_text()) if calls_file.is_file() else {}
        if f"{args.profile or 'default'}/{args.run_id}" not in calls:
            print(f"{args.run_id} was never launched from this machine (no progress on the volume either)")
        else:
            print(f"no progress yet for {args.run_id}: the container start and vLLM model load take 5-10 min "
                  f"(watch: python scripts/modal.py --profile {args.profile} logs)")
        return 1
    print(_status_line(p))
    return 0


def _status_line(p: dict) -> str:
    c = p.get("counts") or {}
    done = c.get("done", 0)
    return (f"{p['run_id']} [{p['phase']}] gpu={p.get('gpu')} attempts done={done} resolved={p.get('resolved')} "
            f"({p.get('resolved', 0) / max(done, 1):.0%}) left={p.get('jobs_left')} running={p.get('running')}\n"
            f"  gold_fail={c.get('gold_fail', 0)} gold_pass={c.get('gold_pass', 0)} infra_error={c.get('infra_error', 0)}"
            f"  rate={p.get('attempts_per_hour')}/h  spent~${p.get('spent_usd')} (estimate, all costs) of ${p.get('budget_usd')}"
            f"  updated {p.get('updated_at')}")


def _call_state(profile: str, run_id: str) -> str:
    """'running', 'finished' or 'failed: <why>' for the session spawned by launch ('' if unknown)."""
    calls_file = LOCAL_OUT / "calls.json"
    calls = json.loads(calls_file.read_text()) if calls_file.is_file() else {}
    cid = calls.get(f"{profile or 'default'}/{run_id}")
    if not cid:
        return ""
    modal = _sdk(profile)
    try:
        modal.FunctionCall.from_id(cid).get(timeout=0)
        return "finished"
    except (TimeoutError, modal.exception.TimeoutError):
        return "running"
    except Exception as exc:
        return f"failed: {type(exc).__name__}: {str(exc)[:300]}"


def sync_run(profile: str, run_id: str, *, gold: bool = False) -> int:
    """Download new or changed files of /<run_id> (and /gold) into data/distilled_data/. Attempt
    bundles never change once written, so repeated syncs only fetch what finished since."""
    modal = _sdk(profile)
    vol = modal.Volume.from_name(VOLUME)
    got = 0
    for top in [run_id] + (["gold"] if gold else []):
        for e in vol.listdir(top, recursive=True):
            if e.type != modal.volume.FileEntryType.FILE or e.path.endswith(".part"):
                continue
            dst = LOCAL_OUT / e.path
            if dst.is_file() and dst.stat().st_size == e.size and not e.path.endswith(("progress.json", "manifest.json", "results.jsonl")):
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            tmp = dst.with_name(dst.name + ".part")
            with tmp.open("wb") as f:
                for chunk in vol.read_file(e.path):
                    f.write(chunk)
            os.replace(tmp, dst)
            got += 1
    return got


def cmd_logs(args: argparse.Namespace) -> int:
    return _modal_cli(["app", "logs", APP], args.profile, check=False).returncode


def cmd_stop(args: argparse.Namespace) -> int:
    calls_file = LOCAL_OUT / "calls.json"
    calls = json.loads(calls_file.read_text()) if calls_file.is_file() else {}
    cid = calls.get(f"{args.profile or 'default'}/{args.run_id}")
    if not cid:
        raise SystemExit(f"no spawned call recorded for {args.run_id}; stop it in the Modal dashboard")
    modal = _sdk(args.profile)
    modal.FunctionCall.from_id(cid).cancel()
    print(f"cancelled {cid}; relaunch with the same --run-id to resume")
    return 0


def cmd_pull(args: argparse.Namespace) -> int:
    """Copy /<run_id> from the volume (bundles, manifest, ledger) into data/distilled_data/<run_id>/."""
    n = sync_run(args.profile, args.run_id, gold=args.gold)
    print(f"{n} new/updated files -> {LOCAL_OUT / args.run_id}")
    return 0


def cmd_follow(args: argparse.Namespace) -> int:
    """Like colab.py follow: print status when it changes, sync finished attempts every --sync
    minutes, and do a final sync when the session ends. Ctrl+C stops following, not the session."""
    last_line, last_sync = "", 0.0
    while True:
        p = _read_json(args.profile, f"/{args.run_id}/progress.json")
        state = _call_state(args.profile, args.run_id)
        line = _status_line(p) if p else "waiting for the session to start (container + vLLM load: 5-10 min)"
        if line != last_line:
            print(time.strftime("%H:%M:%S"), line, flush=True)
            last_line = line
        ended = (p or {}).get("phase") in ("done", "budget") or state == "finished" or state.startswith("failed")
        if p and (ended or time.time() - last_sync > args.sync * 60):
            n = sync_run(args.profile, args.run_id, gold=True)
            last_sync = time.time()
            if n:
                print(f"  synced {n} files -> {LOCAL_OUT / args.run_id}", flush=True)
        if ended:
            if state.startswith("failed"):
                print(f"session {state}\n  resume: rerun the same launch command; details: "
                      f"python scripts/modal.py --profile {args.profile} logs")
                return 1
            print(f"session ended ({(p or {}).get('phase')}); everything is in {LOCAL_OUT / args.run_id}")
            return 0
        time.sleep(30)


def cmd_export(args: argparse.Namespace) -> int:
    """Training conversations from pulled bundles, hints removed from the prompts (swegym.sft_records).
    With attempts.jsonl next to the bundles (`unify`), each assistant turn carries `weight` (0 = masked
    turn, dataset.turn_masks). --hf writes a Hugging Face dataset folder instead of one jsonl."""
    from distill import swegym

    if args.hf:
        return _export_hf(args)
    runs = [Path(r) for r in args.runs] or sorted(p for p in LOCAL_OUT.iterdir() if (p / "tasks").is_dir())
    out = Path(args.out)
    # Filters apply per attempt (all its conversations stay or go together); then --max-per-task keeps the
    # shortest attempts of each task (fewest tool calls, then least thinking: swegym.brevity).
    picked: dict[str, list[tuple]] = {}
    n_attempts = 0
    rft: dict[str, dict] = {}
    rows: dict[str, dict] = {}
    for run in runs:  # unify's per-attempt rows: the RFT rule (dataset.rft_rejections) and the turn masks
        led = run / "attempts.jsonl"
        if not led.is_file():
            if args.rft:
                raise SystemExit(f"--rft needs {led}: export from data/distilled_dataset after `unify`")
            continue
        for line in led.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            rows[r["id"]] = r
            if r.get("rft_rank") and (not args.tier_a_only or r.get("rft_tier") == "A"):
                rft[r["id"]] = r
    for run in runs:
        for bf in sorted((run / "tasks").glob("*.json")):
            if args.rft and bf.stem not in rft:
                continue
            bundle = json.loads(bf.read_text(encoding="utf-8"))
            masks = {int(k): v for k, v in (rows.get(bf.stem, {}).get("masked_calls") or {}).items()}
            recs = swegym.sft_records(bundle, masks=masks)
            if not recs:
                continue
            n_attempts += 1
            r0 = recs[0]
            if args.resolved_only and not r0["resolved"]:
                continue
            if args.max_kaggle_minutes and r0["kaggle_minutes"] > args.max_kaggle_minutes:
                continue
            if args.drop_hint_flags and (r0["mentions_hint"] or any(r["hint_leak"] for r in recs)):
                continue
            key = swegym.brevity(bundle.get("llm_calls") or [], (bundle.get("summary") or {}).get("tool_calls"))
            if args.rft:  # tier A first, then the dataset's brevity order
                key = (rft[bf.stem]["rft_rank"], 0)
            picked.setdefault(r0["instance_id"], []).append((key, run.name, recs, rows.get(bf.stem, {})))
    n = kept = attempts = 0
    with out.open("w", encoding="utf-8") as f:
        for iid, group in sorted(picked.items()):
            group.sort(key=lambda g: g[0])
            for rank, (key, run_name, recs, _) in enumerate(group[: args.max_per_task or None], 1):
                attempts += 1
                for rec in recs:
                    n += 1
                    if args.agent_only and rec["kind"] != "agent":
                        continue
                    kept += 1
                    f.write(json.dumps({**rec, "run_id": run_name, "task_rank": rank, "tool_calls": key[0],
                                        "thinking_chars": key[1]}, ensure_ascii=False) + "\n")
    print(f"{attempts} attempts on {len(picked)} tasks (of {n_attempts} attempts read) -> {kept} conversations -> {out}")
    return 0


def _export_hf(args: argparse.Namespace) -> int:
    """The training set as a Hugging Face folder (dataset.build_hf): the build config comes from --config
    (a config.json saved by an earlier build or the dashboard), then the flags given here override it."""
    from distill import dataset

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8")) if args.config else {}
    if args.max_per_task:
        cfg["max_per_task"] = args.max_per_task
    if args.summaries_per_task is not None:
        cfg["summaries_per_task"] = args.summaries_per_task
    if args.agent_only:
        cfg["summaries_per_task"] = 0
    if args.tier_a_only:
        cfg["tiers"] = ["A"]
    if args.max_kaggle_minutes:
        cfg["max_kaggle_minutes"] = args.max_kaggle_minutes
    out = Path(args.hf)
    dataset.build_hf(cfg, out)
    if args.push:  # private by default: the system prompt is our competition prompt
        from huggingface_hub import HfApi

        api = HfApi()
        api.create_repo(args.push, repo_type="dataset", private=not args.public, exist_ok=True)
        api.upload_folder(repo_id=args.push, repo_type="dataset", folder_path=str(out))
        print(f"pushed -> https://huggingface.co/datasets/{args.push} ({'public' if args.public else 'private'})")
    return 0



def cmd_unify(args: argparse.Namespace) -> int:
    """Clean + unify the pulled runs into data/distilled_dataset/ (read-only on data/distilled_data/,
    so it is safe while sessions run). The dashboard's Distilled tabs read the result."""
    from distill import dataset

    report = dataset.unify(args.runs or None, out=ROOT / args.out)
    print(json.dumps(report, indent=1))
    return 0


def cmd_tasks(args: argparse.Namespace) -> int:
    """Write a SWE-Gym subset for --tasks: the tasks whose reference fix is smallest (the competition's
    are mostly one file, ~12 lines), so the budget goes to tasks like the hidden ones."""
    from huggingface_hub import hf_hub_download

    from distill import swegym

    rows = swegym.load_rows(Path(hf_hub_download(swegym.DATASET, swegym.PARQUET, repo_type="dataset")))
    size = {i: swegym.patch_size(r["patch"]) for i, r in rows.items()}
    ok = [i for i in rows if size[i][0] <= args.max_files and size[i][1] <= args.max_lines]
    ok.sort(key=lambda i: (size[i][1], size[i][0], i))
    ids = sorted(ok[: args.count] if args.count else ok)
    out = ROOT / args.out
    smallest = f", smallest {args.count}" if args.count else ""
    header = f"# {len(ids)} SWE-Gym tasks: <= {args.max_files} files, <= {args.max_lines} changed lines{smallest}"
    out.write_text("\n".join([header + " (scripts/modal.py tasks)", *ids]) + "\n", encoding="utf-8", newline="\n")
    repos: dict[str, int] = {}
    for i in ids:
        repos[rows[i]["repo"]] = repos.get(rows[i]["repo"], 0) + 1
    print(f"{len(ids)} tasks -> {out}")
    print("  " + ", ".join(f"{r.split('/')[1]} {n}" for r, n in sorted(repos.items(), key=lambda x: -x[1])))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Modal SWE-Gym distillation CLI")
    ap.add_argument("--profile", default=os.environ.get("MODAL_PROFILE", ""), help="Modal profile = account")
    # --profile also works after the subcommand; SUPPRESS keeps the global value when it is not given there.
    prof = argparse.ArgumentParser(add_help=False)
    prof.add_argument("--profile", default=argparse.SUPPRESS, help="Modal profile = account")
    sub = ap.add_subparsers(dest="cmd", required=True)
    _add = sub.add_parser
    sub.add_parser = lambda *a, **kw: _add(*a, parents=[prof], **kw)  # type: ignore[method-assign]

    s = sub.add_parser("setup", help="secrets, deploy, prefetch weights + SWE-Gym (CPU)")
    s.add_argument("--gpu", default="H100")
    s.set_defaults(func=cmd_setup)

    s = sub.add_parser("launch", help="spawn a distillation (or --gold check) session")
    s.add_argument("--run-id", required=True)
    s.add_argument("--desc", default="")
    s.add_argument("--agent", default="agent")
    s.add_argument("--shard", default="", help="k/n: this session's slice of the shuffled 2438 tasks")
    s.add_argument("--tasks", default="", help="file or comma list of SWE-Gym ids (combine with --shard to split it)")
    s.add_argument("--limit", type=int, default=0, help="first N tasks of the selection")
    s.add_argument("--seed", type=int, default=0, help="shuffle seed; keep it equal across accounts")
    s.add_argument("--attempts", type=int, default=5)
    s.add_argument("--gpu", default="H100", choices=sorted(CONCURRENCY))
    s.add_argument("--concurrency", type=int, default=0, help="parallel agents (default by GPU)")
    s.add_argument("--budget-usd", type=float, default=27.0,
                   help="stop starting attempts once the estimated spend (GPU + driver + sandboxes) reaches this")
    s.add_argument("--time-minutes", type=float, default=0, help="override eval_config max_time_minutes")
    s.add_argument("--no-hints", action="store_true", help="do not show SWE-Gym hints_text to the agent")
    s.add_argument("--no-gold-check", action="store_true", help="skip grading the reference patch first")
    s.add_argument("--gold", action="store_true", help="CPU only: grade reference patches, no model")
    s.add_argument("--dockerhub", action="store_true", help="pull task images with the dockerhub secret")
    s.add_argument("--hang-since", default="",
                   help="UTC time a vLLM hang started (e.g. 2026-10-02T17:09:00+00:00): attempts that overlap it re-run")
    s.set_defaults(func=cmd_launch)

    for name, fn, hlp in (("status", cmd_status, "progress and spend"), ("stop", cmd_stop, "cancel a session"),
                          ("pull", cmd_pull, "download a run from the volume")):
        s = sub.add_parser(name, help=hlp)
        s.add_argument("--run-id", required=True)
        if name == "pull":
            s.add_argument("--gold", action="store_true", help="also pull /gold (reference patch checks)")
        s.set_defaults(func=fn)
    s = sub.add_parser("follow", help="print progress, sync results as they finish, final sync at the end")
    s.add_argument("--run-id", required=True)
    s.add_argument("--sync", type=float, default=10, help="minutes between partial syncs")
    s.set_defaults(func=cmd_follow)
    sub.add_parser("logs", help="stream app logs").set_defaults(func=cmd_logs)

    s = sub.add_parser("unify", help="clean + unify pulled runs into data/distilled_dataset/ (for the dashboard)")
    s.add_argument("runs", nargs="*", help="run ids under data/distilled_data/ (default: every sg_a<N>)")
    s.add_argument("--out", default="data/distilled_dataset")
    s.set_defaults(func=cmd_unify)

    s = sub.add_parser("tasks", help="write a SWE-Gym subset (smallest reference fixes) for launch --tasks")
    s.add_argument("--max-files", type=int, default=2)
    s.add_argument("--max-lines", type=int, default=10_000, help="changed lines in the reference patch")
    s.add_argument("--count", type=int, default=0, help="keep the N smallest")
    s.add_argument("--out", default="experiments/swegym_tasks.txt")
    s.set_defaults(func=cmd_tasks)

    s = sub.add_parser("export", help="SFT jsonl from pulled runs, hints stripped")
    s.add_argument("runs", nargs="*", help="run dirs (default: all under data/distilled_data/)")
    s.add_argument("--out", default=str(LOCAL_OUT / "sft.jsonl"))
    s.add_argument("--resolved-only", action="store_true")
    s.add_argument("--rft", action="store_true",
                   help="keep only the dashboard's RFT candidates (attempts.jsonl from `unify`), best first per task")
    s.add_argument("--tier-a-only", action="store_true", help="with --rft: only attempts that called submit_patch")
    s.add_argument("--drop-hint-flags", action="store_true",
                   help="drop attempts where the model mentions the hints or hint text leaks into a conversation")
    s.add_argument("--max-per-task", type=int, default=0,
                   help="keep at most N attempts per task, shortest first (fewest tool calls, then least thinking)")
    s.add_argument("--agent-only", action="store_true",
                   help="skip compaction-summary calls (kind=summary); keep them to also train the summarizer")
    s.add_argument("--max-kaggle-minutes", type=float, default=0,
                   help="drop conversations whose estimated Kaggle time (swegym.kaggle_seconds) exceeds this, e.g. 6")
    s.add_argument("--hf", default="", help="write a Hugging Face dataset folder here (dataset.build_hf: train/validation by task, "
                                             "dataset card, config.json); reads data/distilled_dataset")
    s.add_argument("--summaries-per-task", type=int, default=None,
                   help="with --hf: compaction-summary conversations kept per task (-1 = all, 0 = none; default 1)")
    s.add_argument("--config", default="", help="with --hf: a build config.json (from an earlier build or the dashboard)")
    s.add_argument("--push", default="", help="with --hf: upload the folder to this HF dataset repo (private)")
    s.add_argument("--public", action="store_true", help="with --push: create the repo public")
    s.set_defaults(func=cmd_export)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
