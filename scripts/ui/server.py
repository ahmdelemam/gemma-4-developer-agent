#!/usr/bin/env python3
"""Local page for Colab eval progress and past runs. Does not allocate a GPU."""
from __future__ import annotations

import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from distill import dataset
from eval import behavior, run_store
from eval.colab_progress import SESSION, download_progress, scores_dir, snapshot
from eval.colab_pull import pull_results, sync_run_dir

HTML = Path(__file__).with_name("dashboard.html")
HOST = "127.0.0.1"
PORT = 8765

_lock = threading.Lock()
_state = {
    "ok": False,
    "line": "waiting for progress.json",
    "error": "",
    "progress": None,
    "fetched_at": "",
    "runs": [],
}


def _refresh() -> None:
    while True:
        try:
            snap = snapshot()
        except Exception as exc:
            with _lock:
                _state["log_error"] = str(exc)[:500]
            time.sleep(5)
            continue
        with _lock:
            _state.clear()
            _state.update(snap)
        time.sleep(5)


def _sync_now() -> dict:
    """Refresh button: copy the VM's latest finished tasks (or the whole run once it ended)."""
    session = os.environ.get("COLAB_SESSION", SESSION)
    try:
        progress, error = download_progress(scores_dir(), session)
        if not progress:
            return {"synced": False, "error": error}
        if progress.get("phase") in ("done", "error"):
            synced = pull_results(session, progress) is not None
        else:
            synced = sync_run_dir(session, progress)
        return {"synced": synced, "phase": progress.get("phase"), "index": progress.get("index")}
    except Exception as exc:
        return {"synced": False, "error": str(exc)[:300]}


# Build dataset tab: one build at a time, in a background thread; the page polls /api/build/status.
_build = {"state": "idle", "done": 0, "total": 0, "name": "", "error": "", "stats": None}


def _start_build(cfg: dict, name: str) -> dict:
    out = dataset.hf_dir(name)
    if out is None:
        return {"error": "folder name: letters, digits, '_', '-', '.' only"}
    with _lock:
        if _build["state"] == "running":
            return {"error": "a build is already running"}
        _build.update(state="running", done=0, total=0, name=name, error="", stats=None)

    def progress(done: int, total: int) -> None:
        _build.update(done=done, total=total)

    def run() -> None:
        try:
            stats = dataset.build_hf(cfg, out, log=lambda *_: None, progress=progress)
            _build.update(state="done", stats={k: stats[k] for k in ("conversations", "attempts", "tasks", "train_turns", "masked_turns")})
        except Exception as exc:
            _build.update(state="error", error=str(exc)[:500])

    threading.Thread(target=run, daemon=True).start()
    return dict(_build)


class Handler(BaseHTTPRequestHandler):
    def _json(self, payload: object, status: int = 200) -> None:
        body = json.dumps(payload, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _debug_api(self, path: str, query: dict) -> bool:
        one = lambda key: (query.get(key) or [""])[0]
        if path == "/api/runs":
            self._json({"runs": run_store.list_runs(), "dirs": [str(d) for d in run_store.runs_dirs()]})
        elif path == "/api/run":
            run = run_store.get_run(one("id"))
            self._json(run if run else {"error": "run not found"}, 200 if run else 404)
        elif path == "/api/task":
            task = run_store.get_task(one("run"), one("id"))
            self._json(task if task else {"error": "task not found"}, 200 if task else 404)
        elif path == "/api/sync":
            self._json(_sync_now())
        elif path == "/api/behavior":
            self._json(behavior.overview())
        elif path == "/api/behavior/hits":
            self._json({"hits": behavior.occurrences(one("issue"), one("run"))})
        elif path == "/api/behavior/steps":
            w = behavior.window(one("run"), one("task"))
            self._json(w if w else {"error": "task not found"}, 200 if w else 404)
        elif path == "/api/distill":
            if one("rebuild"):  # Reload button: fold in what `follow` pulled since (only reads data/distilled_data)
                try:
                    dataset.unify(log=lambda *_: None)
                except Exception as exc:
                    self._json({"error": f"unify failed: {exc}"[:500], "attempts": [], "tasks": []})
                    return True
            self._json(dataset.load())
        elif path == "/api/distill/task":
            t = dataset.task(one("id"))
            self._json(t if t else {"error": "attempt not found"}, 200 if t else 404)
        elif path == "/api/hfds/list":  # built training sets (folders under data/)
            self._json({"datasets": dataset.hf_datasets()})
        elif path == "/api/hfds":  # one built training set: row list without messages, config, stats
            out = dataset.hf_dir(one("name") or dataset.HF_DIR.name)
            idx = dataset.hf_index(out) if out else {"error": "bad dataset name", "rows": []}
            self._json({k: v for k, v in idx.items() if k != "_where"})
        elif path == "/api/hfds/row":
            out = dataset.hf_dir(one("name") or dataset.HF_DIR.name)
            r = dataset.hf_row(one("id"), out) if out else None
            self._json(r if r else {"error": "row not found"}, 200 if r else 404)
        elif path == "/api/build/defaults":
            self._json({"config": dataset.build_config(), "mask_reasons": dataset.MASK_REASONS,
                        "issues": behavior.load_catalog().get("issues", [])})
        elif path == "/api/build/status":
            self._json(dict(_build))
        elif path == "/api/compare":
            cmp = run_store.compare(one("a"), one("b"))
            self._json(cmp if cmp else {"error": "run not found"}, 200 if cmp else 404)
        else:
            return False
        return True

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        if path in ("/api/build/preview", "/api/build"):
            try:
                data = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                cfg = data.get("config") or {}
                if path == "/api/build/preview":
                    self._json(dataset.build_preview(cfg))
                else:
                    self._json(_start_build(cfg, str(data.get("name") or "")))
            except Exception as exc:
                self._json({"error": str(exc)[:300]}, 400)
            return
        if path != "/api/notes":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            data = json.loads(self.rfile.read(length) or b"{}")
            notes = run_store.set_notes(str(data.get("run_id", "")), str(data.get("description", "")))
            self._json(notes)
        except FileNotFoundError:
            self._json({"error": "run not found"}, 404)
        except Exception as exc:
            self._json({"error": str(exc)[:300]}, 400)

    def do_GET(self) -> None:
        path, _, qs = self.path.partition("?")
        if path.startswith("/api/") and path != "/api/state":
            if self._debug_api(path, parse_qs(qs)):
                return
        if path == "/api/state":
            with _lock:
                body = json.dumps(_state).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path in ("/", "/index.html", "/debug"):
            data = HTML.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        self.send_error(404)

    def log_message(self, fmt: str, *args) -> None:
        return


def main() -> int:
    if not HTML.is_file():
        print(f"missing {HTML}")
        return 1
    thread = threading.Thread(target=_refresh, daemon=True)
    thread.start()
    try:
        server = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError as exc:
        print(f"could not bind {HOST}:{PORT}: {exc}")
        return 1
    print(f"http://{HOST}:{PORT}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
