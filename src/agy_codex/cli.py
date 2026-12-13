"""Command-line entry point for Antigravity × Codex CLI Bridge."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import List, Optional

from . import __version__
from .bridge import default_runs_dir, format_event_ansi, run_round
from .discovery import list_codex_sessions, run_doctor
from .events import export_run_markdown, load_run, parse_jsonl_line
from .hitl import HitlController


def _cmd_doctor(args: argparse.Namespace) -> int:
    report = run_doctor(explicit_codex=args.codex_bin)
    if args.json:
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
        return 0 if (report.codex_path and report.codex_logged_in) else 1

    ok = "\033[32mPASS\033[0m"
    warn = "\033[33mWARN\033[0m"
    fail = "\033[31mFAIL\033[0m"

    print(f"Antigravity × Codex Bridge Doctor (v{__version__})")
    print("=" * 56)
    print(f"OS / Python       : {report.os_name} | Python {report.python_version}")
    print(f"Codex CLI         : {ok if report.codex_path else fail}  {report.codex_path or 'Not found'} ({report.codex_version or 'n/a'})")
    print(f"Codex Login       : {ok if report.codex_logged_in else fail}  {report.codex_login_detail}")
    daemon_txt = f"PID {report.codex_daemon_pid} (supports --remote unix://)" if report.codex_daemon_running else "Not running (standalone `codex exec` works fine)"
    print(f"Desktop Daemon    : {ok if report.codex_daemon_running else warn}  {daemon_txt}")
    print(f"Antigravity App   : {ok if report.antigravity_detected else warn}  {report.antigravity_detail}")
    print(f"Antigravity Skill : {ok if report.skill_installed else warn}  {report.skill_path}")
    if report.recent_sessions:
        print("\nRecent Desktop Codex Sessions:")
        for s in report.recent_sessions[:5]:
            print(f"  - {s['id']}  {s['thread_name'][:48]}  ({s['updated_at']})")
    if not report.codex_path:
        print("\nNext Step -> Install Codex CLI:  npm install -g @openai/codex   (or brew install --cask codex)")
    elif not report.codex_logged_in:
        print("\nNext Step -> Sign in to Codex:   codex login")
    elif not report.skill_installed:
        print("\nNext Step -> Install Antigravity Skill:  python3 scripts/install.py")
    return 0 if (report.codex_path and report.codex_logged_in) else 1


def _cmd_sessions(args: argparse.Namespace) -> int:
    sessions = list_codex_sessions(limit=args.limit)
    if args.json:
        print(json.dumps([s.__dict__ for s in sessions], ensure_ascii=False, indent=2))
        return 0
    if not sessions:
        print("No Codex CLI sessions found in $CODEX_HOME/session_index.jsonl.")
        return 0
    for s in sessions:
        print(f"{s.id}  |  {s.updated_at}  |  {s.thread_name}")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    if args.prompt_file:
        prompt = Path(args.prompt_file).read_text(encoding="utf-8")
    elif args.prompt == "-":
        prompt = sys.stdin.read()
    else:
        prompt = args.prompt

    result = run_round(
        prompt,
        run_id=args.run_id,
        title=args.title,
        round_title=args.round_title,
        workspace=Path(args.workspace) if args.workspace else None,
        runs_dir=Path(args.runs_dir) if args.runs_dir else None,
        thread_id=args.thread_id,
        remote=args.remote,
        sandbox=args.sandbox,
        approval_policy=args.approval_policy,
        model=args.model,
        codex_bin=args.codex_bin,
        skip_git_check=args.skip_git_repo_check,
        stream_output=not args.quiet,
    )
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(
            f"\n[done] run_id={result['run_id']} round={result['round']} "
            f"thread_id={result['thread_id']} exit={result['exit_code']}"
        )
    return 0 if result["exit_code"] == 0 else int(result["exit_code"] or 1)


def _resolve_run_dir(run_id: str, runs_dir: Optional[str]) -> Path:
    root = Path(runs_dir).expanduser().resolve() if runs_dir else default_runs_dir()
    candidate = root / run_id
    if candidate.is_dir():
        return candidate
    raise FileNotFoundError(f"Run directory not found: {candidate}")


def _cmd_steer(args: argparse.Namespace) -> int:
    run_dir = _resolve_run_dir(args.run_id, args.runs_dir)
    ctrl = HitlController(run_dir)
    item = ctrl.add_correction(args.message, author="human-cli")
    print(f"[HITL] Queued correction #{item['id']} for {args.run_id}: {item['text']}")
    return 0


def _cmd_pause(args: argparse.Namespace) -> int:
    run_dir = _resolve_run_dir(args.run_id, args.runs_dir)
    HitlController(run_dir).set_paused(True)
    print(f"[HITL] Paused run '{args.run_id}' before next round.")
    return 0


def _cmd_resume_hitl(args: argparse.Namespace) -> int:
    run_dir = _resolve_run_dir(args.run_id, args.runs_dir)
    HitlController(run_dir).set_paused(False)
    print(f"[HITL] Resumed run '{args.run_id}'.")
    return 0


def _cmd_export(args: argparse.Namespace) -> int:
    run_dir = _resolve_run_dir(args.run_id, args.runs_dir)
    md = export_run_markdown(load_run(run_dir))
    if args.output:
        Path(args.output).write_text(md, encoding="utf-8")
        print(f"Exported transcript to {args.output}")
    else:
        print(md)
    return 0


def _cmd_watch(args: argparse.Namespace) -> int:
    run_dir = _resolve_run_dir(args.run_id, args.runs_dir)
    print(f"Watching live Codex events in {run_dir} (Ctrl+C to stop)...")
    seen_lines: dict[Path, int] = {}
    try:
        while True:
            for jf in sorted(run_dir.glob("round_*.jsonl")):
                lines = jf.read_text(encoding="utf-8", errors="replace").splitlines()
                prev = seen_lines.get(jf, 0)
                if len(lines) > prev:
                    if prev == 0:
                        print(f"\n=== {jf.stem} ===")
                    for line in lines[prev:]:
                        ev = parse_jsonl_line(line)
                        if ev:
                            rendered = format_event_ansi(ev)
                            if rendered:
                                print(rendered, flush=True)
                    seen_lines[jf] = len(lines)
            if args.once:
                break
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    return 0


def _cmd_ui(args: argparse.Namespace) -> int:
    from .ui_server import serve_ui

    runs_dir = Path(args.runs_dir).expanduser().resolve() if args.runs_dir else default_runs_dir()
    demo_dir = Path(__file__).resolve().parents[2] / "examples"
    serve_ui(
        runs_dir=runs_dir,
        demo_dir=demo_dir if (args.demo or demo_dir.is_dir()) else None,
        host=args.host,
        port=args.port,
        open_browser=args.open,
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agy-codex",
        description="Antigravity × Codex CLI Human-in-the-Loop Bridge & Live Visualizer",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="Check Codex CLI, login, desktop daemon, and Antigravity skill")
    p_doc.add_argument("--codex-bin", help="Explicit path to codex executable")
    p_doc.add_argument("--json", action="store_true", help="Output JSON")
    p_doc.set_defaults(func=_cmd_doctor)

    p_sess = sub.add_parser("sessions", help="List recent desktop Codex CLI sessions")
    p_sess.add_argument("--limit", type=int, default=10)
    p_sess.add_argument("--json", action="store_true")
    p_sess.set_defaults(func=_cmd_sessions)

    p_run = sub.add_parser("run", help="Run a round with Codex CLI, stream events, and honor HITL controls")
    p_run.add_argument("prompt", nargs="?", default="-", help="Prompt text or '-' to read from stdin")
    p_run.add_argument("--prompt-file", help="Read prompt from file")
    p_run.add_argument("--run-id", help="Run ID to create or continue")
    p_run.add_argument("--title", help="Human-readable run title")
    p_run.add_argument("--round-title", help="Label for this round")
    p_run.add_argument("--workspace", help="Target workspace directory for Codex")
    p_run.add_argument("--runs-dir", help="Directory storing run logs")
    p_run.add_argument("--thread-id", help="Resume an existing Codex thread/session UUID")
    p_run.add_argument("--remote", default="auto", help="Remote daemon URI (e.g. 'unix://', 'none', or 'auto')")
    p_run.add_argument("--sandbox", default="workspace-write", choices=["read-only", "workspace-write", "danger-full-access"])
    p_run.add_argument("--approval-policy", default="never")
    p_run.add_argument("--model", help="Override Codex model")
    p_run.add_argument("--codex-bin", help="Explicit codex executable path")
    p_run.add_argument("--skip-git-repo-check", action="store_true")
    p_run.add_argument("--quiet", action="store_true")
    p_run.add_argument("--json", action="store_true")
    p_run.set_defaults(func=_cmd_run)

    p_watch = sub.add_parser("watch", help="Tail live Codex thinking and command execution in terminal")
    p_watch.add_argument("run_id")
    p_watch.add_argument("--runs-dir")
    p_watch.add_argument("--once", action="store_true", help="Print existing events and exit")
    p_watch.set_defaults(func=_cmd_watch)

    p_steer = sub.add_parser("steer", help="Inject a Human-in-the-Loop correction into the next round")
    p_steer.add_argument("run_id")
    p_steer.add_argument("message")
    p_steer.add_argument("--runs-dir")
    p_steer.set_defaults(func=_cmd_steer)

    p_pause = sub.add_parser("pause", help="Pause a run before its next round")
    p_pause.add_argument("run_id")
    p_pause.add_argument("--runs-dir")
    p_pause.set_defaults(func=_cmd_pause)

    p_res = sub.add_parser("resume-hitl", help="Resume a paused run")
    p_res.add_argument("run_id")
    p_res.add_argument("--runs-dir")
    p_res.set_defaults(func=_cmd_resume_hitl)

    p_exp = sub.add_parser("export", help="Export a run into a Markdown transcript")
    p_exp.add_argument("run_id")
    p_exp.add_argument("-o", "--output", help="Write Markdown to file")
    p_exp.add_argument("--runs-dir")
    p_exp.set_defaults(func=_cmd_export)

    p_ui = sub.add_parser("ui", help="Launch the zero-dependency Live Web Visualizer & HITL Dashboard")
    p_ui.add_argument("--host", default="127.0.0.1")
    p_ui.add_argument("--port", type=int, default=8765)
    p_ui.add_argument("--runs-dir")
    p_ui.add_argument("--demo", action="store_true", help="Include bundled real 3-round demo run")
    p_ui.add_argument("--open", action="store_true", help="Open browser automatically")
    p_ui.set_defaults(func=_cmd_ui)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
