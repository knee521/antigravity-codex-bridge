"""Allow `python3 -m agy_codex ...` execution."""

from __future__ import annotations

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
