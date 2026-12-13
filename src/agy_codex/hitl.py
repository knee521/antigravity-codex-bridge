"""Human-in-the-Loop (HITL) control plane for pausing, aborting, and steering runs."""

from __future__ import annotations

import json
import os
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _atomic_write_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".ctrl-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


class HitlController:
    """File-backed Human-in-the-Loop state shared between CLI, Antigravity, and Web UI."""

    def __init__(self, run_dir: Path):
        self.run_dir = run_dir
        self.control_path = run_dir / "control.json"

    def read(self) -> Dict[str, Any]:
        default: Dict[str, Any] = {
            "paused": False,
            "abort": False,
            "corrections": [],
            "updated_at": _utc_now(),
        }
        if not self.control_path.is_file():
            return default
        try:
            data = json.loads(self.control_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                default.update(data)
        except (OSError, json.JSONDecodeError):
            pass
        return default

    def write(self, state: Dict[str, Any]) -> Dict[str, Any]:
        state["updated_at"] = _utc_now()
        _atomic_write_json(self.control_path, state)
        return state

    def set_paused(self, paused: bool) -> Dict[str, Any]:
        state = self.read()
        state["paused"] = bool(paused)
        return self.write(state)

    def set_abort(self, abort: bool) -> Dict[str, Any]:
        state = self.read()
        state["abort"] = bool(abort)
        return self.write(state)

    def add_correction(self, text: str, author: str = "human") -> Dict[str, Any]:
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("Correction text must be non-empty")
        state = self.read()
        item = {
            "id": uuid.uuid4().hex[:8],
            "author": author,
            "text": cleaned,
            "created_at": _utc_now(),
            "consumed": False,
        }
        state.setdefault("corrections", []).append(item)
        self.write(state)
        return item

    def pending_corrections(self) -> List[Dict[str, Any]]:
        return [c for c in self.read().get("corrections", []) if not c.get("consumed")]

    def consume_corrections(self) -> List[str]:
        """Atomically mark all pending human corrections as consumed and return their texts."""
        state = self.read()
        texts: List[str] = []
        changed = False
        for item in state.get("corrections", []):
            if not item.get("consumed"):
                item["consumed"] = True
                item["consumed_at"] = _utc_now()
                texts.append(str(item.get("text", "")))
                changed = True
        if changed:
            self.write(state)
        return texts

    def wait_if_paused(
        self,
        poll_interval: float = 0.5,
        on_wait: Optional[Callable[[], None]] = None,
    ) -> None:
        """Block while paused until resumed or aborted by the human."""
        notified = False
        while True:
            state = self.read()
            if state.get("abort"):
                raise RuntimeError("Run aborted by human operator via HITL control plane.")
            if not state.get("paused"):
                return
            if not notified and on_wait:
                on_wait()
                notified = True
            time.sleep(poll_interval)
