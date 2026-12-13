"""Normalize Codex CLI `--json` JSONL events and export readable Markdown transcripts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional


def parse_jsonl_line(line: str) -> Optional[Dict[str, Any]]:
    text = line.strip()
    if not text:
        return None
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        return {"kind": "raw_line", "text": text}
    return normalize_event(obj)


def normalize_event(ev: Dict[str, Any]) -> Dict[str, Any]:
    """Convert raw Codex CLI JSONL events into a stable, UI-friendly schema."""
    ev_type = ev.get("type", "")

    if ev_type == "thread.started":
        return {"kind": "thread_started", "thread_id": ev.get("thread_id", "")}

    if ev_type == "turn.started":
        return {"kind": "turn_started"}

    if ev_type == "turn.completed":
        return {"kind": "turn_completed", "usage": ev.get("usage") or {}}

    if ev_type == "error":
        return {"kind": "warning", "message": ev.get("message", "")}

    if ev_type in ("item.started", "item.completed"):
        item = ev.get("item") or {}
        item_type = item.get("type", "")
        status = "in_progress" if ev_type == "item.started" else item.get("status", "completed")

        if item_type == "agent_message":
            phase = item.get("phase") or "commentary"
            return {
                "kind": "final_answer" if phase == "final_answer" else "commentary",
                "id": item.get("id", ""),
                "phase": phase,
                "text": item.get("text", ""),
                "status": status,
            }

        if item_type == "reasoning":
            return {
                "kind": "reasoning",
                "id": item.get("id", ""),
                "text": item.get("text", ""),
                "status": status,
            }

        if item_type == "command_execution":
            return {
                "kind": "command",
                "id": item.get("id", ""),
                "command": item.get("command", ""),
                "output": item.get("aggregated_output", ""),
                "exit_code": item.get("exit_code"),
                "status": status,
            }

        if item_type == "file_change":
            return {
                "kind": "file_change",
                "id": item.get("id", ""),
                "changes": item.get("changes") or [],
                "status": status,
            }

        if item_type == "error":
            return {
                "kind": "warning",
                "id": item.get("id", ""),
                "message": item.get("message", ""),
                "status": status,
            }

        return {"kind": "other", "raw_type": item_type, "item": item, "status": status}

    return {"kind": "other", "raw_type": ev_type, "raw": ev}


def parse_round_jsonl(jsonl_path: Path) -> Dict[str, Any]:
    """Parse an entire round JSONL file into structured timeline steps."""
    thread_id: Optional[str] = None
    steps: List[Dict[str, Any]] = []
    final_answer: str = ""
    usage: Dict[str, Any] = {}
    warnings: List[str] = []

    if not jsonl_path.is_file():
        return {
            "thread_id": None,
            "steps": [],
            "final_answer": "",
            "usage": {},
            "warnings": [],
        }

    # Merge item.started with subsequent item.completed by item id for clean timeline rendering
    index_by_id: Dict[str, int] = {}

    for raw_line in jsonl_path.read_text(encoding="utf-8", errors="replace").splitlines():
        ev = parse_jsonl_line(raw_line)
        if not ev:
            continue
        kind = ev["kind"]
        if kind == "thread_started":
            thread_id = ev.get("thread_id") or thread_id
        elif kind == "turn_completed":
            usage = ev.get("usage") or {}
        elif kind == "warning":
            msg = ev.get("message", "")
            if msg:
                warnings.append(msg)
        elif kind == "final_answer":
            if ev.get("status") != "in_progress":
                final_answer = ev.get("text", "")
        elif kind in ("commentary", "reasoning", "command", "file_change"):
            item_id = ev.get("id", "")
            if item_id and item_id in index_by_id:
                steps[index_by_id[item_id]] = ev
            else:
                if item_id:
                    index_by_id[item_id] = len(steps)
                steps.append(ev)

    return {
        "thread_id": thread_id,
        "steps": steps,
        "final_answer": final_answer,
        "usage": usage,
        "warnings": warnings,
    }


def load_run(run_dir: Path) -> Dict[str, Any]:
    """Load run metadata, HITL state, and every round's prompt + parsed events."""
    meta_path = run_dir / "run.json"
    meta: Dict[str, Any] = {}
    if meta_path.is_file():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            meta = {}

    control_path = run_dir / "control.json"
    control: Dict[str, Any] = {"paused": False, "abort": False, "corrections": []}
    if control_path.is_file():
        try:
            loaded = json.loads(control_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                control.update(loaded)
        except json.JSONDecodeError:
            pass

    rounds: List[Dict[str, Any]] = []
    round_entries = meta.get("rounds") or []
    if not round_entries:
        # Discover round_*.jsonl automatically
        for jf in sorted(run_dir.glob("round_*.jsonl")):
            num_str = jf.stem.replace("round_", "")
            if num_str.isdigit():
                round_entries.append({"round": int(num_str), "title": f"Round {num_str}"})

    for entry in sorted(round_entries, key=lambda r: int(r.get("round", 0))):
        rnum = int(entry.get("round", 0))
        prompt_path = run_dir / f"round_{rnum}_prompt.txt"
        jsonl_path = run_dir / f"round_{rnum}.jsonl"
        prompt_text = prompt_path.read_text(encoding="utf-8", errors="replace") if prompt_path.is_file() else ""
        parsed = parse_round_jsonl(jsonl_path)
        rounds.append(
            {
                "round": rnum,
                "title": entry.get("title") or f"Round {rnum}",
                "role": entry.get("role") or "antigravity -> codex",
                "started_at": entry.get("started_at"),
                "finished_at": entry.get("finished_at"),
                "exit_code": entry.get("exit_code"),
                "hitl_injected": entry.get("hitl_injected") or [],
                "prompt": prompt_text,
                "steps": parsed["steps"],
                "final_answer": parsed["final_answer"],
                "usage": parsed["usage"],
                "warnings": parsed["warnings"],
            }
        )

    return {
        "run_id": meta.get("run_id") or run_dir.name,
        "title": meta.get("title") or run_dir.name,
        "workspace": meta.get("workspace") or "",
        "thread_id": meta.get("thread_id") or "",
        "remote": meta.get("remote") or "",
        "created_at": meta.get("created_at") or "",
        "status": meta.get("status") or "idle",
        "control": control,
        "rounds": rounds,
    }


def export_run_markdown(run_data: Dict[str, Any]) -> str:
    """Render a full run into a clean, shareable GitHub-Flavored Markdown transcript."""
    lines: List[str] = []
    lines.append(f"# {run_data.get('title', run_data.get('run_id'))}\n")
    lines.append(f"- **Run ID**: `{run_data.get('run_id')}`")
    if run_data.get("thread_id"):
        lines.append(f"- **Codex Thread ID**: `{run_data.get('thread_id')}`")
    if run_data.get("workspace"):
        lines.append(f"- **Workspace**: `{run_data.get('workspace')}`")
    if run_data.get("remote"):
        lines.append(f"- **Transport**: `{run_data.get('remote')}`")
    lines.append("")

    for rd in run_data.get("rounds", []):
        rtitle = str(rd.get("title") or "").strip()
        heading = rtitle if rtitle.lower().startswith(f"round {rd['round']}") else f"Round {rd['round']}: {rtitle}"
        lines.append(f"---\n\n## {heading}\n")
        if rd.get("hitl_injected"):
            lines.append("> **Human-in-the-Loop Corrections Injected:**")
            for c in rd["hitl_injected"]:
                lines.append(f"> - {c}")
            lines.append("")

        lines.append("### Antigravity Prompt\n")
        lines.append("```markdown\n" + rd.get("prompt", "").strip() + "\n```\n")

        lines.append("### Codex Thinking & Execution Trace\n")
        if not rd.get("steps"):
            lines.append("_No intermediate steps captured._\n")
        for idx, step in enumerate(rd.get("steps", []), 1):
            kind = step.get("kind")
            if kind in ("commentary", "reasoning"):
                label = "Reasoning" if kind == "reasoning" else "Commentary"
                lines.append(f"{idx}. **{label}**: {step.get('text', '').strip()}")
            elif kind == "command":
                rc = step.get("exit_code")
                cmd = step.get("command", "").strip().splitlines()[0]
                lines.append(f"{idx}. **Command** (`exit={rc}`): `{cmd}`")
                output = (step.get("output") or "").strip()
                if output:
                    snippet = output if len(output) <= 400 else output[:400] + "\n... (truncated)"
                    lines.append("   ```text\n   " + snippet.replace("\n", "\n   ") + "\n   ```")
            elif kind == "file_change":
                names = ", ".join(
                    f"`{Path(c.get('path', '')).name}` ({c.get('kind', 'update')})"
                    for c in step.get("changes", [])
                )
                lines.append(f"{idx}. **File Changes**: {names}")
        lines.append("")

        lines.append("### Codex Reply\n")
        lines.append((rd.get("final_answer") or "_No final answer yet._").strip() + "\n")

        usage = rd.get("usage") or {}
        if usage:
            lines.append(
                f"> **Tokens**: input=`{usage.get('input_tokens', 0)}` "
                f"(cached=`{usage.get('cached_input_tokens', 0)}`), "
                f"output=`{usage.get('output_tokens', 0)}`, "
                f"reasoning=`{usage.get('reasoning_output_tokens', 0)}`\n"
            )

    return "\n".join(lines)
