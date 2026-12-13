"""Zero-dependency HTTP + SSE Live Visualizer and Human-in-the-Loop Control Server."""

from __future__ import annotations

import json
import time
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .events import export_run_markdown, load_run
from .hitl import HitlController


def _discover_runs(runs_dir: Path, demo_dir: Optional[Path]) -> List[Tuple[str, Path, bool]]:
    """Return list of (run_id, path, is_demo) sorted newest-first."""
    found: List[Tuple[str, Path, bool]] = []
    seen = set()

    if runs_dir.is_dir():
        candidates = sorted(
            [p for p in runs_dir.iterdir() if p.is_dir() and ((p / "run.json").is_file() or any(p.glob("round_*.jsonl")))],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for p in candidates:
            found.append((p.name, p, False))
            seen.add(p.name)

    if demo_dir and demo_dir.is_dir():
        for p in sorted(demo_dir.iterdir()):
            if p.is_dir() and p.name not in seen and ((p / "run.json").is_file() or any(p.glob("round_*.jsonl"))):
                found.append((p.name, p, True))
                seen.add(p.name)

    return found


def _dir_fingerprint(run_dir: Path) -> str:
    parts: List[str] = []
    if not run_dir.is_dir():
        return ""
    for p in sorted(run_dir.iterdir()):
        try:
            st = p.stat()
            parts.append(f"{p.name}:{st.st_mtime_ns}:{st.st_size}")
        except OSError:
            continue
    return "|".join(parts)


def create_server(
    runs_dir: Path,
    demo_dir: Optional[Path] = None,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> ThreadingHTTPServer:
    html_path = Path(__file__).resolve().parent / "web" / "index.html"

    class BridgeUIHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            # Keep terminal clean unless debugging
            return

        def _send_json(self, payload: Any, status: int = 200) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or "0")
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                obj = json.loads(raw.decode("utf-8"))
                return obj if isinstance(obj, dict) else {}
            except (UnicodeDecodeError, json.JSONDecodeError):
                return {}

        def _find_run(self, run_id: str) -> Optional[Tuple[Path, bool]]:
            for rid, path, is_demo in _discover_runs(runs_dir, demo_dir):
                if rid == run_id:
                    return path, is_demo
            return None

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            route = parsed.path

            if route in ("/", "/index.html"):
                content = html_path.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
                return

            if route == "/api/runs":
                items = []
                for rid, path, is_demo in _discover_runs(runs_dir, demo_dir):
                    data = load_run(path)
                    items.append(
                        {
                            "run_id": data["run_id"],
                            "title": data["title"],
                            "status": data["status"],
                            "thread_id": data["thread_id"],
                            "rounds_count": len(data["rounds"]),
                            "created_at": data["created_at"],
                            "paused": bool(data["control"].get("paused")),
                            "pending_corrections": sum(
                                1 for c in data["control"].get("corrections", []) if not c.get("consumed")
                            ),
                            "is_demo": is_demo,
                        }
                    )
                self._send_json({"runs": items})
                return

            if route == "/api/stream":
                qs = urllib.parse.parse_qs(parsed.query)
                run_id = (qs.get("run_id") or [""])[0]
                match = self._find_run(run_id)
                if not match:
                    self._send_json({"error": "run not found"}, status=404)
                    return
                run_dir, is_demo = match
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "keep-alive")
                self.end_headers()

                last_fp = None
                try:
                    while True:
                        fp = _dir_fingerprint(run_dir)
                        if fp != last_fp:
                            payload = load_run(run_dir)
                            payload["is_demo"] = is_demo
                            chunk = f"data: {json.dumps(payload, ensure_ascii=False)}\n\n".encode("utf-8")
                            self.wfile.write(chunk)
                            self.wfile.flush()
                            last_fp = fp
                        else:
                            self.wfile.write(b": heartbeat\n\n")
                            self.wfile.flush()
                        time.sleep(0.8)
                except (BrokenPipeError, ConnectionResetError, OSError):
                    return

            if route.startswith("/api/runs/"):
                parts = [urllib.parse.unquote(p) for p in route[len("/api/runs/") :].split("/") if p]
                if not parts:
                    self._send_json({"error": "missing run_id"}, status=400)
                    return
                run_id = parts[0]
                match = self._find_run(run_id)
                if not match:
                    self._send_json({"error": "run not found"}, status=404)
                    return
                run_dir, is_demo = match

                if len(parts) == 1:
                    payload = load_run(run_dir)
                    payload["is_demo"] = is_demo
                    self._send_json(payload)
                    return

                if len(parts) == 2 and parts[1] == "export":
                    md = export_run_markdown(load_run(run_dir)).encode("utf-8")
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "text/markdown; charset=utf-8")
                    self.send_header("Content-Disposition", f'attachment; filename="{run_id}.md"')
                    self.send_header("Content-Length", str(len(md)))
                    self.end_headers()
                    self.wfile.write(md)
                    return

            self._send_json({"error": "not found"}, status=404)

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            route = parsed.path
            if not route.startswith("/api/runs/"):
                self._send_json({"error": "not found"}, status=404)
                return

            parts = [urllib.parse.unquote(p) for p in route[len("/api/runs/") :].split("/") if p]
            if len(parts) != 2:
                self._send_json({"error": "invalid endpoint"}, status=400)
                return

            run_id, action = parts
            match = self._find_run(run_id)
            if not match:
                self._send_json({"error": "run not found"}, status=404)
                return
            run_dir, is_demo = match
            if is_demo:
                self._send_json(
                    {"error": "Demo run is read-only. Start a live run with `agy-codex run` to use live HITL controls."},
                    status=400,
                )
                return

            ctrl = HitlController(run_dir)
            if action == "pause":
                self._send_json({"ok": True, "control": ctrl.set_paused(True)})
                return
            if action == "resume":
                self._send_json({"ok": True, "control": ctrl.set_paused(False)})
                return
            if action == "abort":
                self._send_json({"ok": True, "control": ctrl.set_abort(True)})
                return
            if action == "steer":
                body = self._read_json_body()
                text = str(body.get("text") or "").strip()
                if not text:
                    self._send_json({"error": "text is required"}, status=400)
                    return
                item = ctrl.add_correction(text, author="human-ui")
                self._send_json({"ok": True, "correction": item, "control": ctrl.read()})
                return

            self._send_json({"error": f"unknown action: {action}"}, status=400)

    return ThreadingHTTPServer((host, port), BridgeUIHandler)


def serve_ui(
    runs_dir: Path,
    demo_dir: Optional[Path] = None,
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = False,
) -> None:
    server = create_server(runs_dir=runs_dir, demo_dir=demo_dir, host=host, port=port)
    url = f"http://{host}:{port}"
    print(f"Antigravity × Codex Live Visualizer running at {url}")
    print(f"Runs dir : {runs_dir}")
    if demo_dir:
        print(f"Demo dir : {demo_dir}")
    print("Press Ctrl+C to stop.")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nVisualizer stopped.")
    finally:
        server.server_close()
