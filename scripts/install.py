#!/usr/bin/env python3
"""Cross-platform multi-agent installer for `codex-bridge`.

Installs:
1. The universal `codex-bridge` Skill into Antigravity, Claude Code, and Cursor
   skill directories (configurable via `--agent` and `--workspace`).
2. A lightweight `agy-codex` CLI launcher into `~/.local/bin/agy-codex`.
3. Runs `agy_codex doctor` to verify Codex CLI, login status, and setup.
"""

from __future__ import annotations

import argparse
import os
import shutil
import stat
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
SKILL_SOURCE = REPO_ROOT / ".agents" / "skills" / "codex-bridge" / "SKILL.md"


def install_skill(target_dir: Path, repo_root: Path) -> Path:
    target_dir.mkdir(parents=True, exist_ok=True)
    content = SKILL_SOURCE.read_text(encoding="utf-8")
    header_note = (
        f"\n> Installed from `{repo_root}`. If `agy-codex` is not on `PATH`, run:\n"
        f"> `PYTHONPATH=\"{repo_root / 'src'}\" python3 -m agy_codex <command>`\n"
    )
    rendered = content.replace("$AGY_CODEX_BRIDGE_HOME", str(repo_root))
    rendered = rendered.replace("## Core Architecture & Roles", header_note + "\n## Core Architecture & Roles", 1)
    dest = target_dir / "SKILL.md"
    dest.write_text(rendered, encoding="utf-8")
    return dest


def install_launcher(bin_dir: Path, repo_root: Path) -> Path:
    bin_dir.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        launcher = bin_dir / "agy-codex.cmd"
        launcher.write_text(
            f'@echo off\r\nset "PYTHONPATH={repo_root / "src"};%PYTHONPATH%"\r\n'
            f'"{sys.executable}" -m agy_codex %*\r\n',
            encoding="utf-8",
        )
        return launcher

    launcher = bin_dir / "agy-codex"
    launcher.write_text(
        "#!/usr/bin/env sh\n"
        f'export PYTHONPATH="{repo_root / "src"}${{PYTHONPATH:+:$PYTHONPATH}}"\n'
        f'exec "{sys.executable}" -m agy_codex "$@"\n',
        encoding="utf-8",
    )
    mode = launcher.stat().st_mode
    launcher.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return launcher


def resolve_skill_targets(agent: str, workspace: str | None) -> list[Path]:
    home = Path.home()
    if workspace:
        ws = Path(workspace).expanduser().resolve()
        mapping = {
            "antigravity": [ws / ".agents" / "skills" / "codex-bridge"],
            "claude": [ws / ".claude" / "skills" / "codex-bridge"],
            "cursor": [ws / ".cursor" / "skills" / "codex-bridge"],
            "all": [
                ws / ".agents" / "skills" / "codex-bridge",
                ws / ".claude" / "skills" / "codex-bridge",
                ws / ".cursor" / "skills" / "codex-bridge",
            ],
        }
        return mapping[agent]

    mapping = {
        "antigravity": [home / ".gemini" / "config" / "skills" / "codex-bridge"],
        "claude": [home / ".claude" / "skills" / "codex-bridge"],
        "cursor": [home / ".cursor" / "skills" / "codex-bridge"],
        "all": [
            home / ".gemini" / "config" / "skills" / "codex-bridge",
            home / ".claude" / "skills" / "codex-bridge",
            home / ".cursor" / "skills" / "codex-bridge",
        ],
    }
    return mapping[agent]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install Antigravity × Codex CLI Bridge")
    parser.add_argument(
        "--agent",
        choices=["all", "antigravity", "claude", "cursor"],
        default="all",
        help="Target agent skill directory (default: all)",
    )
    parser.add_argument("--workspace", help="Install skill into a specific workspace instead of user home")
    parser.add_argument("--bin-dir", default=str(Path.home() / ".local" / "bin"), help="Directory for agy-codex launcher")
    parser.add_argument("--no-bin", action="store_true", help="Skip installing agy-codex launcher")
    parser.add_argument("--skip-doctor", action="store_true", help="Skip running doctor after install")
    args = parser.parse_args(argv)

    for skill_dir in resolve_skill_targets(args.agent, args.workspace):
        skill_path = install_skill(skill_dir, REPO_ROOT)
        print(f"[OK] Installed skill -> {skill_path}")

    if not args.no_bin:
        launcher = install_launcher(Path(args.bin_dir).expanduser().resolve(), REPO_ROOT)
        print(f"[OK] Installed CLI launcher -> {launcher}")
        if shutil.which("agy-codex") is None:
            print(f"[TIP] Add {launcher.parent} to your PATH to run `agy-codex` directly.")

    if not args.skip_doctor:
        print()
        sys.path.insert(0, str(SRC_DIR))
        from agy_codex.cli import main as cli_main

        return cli_main(["doctor"])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
