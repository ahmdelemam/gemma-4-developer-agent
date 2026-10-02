"""One distillation attempt per call, in a worker process on the Modal GPU container.

Each worker process runs one attempt at a time (asyncio.run per attempt, like run_eval.py), so
swegemma's blocking tool calls and run_eval.RawCapture's process-wide LiteLLM callback stay
per-attempt while many attempts share the one vLLM server.

Writes <run dir>/tasks/<instance_id>.a<k>.json in run_eval.py's bundle format (so the dashboard and
the analyze-run digest read it) plus a "distill" block, and caches gold-patch checks in /data/gold/.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time
import traceback
from pathlib import Path

S: dict = {}  # settings from the driver
ROWS: dict[str, dict] = {}
G: dict = {}  # per-process harness objects


def init(settings: dict) -> None:
    """ProcessPoolExecutor initializer: import the harness once per process and patch it."""
    S.update(settings)
    sys.path.insert(0, settings["run_eval_dir"])
    import warnings

    import modal

    # swegemma's tools call the sandbox synchronously from inside ADK's event loop. Harmless here (one
    # attempt per process, nothing else on that loop), but Modal warns on every call.
    warnings.filterwarnings("ignore", category=modal.exception.AsyncUsageWarning)
    import run_eval as RE
    import swegemma.harness.agent_runner as sw_agent
    from adk_submission import VllmConfig, VllmServer
    from swegemma.config import build_submission_limits

    from distill import swegym

    ROWS.update(swegym.load_rows(Path(settings["parquet"])))

    # The task image already holds the repo and its deps: replace snapshot extraction with the
    # /testbed -> /workspace prep, and skip the wheel / editable / test-config steps (those target
    # the Kaggle sandbox image; pytest.ini and conftest.py would change these repos' test runs).
    def _prep(docker, sandbox_id, *a, **kw):
        docker.prepare_workspace(sandbox_id)

    noop = lambda *a, **kw: None  # noqa: E731
    sw_agent.extract_snapshot = _prep
    for name in ("setup_container_wheels", "install_editable_package", "install_test_dependencies",
                 "setup_workspace_test_config"):
        setattr(sw_agent, name, noop)

    cfg = VllmConfig(model=settings["weights"], port=8000, host="127.0.0.1", tool_call_parser="gemma4",
                     reasoning_parser="gemma4", default_chat_template_kwargs={"enable_thinking": True},
                     max_model_len=32768, enable_auto_tool_choice=True, enable_lora=False)
    G["models"] = VllmServer(cfg, adapter_manifest=None).create_model_registry(
        aliases=["gemma-4-31b-it-qat-w4a16-ct"], model_prefix="openai/", api_key="EMPTY")
    G["limits"], G["gen"] = build_submission_limits()
    G["compaction"], G["cache"] = RE.kaggle_context_configs()
    G["capture"] = RE.install_raw_capture() if not settings.get("gold_only") else None
    G["RE"] = RE
    G["app"] = modal.App.lookup(settings["app_name"], create_if_missing=True)


def _manager(iid: str):
    from distill.sandbox import ModalSandboxManager

    return ModalSandboxManager(iid, app=G["app"], registry_secret=S.get("registry_secret", ""),
                               default_timeout=S["command_timeout"])


def gold_check(iid: str) -> dict:
    """Grade the reference patch once per task (cached across runs). A task whose own fix does not
    pass here has a broken environment or test list; no GPU time is spent on it."""
    from distill import swegym

    path = Path(S["gold_dir"]) / f"{iid}.json"
    if path.is_file():
        rec = json.loads(path.read_text())
        if rec.get("resolved") or rec.get("grader") == swegym.GRADER_VERSION:
            return rec
        # A failure recorded by an older grader: re-run it under the current rules.
    t0 = time.time()
    try:
        rec = _manager(iid).grade_patch(ROWS[iid], ROWS[iid]["patch"], gold=True)
    except Exception as exc:
        return {"resolved": False, "infra_error": f"{type(exc).__name__}: {exc}"[:1000]}  # not cached: retried
    rec.update(instance_id=iid, seconds=round(time.time() - t0, 1), grader=swegym.GRADER_VERSION)
    G["RE"].write_json(path, rec)
    return rec


def run_job(iid: str, attempt: int) -> dict:
    """attempt 0 = gold check only. Returns a summary row; status "infra_error" is retried."""
    base = {"instance_id": iid, "attempt": attempt}
    try:
        if S.get("gold_check", True) or attempt == 0:
            gold = gold_check(iid)
            if gold.get("infra_error"):
                return {**base, "status": "infra_error", "error": gold["infra_error"]}
            if attempt == 0 or not gold.get("resolved"):
                return {**base, "status": "gold_pass" if gold.get("resolved") else "gold_fail",
                        "error": (gold.get("error") or "")[:300] or None}
        return _attempt(iid, attempt)
    except Exception:
        return {**base, "status": "infra_error", "error": traceback.format_exc()[-1500:]}


def _attempt(iid: str, attempt: int) -> dict:
    from swegemma.config import EvalConfig
    from swegemma.context import SwegemmaContext
    from swegemma.harness.agent_runner import run_agent_sandbox
    from swegemma.harness.verification import save_trace_artifact
    from swegemma.models import Task

    from distill import swegym
    from distill.sandbox import PREP_VERSION

    RE = G["RE"]
    row = ROWS[iid]
    hints = row["hints_text"] if S["hints"] else ""
    tid = f"{iid}.a{attempt}"
    work = Path("/tmp/distill_work") / tid
    sub = Path(S["agent_dir"])
    budget = S["budget"]
    cfg = EvalConfig(
        tasks_path=Path(S["parquet"]), snapshots_dir=Path("/nonexistent"), results_dir=work, submission_dir=sub,
        models=G["models"], sandbox="modal", timeout_seconds=budget["timeout_seconds"],
        max_time_minutes=budget["max_time_minutes"], max_tool_calls=budget["max_tool_calls"],
        max_turns=budget["max_turns"], limits=G["limits"], generation_constraints=G["gen"],
        graph_dir="/nonexistent", embeddings_dir="/nonexistent", wheels_dir=None, display_mode="quiet",
        enable_sandbox_testing=True, context_cache_config=G["cache"], events_compaction_config=G["compaction"],
    )
    task = Task(instance_id=tid, repo=row["repo"], base_commit=row["base_commit"],
                problem_statement=row["problem_statement"], patch=row["patch"], test_patch=row["test_patch"],
                hints_text=hints, created_at=str(row.get("created_at") or ""),
                FAIL_TO_PASS=tuple(row["FAIL_TO_PASS"]), PASS_TO_PASS=tuple(row["PASS_TO_PASS"]))
    mgr = _manager(iid)
    ctx = SwegemmaContext(docker_manager=mgr, container_id="", problem_statement=task.problem_statement,
                          hints_text=hints, task=task, repo=task.repo, graph_dir=cfg.graph_dir,
                          embeddings_dir=cfg.embeddings_dir, budget=cfg.budget, harness=cfg.harness)
    G["capture"].take()
    t0 = time.time()
    try:
        patch, error, trace = asyncio.run(run_agent_sandbox(mgr, cfg, task, Path("/nonexistent"), context=ctx))
    finally:
        mgr.cleanup_all()
    agent_s = round(time.time() - t0, 1)
    calls = G["capture"].take()
    error = error or ""
    if not calls and error.startswith("Sandbox execution error"):
        # The sandbox or workspace prep broke before the model ran: retry later, keep nothing.
        return {"instance_id": iid, "attempt": attempt, "status": "infra_error", "error": error[:1500]}

    broken = set(gold_check(iid).get("p2p_broken") or []) if S.get("gold_check", True) else set()
    graded_row = {**row, "PASS_TO_PASS": [t for t in row["PASS_TO_PASS"] if t not in broken]}
    grading = mgr.grade_patch(graded_row, patch) if patch.strip() else {"applied": False, "resolved": False}
    trace_data: object
    try:
        trace_path = save_trace_artifact(trace, work, tid)
        trace_data = json.loads(Path(trace_path).read_text())
        try:
            from adk_eval_core.tracing.trace import SessionTrace

            trace_data = SessionTrace.from_dict(trace_data).to_dict(format="legacy")
        except Exception:
            pass
    except Exception as exc:
        trace_data = {"entries": [{"type": "error", "content": f"trace unavailable: {exc}"}]}
    log_path = work / "logs" / f"{tid}.log"
    summary = {
        "instance_id": tid, "repo": row["repo"], "resolved": bool(grading.get("resolved")),
        "tool_calls": ctx.tool_calls_used, "llm_calls": ctx.llm_calls_used, "patch_length": len(patch),
        "wall_seconds": round(time.time() - t0, 1), "duration_seconds": agent_s,
        "exit_code": grading.get("test_exit_code", -1), "error": error[:300] or None,
    }
    bundle = {
        "run_id": S["run_id"],
        "summary": summary,
        "task": {
            "problem_statement": row["problem_statement"], "hints_text": row["hints_text"],
            "gold_patch": row["patch"], "test_patch": row["test_patch"], "created_at": str(row.get("created_at") or ""),
            "FAIL_TO_PASS": row["FAIL_TO_PASS"], "PASS_TO_PASS": row["PASS_TO_PASS"], "version": row.get("version"),
        },
        "result": {
            "agent_patch": patch, "error": error, "test_exit_code": grading.get("test_exit_code", -1),
            "test_output": RE.tail(grading.pop("test_output", "") or ""), "grading": grading,
        },
        "trace": trace_data,
        "llm_calls": calls,
        "agent_log": RE.tail(log_path.read_text(errors="replace"), 60_000) if log_path.is_file() else "",
        "distill": {
            "instance_id": iid, "attempt": attempt, "image": swegym.image_tag(iid), "prep": PREP_VERSION,
            "hints_used": bool(hints.strip()),
            # Exact text to delete from the first user message for training (swegym.sft_records).
            "hint_section": swegym.hint_section(hints),
            "mentions_hint": bool(hints.strip()) and swegym.mentions_hint(calls),
        },
    }
    RE.write_json(Path(S["run_dir"]) / "tasks" / f"{tid}.json", bundle)
    return {**summary, "instance_id": iid, "attempt": attempt, "status": "done", "prep": PREP_VERSION,
            "hints_used": bool(hints.strip()), "started_at": _iso(t0), "finished_at": _iso(time.time())}


def _iso(ts: float) -> str:
    """UTC timestamp; the driver drops attempts that overlap a vLLM hang window (modal_app._load_ledger)."""
    import datetime as dt

    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).isoformat(timespec="seconds")
