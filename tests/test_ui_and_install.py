"""Integration tests for the Live Web Visualizer HTTP API, demo run, and installer."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from agy_codex.events import load_run
from agy_codex.ui_server import create_server
import install as installer


class UiServerAndInstallTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.runs_dir = self.root / "runs"
        self.live_run = self.runs_dir / "live-run"
        self.live_run.mkdir(parents=True)
        (self.live_run / "run.json").write_text(
            json.dumps(
                {
                    "run_id": "live-run",
                    "title": "Live Test Run",
                    "status": "running",
                    "rounds": [{"round": 1, "title": "Round 1"}],
                }
            ),
            encoding="utf-8",
        )
        (self.live_run / "round_1_prompt.txt").write_text("Hello Codex\n", encoding="utf-8")
        (self.live_run / "round_1.jsonl").write_text(
            json.dumps({"type": "item.completed", "item": {"id": "i1", "type": "agent_message", "phase": "final_answer", "text": "Hi Antigravity"}}) + "\n",
            encoding="utf-8",
        )

        self.server = create_server(
            runs_dir=self.runs_dir,
            demo_dir=REPO_ROOT / "examples",
            host="127.0.0.1",
            port=0,
        )
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self._stop_server)

    def _stop_server(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2.0)

    def _request(self, method: str, path: str, body: dict | None = None) -> tuple[int, bytes, str]:
        url = f"http://127.0.0.1:{self.port}{path}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"} if data is not None else {}
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read(), resp.headers.get("Content-Type", "")
        except urllib.error.HTTPError as err:
            return err.code, err.read(), err.headers.get("Content-Type", "")

    def test_index_and_runs_listing_includes_demo_and_live(self) -> None:
        status, html, ctype = self._request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)
        self.assertIn(b"Antigravity", html)

        status, body, _ = self._request("GET", "/api/runs")
        self.assertEqual(status, 200)
        runs = json.loads(body)["runs"]
        ids = {r["run_id"] for r in runs}
        self.assertIn("live-run", ids)
        self.assertIn("demo-mini-wal-kv", ids)

    def test_hitl_pause_resume_steer_and_export(self) -> None:
        status, body, _ = self._request("POST", "/api/runs/live-run/pause")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["control"]["paused"])

        status, body, _ = self._request("POST", "/api/runs/live-run/steer", {"text": "Add edge-case tests"})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["correction"]["text"], "Add edge-case tests")

        status, body, _ = self._request("POST", "/api/runs/live-run/resume")
        self.assertEqual(status, 200)
        self.assertFalse(json.loads(body)["control"]["paused"])

        # Demo run must be read-only for HITL POST mutations
        status, _, _ = self._request("POST", "/api/runs/demo-mini-wal-kv/pause")
        self.assertEqual(status, 400)

        # Export Markdown works for both live and demo runs
        status, md, ctype = self._request("GET", "/api/runs/demo-mini-wal-kv/export")
        self.assertEqual(status, 200)
        self.assertIn("text/markdown", ctype)
        self.assertIn(b"mini_wal_kv", md)

    def test_bundled_demo_loads_all_three_rounds(self) -> None:
        demo = load_run(REPO_ROOT / "examples" / "demo-mini-wal-kv")
        self.assertEqual(len(demo["rounds"]), 3)
        self.assertTrue(all(r["final_answer"] for r in demo["rounds"]))

    def test_installer_installs_skill_and_launcher_in_isolated_dir(self) -> None:
        target_ws = self.root / "sample-project"
        target_ws.mkdir()
        bin_dir = self.root / "bin"
        rc = installer.main([
            "--agent", "all",
            "--workspace", str(target_ws),
            "--bin-dir", str(bin_dir),
            "--skip-doctor",
        ])
        self.assertEqual(rc, 0)
        for rel in (
            ".agents/skills/codex-bridge/SKILL.md",
            ".claude/skills/codex-bridge/SKILL.md",
            ".cursor/skills/codex-bridge/SKILL.md",
        ):
            skill = target_ws / rel
            self.assertTrue(skill.is_file(), f"missing {skill}")
            text = skill.read_text(encoding="utf-8")
            self.assertIn("name: codex-bridge", text)
            self.assertNotIn("$AGY_CODEX_BRIDGE_HOME", text)
        self.assertTrue((bin_dir / "agy-codex").is_file() or (bin_dir / "agy-codex.cmd").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
