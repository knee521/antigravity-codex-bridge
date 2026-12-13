"""Unit and integration tests for bridge, events, discovery, and HITL steering."""

from __future__ import annotations

import json
import os
import stat
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from agy_codex.bridge import build_codex_command, run_round
from agy_codex.events import export_run_markdown, load_run, parse_jsonl_line
from agy_codex.hitl import HitlController


def _make_mock_codex(directory: Path) -> Path:
    """Create a cross-platform mock codex script that emits valid JSONL events."""
    script = directory / "mock_codex.py"
    script.write_text(
        f"""#!{sys.executable}
import json, sys

prompt = sys.stdin.read().strip()
is_resume = "resume" in sys.argv
thread_id = "mock-thread-1234"
if is_resume:
    for arg in sys.argv:
        if arg.startswith("mock-thread-"):
            thread_id = arg

events = [
    {{"type": "thread.started", "thread_id": thread_id}},
    {{"type": "turn.started"}},
    {{"type": "item.completed", "item": {{"id": "item_0", "type": "agent_message", "phase": "commentary", "text": "Inspecting prompt and workspace."}}}},
    {{"type": "item.started", "item": {{"id": "item_1", "type": "command_execution", "command": "python3 --version", "aggregated_output": "", "exit_code": None, "status": "in_progress"}}}},
    {{"type": "item.completed", "item": {{"id": "item_1", "type": "command_execution", "command": "python3 --version", "aggregated_output": "Python 3.11.0\\n", "exit_code": 0, "status": "completed"}}}},
    {{"type": "item.completed", "item": {{"id": "item_2", "type": "file_change", "changes": [{{"path": "/workspace/app.py", "kind": "update"}}]}}}},
    {{"type": "item.completed", "item": {{"id": "item_3", "type": "agent_message", "phase": "final_answer", "text": "ECHO: " + prompt}}}},
    {{"type": "turn.completed", "usage": {{"input_tokens": 120, "cached_input_tokens": 20, "output_tokens": 45, "reasoning_output_tokens": 10}}}},
]
for ev in events:
    print(json.dumps(ev, ensure_ascii=False), flush=True)
""",
        encoding="utf-8",
    )
    script.chmod(script.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return script


class BridgeAndHitlTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.workspace = self.root / "ws"
        self.workspace.mkdir()
        self.runs_dir = self.root / "runs"
        self.mock_codex = _make_mock_codex(self.root)

    def test_build_codex_command_remote_omits_unsupported_flags(self) -> None:
        cmd = build_codex_command(
            codex_bin="/usr/bin/codex",
            workspace=self.workspace,
            thread_id="abc-123",
            remote="unix://",
            sandbox="workspace-write",
            approval_policy="never",
            model=None,
            reasoning_summary="detailed",
            skip_git_check=False,
        )
        self.assertIn("--remote", cmd)
        self.assertIn("unix://", cmd)
        self.assertNotIn("-c", cmd)
        self.assertNotIn("-s", cmd)
        self.assertEqual(cmd[-2:], ["abc-123", "-"])

    def test_multi_round_run_with_hitl_steering_and_export(self) -> None:
        r1 = run_round(
            "Round 1 design prompt",
            run_id="demo-test",
            title="Test Run",
            round_title="Architecture",
            workspace=self.workspace,
            runs_dir=self.runs_dir,
            remote="none",
            codex_bin=str(self.mock_codex),
            stream_output=False,
        )
        self.assertEqual(r1["exit_code"], 0)
        self.assertEqual(r1["round"], 1)
        self.assertEqual(r1["thread_id"], "mock-thread-1234")
        self.assertIn("Round 1 design prompt", r1["final_answer"])

        # Inject a Human-in-the-Loop correction before Round 2
        ctrl = HitlController(self.runs_dir / "demo-test")
        ctrl.add_correction("Use Python standard library only!", author="human-ui")

        r2 = run_round(
            "Round 2 implementation prompt",
            run_id="demo-test",
            round_title="Implementation",
            workspace=self.workspace,
            runs_dir=self.runs_dir,
            remote="none",
            codex_bin=str(self.mock_codex),
            stream_output=False,
        )
        self.assertEqual(r2["exit_code"], 0)
        self.assertEqual(r2["round"], 2)
        self.assertEqual(r2["hitl_injected"], ["Use Python standard library only!"])
        self.assertIn("Use Python standard library only!", r2["final_answer"])
        self.assertEqual(ctrl.pending_corrections(), [])

        loaded = load_run(self.runs_dir / "demo-test")
        self.assertEqual(len(loaded["rounds"]), 2)
        self.assertEqual(len(loaded["rounds"][0]["steps"]), 3)  # commentary + merged cmd + file_change

        md = export_run_markdown(loaded)
        self.assertIn("Human-in-the-Loop Corrections Injected", md)
        self.assertIn("Use Python standard library only!", md)
        self.assertIn("python3 --version", md)

    def test_hitl_pause_and_resume_unblocks_worker(self) -> None:
        run_dir = self.runs_dir / "pause-test"
        run_dir.mkdir(parents=True)
        ctrl = HitlController(run_dir)
        ctrl.set_paused(True)

        unblocked = threading.Event()

        def waiter() -> None:
            ctrl.wait_if_paused(poll_interval=0.05)
            unblocked.set()

        t = threading.Thread(target=waiter, daemon=True)
        t.start()
        time.sleep(0.15)
        self.assertFalse(unblocked.is_set())
        ctrl.set_paused(False)
        t.join(timeout=2.0)
        self.assertTrue(unblocked.is_set())

    def test_parse_jsonl_line_handles_malformed_text(self) -> None:
        ev = parse_jsonl_line("not-json-at-all")
        self.assertEqual(ev, {"kind": "raw_line", "text": "not-json-at-all"})

    def test_cli_run_command_end_to_end_with_skip_git_flag(self) -> None:
        from agy_codex.cli import main as cli_main

        rc = cli_main([
            "run",
            "--run-id", "cli-smoke",
            "--workspace", str(self.workspace),
            "--runs-dir", str(self.runs_dir),
            "--remote", "none",
            "--codex-bin", str(self.mock_codex),
            "--skip-git-repo-check",
            "--quiet",
            "CLI smoke prompt",
        ])
        self.assertEqual(rc, 0)
        loaded = load_run(self.runs_dir / "cli-smoke")
        self.assertEqual(len(loaded["rounds"]), 1)
        self.assertIn("CLI smoke prompt", loaded["rounds"][0]["final_answer"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
