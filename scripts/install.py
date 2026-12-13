#!/usr/bin/env python3
"""Cross-platform installer for Antigravity × Codex CLI Bridge.

Installs:
1. The `codex-bridge` Antigravity Skill into `~/.gemini/config/skills/codex-bridge/`
   (or `--workspace <dir>` -> `<dir>/.agents/skills/codex-bridge/`).
2. A lightweight executable launcher `agy-codex` into `~/.local/bin/agy-codex` (POSIX)
   unless `--no-bin` is specified.
3. Runs `agy_codex doctor` to verify Codex CLI, login status, and Antigravity setup.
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
    # Inject resolved repo root fallback so Antigravity can invoke the bridge even if not pip-installed
    header_note = (
        f"\n> Installed from `{repo_root}`. If `agy-codex` is not on `PATH`, run:\n"
        f"> `PYTHONPATH=\"{repo_root / 'src'}\" python3 -m agy_codex <command>`\n"
    )
    rendered = content.replace("$AGY_CODEX_BRIDGE_HOME", str(repo_root))
    rendered = rendered.replace("## Roles", header_note + "\n## Roles", 1)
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install Antigravity × Codex CLI Bridge")
    parser.add_argument("--workspace", help="Install skill into a specific workspace (.agents/skills/) instead of global ~/.gemini/config/skills/")
    parser.add_argument("--bin-dir", default=str(Path.home() / ".local" / "bin"), help="Directory for agy-codex launcher")
    parser.add_argument("--no-bin", action="store_true", help="Skip installing agy-codex launcher")
    parser.add_argument("--skip-doctor", action="store_true", help="Skip running doctor after install")
    args = parser.parse_args(argv)

    if args.workspace:
        skill_dir = Path(args.workspace).expanduser().resolve() / ".agents" / "skills" / "codex-bridge"
    else:
        skill_dir = Path.home() / ".gemini" / "config" / "skills" / "codex-bridge"

    skill_path = install_skill(skill_dir, REPO_ROOT)
    print(f"[OK] Installed Antigravity skill -> {skill_path}")

    if not args.no_bin:
        launcher = install_launcher(Path(args.bin_dir).expanduser().resolve(), REPO_ROOT)
        print(f"[OK] Installed CLI launcher     -> {launcher}")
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
