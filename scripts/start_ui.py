#!/usr/bin/env python3
"""1-command launcher for the Live HITL Visualizer & Dashboard."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agy_codex.cli import main as cli_main


if __name__ == "__main__":
    extra = sys.argv[1:] or ["--demo", "--open"]
    raise SystemExit(cli_main(["ui", *extra]))
