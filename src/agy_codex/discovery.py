"""Cross-platform discovery for Codex CLI, desktop daemon, sessions, and Antigravity."""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class CodexSessionInfo:
    id: str
    thread_name: str
    updated_at: str


@dataclass
class DoctorReport:
    os_name: str
    python_version: str
    codex_path: Optional[str]
    codex_version: Optional[str]
    codex_logged_in: bool
    codex_login_detail: str
    codex_daemon_running: bool
    codex_daemon_pid: Optional[int]
    antigravity_detected: bool
    antigravity_detail: str
    skill_installed: bool
    skill_path: str
    recent_sessions: List[Dict[str, str]]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def codex_home() -> Path:
    env_home = os.environ.get("CODEX_HOME")
    if env_home:
        return Path(env_home).expanduser()
    return Path.home() / ".codex"


def antigravity_skill_dir(scope: str = "global", workspace: Optional[Path] = None) -> Path:
    if scope == "workspace":
        root = workspace or Path.cwd()
        return root / ".agents" / "skills" / "codex-bridge"
    return Path.home() / ".gemini" / "config" / "skills" / "codex-bridge"


def find_codex_binary(explicit: Optional[str] = None) -> Optional[str]:
    """Locate the `codex` CLI binary across macOS, Linux, and Windows."""
    if explicit:
        p = Path(explicit).expanduser()
        if p.is_file() and os.access(str(p), os.X_OK):
            return str(p)
        found = shutil.which(explicit)
        if found:
            return found

    env_override = os.environ.get("AGY_CODEX_BIN") or os.environ.get("CODEX_CLI_PATH")
    if env_override:
        p = Path(env_override).expanduser()
        if p.is_file() and os.access(str(p), os.X_OK):
            return str(p)

    in_path = shutil.which("codex")
    if in_path:
        return in_path

    home = Path.home()
    candidates: List[Path] = [
        home / ".local" / "bin" / "codex",
        Path("/opt/homebrew/bin/codex"),
        Path("/usr/local/bin/codex"),
        home / ".npm-global" / "bin" / "codex",
        home / ".volta" / "bin" / "codex",
        home / ".bun" / "bin" / "codex",
        home / ".asdf" / "shims" / "codex",
        Path("/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"),
    ]
    if os.name == "nt":
        appdata = os.environ.get("APPDATA")
        local_appdata = os.environ.get("LOCALAPPDATA")
        if appdata:
            candidates.append(Path(appdata) / "npm" / "codex.cmd")
            candidates.append(Path(appdata) / "npm" / "codex.exe")
        if local_appdata:
            candidates.append(Path(local_appdata) / "Programs" / "codex" / "codex.exe")

    for nvm_root in (home / ".nvm" / "versions" / "node", home / ".fnm" / "node-versions"):
        if nvm_root.is_dir():
            for child in sorted(nvm_root.iterdir(), reverse=True):
                for rel in ("bin/codex", "installation/bin/codex"):
                    candidates.append(child / rel)

    for candidate in candidates:
        try:
            if candidate.is_file() and (os.name == "nt" or os.access(str(candidate), os.X_OK)):
                return str(candidate)
        except OSError:
            continue
    return None


def _run_quick(cmd: List[str], timeout: float = 8.0) -> Optional[subprocess.CompletedProcess]:
    try:
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None


def get_codex_version(codex_bin: str) -> Optional[str]:
    proc = _run_quick([codex_bin, "--version"])
    if proc and proc.returncode == 0:
        return (proc.stdout or proc.stderr).strip()
    return None


def check_codex_login(codex_bin: str) -> tuple[bool, str]:
    proc = _run_quick([codex_bin, "login", "status"])
    if not proc:
        return False, "Failed to invoke `codex login status`"
    output = (proc.stdout + "\n" + proc.stderr).strip()
    if proc.returncode == 0 and ("logged in" in output.lower() or "chatgpt" in output.lower() or "api key" in output.lower()):
        return True, output
    return False, output or f"Exit code {proc.returncode}"


def check_codex_daemon() -> tuple[bool, Optional[int]]:
    """Detect whether the local Codex desktop app-server daemon is running."""
    pid_file = codex_home() / "app-server-daemon" / "daemon.pid"
    if not pid_file.is_file():
        return False, None
    try:
        data = json.loads(pid_file.read_text(encoding="utf-8"))
        pid = data.get("pid")
        if not isinstance(pid, int) or pid <= 0:
            return False, None
        os.kill(pid, 0)
        return True, pid
    except (OSError, ValueError, TypeError):
        return False, None


def list_codex_sessions(limit: int = 10) -> List[CodexSessionInfo]:
    """Read recent Codex CLI sessions from `$CODEX_HOME/session_index.jsonl`."""
    index_path = codex_home() / "session_index.jsonl"
    if not index_path.is_file():
        return []
    sessions: List[CodexSessionInfo] = []
    try:
        for line in index_path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            sid = item.get("id")
            if isinstance(sid, str) and sid:
                sessions.append(
                    CodexSessionInfo(
                        id=sid,
                        thread_name=str(item.get("thread_name") or ""),
                        updated_at=str(item.get("updated_at") or ""),
                    )
                )
    except OSError:
        return []
    sessions.reverse()
    return sessions[:limit]


def detect_antigravity() -> tuple[bool, str]:
    home = Path.home()
    checks = [
        Path("/Applications/Antigravity.app"),
        home / "Applications" / "Antigravity.app",
        home / ".gemini" / "antigravity",
        home / "Library" / "Application Support" / "Antigravity",
        home / ".config" / "Antigravity",
    ]
    if shutil.which("agy"):
        return True, f"Found CLI: {shutil.which('agy')}"
    for path in checks:
        if path.exists():
            return True, f"Found: {path}"
    return False, "Not detected locally (download from https://antigravity.google)"


def run_doctor(explicit_codex: Optional[str] = None) -> DoctorReport:
    codex_bin = find_codex_binary(explicit_codex)
    codex_ver = get_codex_version(codex_bin) if codex_bin else None
    if codex_bin:
        logged_in, login_detail = check_codex_login(codex_bin)
    else:
        logged_in, login_detail = False, "Codex CLI not found"

    daemon_running, daemon_pid = check_codex_daemon()
    agy_ok, agy_detail = detect_antigravity()
    skill_dir = antigravity_skill_dir("global")
    skill_ok = (skill_dir / "SKILL.md").is_file()
    sessions = [asdict(s) for s in list_codex_sessions(limit=5)]

    return DoctorReport(
        os_name=f"{platform.system()} {platform.release()} ({platform.machine()})",
        python_version=platform.python_version(),
        codex_path=codex_bin,
        codex_version=codex_ver,
        codex_logged_in=logged_in,
        codex_login_detail=login_detail,
        codex_daemon_running=daemon_running,
        codex_daemon_pid=daemon_pid,
        antigravity_detected=agy_ok,
        antigravity_detail=agy_detail,
        skill_installed=skill_ok,
        skill_path=str(skill_dir / "SKILL.md"),
        recent_sessions=sessions,
    )
