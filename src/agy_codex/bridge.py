"""Core bridge engine executing Codex CLI rounds with live streaming and HITL steering."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from .discovery import check_codex_daemon, find_codex_binary
from .events import parse_jsonl_line
from .hitl import HitlController, _atomic_write_json


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def default_runs_dir(base: Optional[Path] = None) -> Path:
    env_dir = os.environ.get("AGY_CODEX_RUNS_DIR")
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    root = (base or Path.cwd()).resolve()
    return root / ".agy-codex" / "runs"


def _load_meta(run_dir: Path) -> Dict[str, Any]:
    meta_path = run_dir / "run.json"
    if meta_path.is_file():
        try:
            return json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    return {}


def _save_meta(run_dir: Path, meta: Dict[str, Any]) -> None:
    _atomic_write_json(run_dir / "run.json", meta)


def build_codex_command(
    codex_bin: str,
    workspace: Path,
    thread_id: Optional[str],
    remote: Optional[str],
    sandbox: str,
    approval_policy: Optional[str],
    model: Optional[str],
    reasoning_summary: Optional[str],
    skip_git_check: bool,
) -> List[str]:
    """Construct a safe, valid `codex exec` or `codex exec resume` command line."""
    cmd: List[str] = [codex_bin, "exec"]
    is_resume = bool(thread_id)
    if is_resume:
        cmd.append("resume")

    if remote:
        # Note: Codex `--remote` only accepts prompt, resume UUID, model, reasoning effort, and output options.
        cmd.extend(["--remote", remote])
        if model:
            cmd.extend(["-m", model])
    else:
        if not is_resume:
            cmd.extend(["-C", str(workspace), "-s", sandbox])
        if approval_policy:
            cmd.extend(["-c", f'approval_policy="{approval_policy}"'])
        if reasoning_summary:
            cmd.extend(["-c", f'model_reasoning_summary="{reasoning_summary}"'])
        if model:
            cmd.extend(["-m", model])
        if skip_git_check:
            cmd.append("--skip-git-repo-check")

    cmd.append("--json")
    if is_resume and thread_id:
        cmd.append(thread_id)
    cmd.append("-")
    return cmd


def format_event_ansi(ev: Dict[str, Any]) -> Optional[str]:
    kind = ev.get("kind")
    if kind == "thread_started":
        return f"\033[90m[thread] {ev.get('thread_id')}\033[0m"
    if kind == "commentary" and ev.get("status") != "in_progress":
        return f"\033[36m[codex thinking]\033[0m {ev.get('text', '').strip()}"
    if kind == "reasoning" and ev.get("status") != "in_progress":
        return f"\033[35m[codex reasoning]\033[0m {ev.get('text', '').strip()}"
    if kind == "command" and ev.get("status") != "in_progress":
        rc = ev.get("exit_code")
        color = "\033[32m" if rc == 0 else "\033[31m"
        first_line = (ev.get("command") or "").strip().splitlines()[0]
        return f"{color}[cmd exit={rc}]\033[0m {first_line}"
    if kind == "file_change":
        names = ", ".join(Path(c.get("path", "")).name for c in ev.get("changes", []))
        return f"\033[33m[files]\033[0m {names}"
    if kind == "final_answer" and ev.get("status") != "in_progress":
        text = ev.get("text", "").strip()
        preview = text if len(text) <= 240 else text[:240] + "..."
        return f"\033[1;32m[codex reply]\033[0m {preview}"
    if kind == "warning":
        return f"\033[33m[notice]\033[0m {ev.get('message', '')}"
    return None


def run_round(
    prompt: str,
    *,
    run_id: Optional[str] = None,
    title: Optional[str] = None,
    round_title: Optional[str] = None,
    workspace: Optional[Path] = None,
    runs_dir: Optional[Path] = None,
    thread_id: Optional[str] = None,
    remote: Optional[str] = "auto",
    sandbox: str = "workspace-write",
    approval_policy: Optional[str] = "never",
    model: Optional[str] = None,
    reasoning_summary: Optional[str] = "detailed",
    codex_bin: Optional[str] = None,
    skip_git_check: bool = False,
    stream_output: bool = True,
    on_event: Optional[Callable[[Dict[str, Any]], None]] = None,
) -> Dict[str, Any]:
    """Execute one Antigravity -> Codex CLI round, persisting full trace and honoring HITL controls."""
    resolved_bin = find_codex_binary(codex_bin)
    if not resolved_bin:
        raise FileNotFoundError(
            "Codex CLI not found. Run `python3 -m agy_codex doctor` for installation instructions."
        )

    ws = (workspace or Path.cwd()).resolve()
    ws.mkdir(parents=True, exist_ok=True)

    runs_root = (runs_dir or default_runs_dir(ws)).resolve()
    rid = run_id or datetime.now().strftime("run-%Y%m%d-%H%M%S")
    run_dir = runs_root / rid
    run_dir.mkdir(parents=True, exist_ok=True)

    meta = _load_meta(run_dir)
    if not meta:
        meta = {
            "run_id": rid,
            "title": title or rid,
            "workspace": str(ws),
            "thread_id": thread_id or "",
            "remote": "",
            "created_at": _utc_now(),
            "status": "running",
            "rounds": [],
        }

    effective_thread = thread_id or meta.get("thread_id") or None

    # Resolve remote transport: only use `--remote unix://` when resuming a daemon-managed thread or explicitly asked.
    effective_remote: Optional[str]
    if remote == "auto":
        daemon_ok, _ = check_codex_daemon()
        effective_remote = "unix://" if (daemon_ok and effective_thread and meta.get("remote") == "unix://") else None
    elif remote in ("none", "", None):
        effective_remote = None
    else:
        effective_remote = remote

    hitl = HitlController(run_dir)
    hitl.wait_if_paused(
        on_wait=lambda: print(
            f"[HITL] Run '{rid}' is paused. Resume from the Web UI or `agy-codex resume-hitl {rid}`.",
            file=sys.stderr,
            flush=True,
        )
    )
    injected = hitl.consume_corrections()
    effective_prompt = prompt.strip()
    if injected:
        header = "\n".join(f"- {item}" for item in injected)
        effective_prompt = (
            "[Human-in-the-Loop Steering / 人工实时纠偏指令 — 请优先遵循以下要求]\n"
            f"{header}\n\n---\n\n{effective_prompt}"
        )

    round_num = len(meta.get("rounds", [])) + 1
    prompt_path = run_dir / f"round_{round_num}_prompt.txt"
    jsonl_path = run_dir / f"round_{round_num}.jsonl"
    stderr_path = run_dir / f"round_{round_num}.stderr.log"

    prompt_path.write_text(effective_prompt + "\n", encoding="utf-8")

    round_entry: Dict[str, Any] = {
        "round": round_num,
        "title": round_title or f"Round {round_num}",
        "started_at": _utc_now(),
        "finished_at": None,
        "exit_code": None,
        "hitl_injected": injected,
    }
    meta.setdefault("rounds", []).append(round_entry)
    meta["status"] = "running"
    meta["remote"] = effective_remote or "local"
    _save_meta(run_dir, meta)

    cmd = build_codex_command(
        codex_bin=resolved_bin,
        workspace=ws,
        thread_id=effective_thread,
        remote=effective_remote,
        sandbox=sandbox,
        approval_policy=approval_policy,
        model=model,
        reasoning_summary=reasoning_summary,
        skip_git_check=skip_git_check,
    )

    discovered_thread = effective_thread
    final_answer = ""
    usage: Dict[str, Any] = {}

    with jsonl_path.open("w", encoding="utf-8") as jout, stderr_path.open("w", encoding="utf-8") as serr:
        with subprocess.Popen(
            cmd,
            cwd=str(ws),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=serr,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        ) as proc:
            assert proc.stdin is not None and proc.stdout is not None
            proc.stdin.write(effective_prompt + "\n")
            proc.stdin.close()

            for raw_line in proc.stdout:
                jout.write(raw_line)
                jout.flush()
                ev = parse_jsonl_line(raw_line)
                if not ev:
                    continue
                if ev.get("kind") == "thread_started" and ev.get("thread_id"):
                    discovered_thread = ev["thread_id"]
                    meta["thread_id"] = discovered_thread
                    _save_meta(run_dir, meta)
                elif ev.get("kind") == "final_answer" and ev.get("status") != "in_progress":
                    final_answer = ev.get("text", "")
                elif ev.get("kind") == "turn_completed":
                    usage = ev.get("usage") or {}

                if on_event:
                    on_event(ev)
                if stream_output:
                    formatted = format_event_ansi(ev)
                    if formatted:
                        print(formatted, flush=True)

            exit_code = proc.wait()

    round_entry["finished_at"] = _utc_now()
    round_entry["exit_code"] = exit_code
    meta["status"] = "completed" if exit_code == 0 else "failed"
    if discovered_thread:
        meta["thread_id"] = discovered_thread
    _save_meta(run_dir, meta)

    return {
        "run_id": rid,
        "run_dir": str(run_dir),
        "round": round_num,
        "thread_id": discovered_thread,
        "exit_code": exit_code,
        "hitl_injected": injected,
        "final_answer": final_answer,
        "usage": usage,
        "jsonl_path": str(jsonl_path),
        "stderr_path": str(stderr_path),
    }
