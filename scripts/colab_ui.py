#!/usr/bin/env python3
"""Local page for Colab eval progress and past runs. Does not allocate a GPU."""
from __future__ import annotations

import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from eval.colab_progress import snapshot

HTML = Path(__file__).with_name("colab_status.html")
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


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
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
        if path in ("/", "/index.html"):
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
