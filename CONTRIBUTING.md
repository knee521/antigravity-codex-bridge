# Contributing to `antigravity-codex-bridge`

Thank you for considering contributing! Pull requests, bug reports, platform fixes, and UI improvements are all warmly welcome.

## Development Setup

```bash
git clone https://github.com/knee521/antigravity-codex-bridge.git
cd antigravity-codex-bridge
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Design Principles

1. **Zero external Python dependencies**: Everything under `src/agy_codex/` must run on stock Python 3.9+ standard library so anyone can clone and run immediately on any machine.
2. **Cross-platform by default**: Support macOS, Linux, and Windows (native + WSL). Never hardcode user home paths.
3. **Human-in-the-Loop first**: Every new orchestration feature must stay transparent, inspectable, and interruptible by the human operator.

## Submitting Changes

1. Fork the repository and create a feature branch.
2. Add or update unit tests in `tests/` using mocked Codex CLI processes so CI stays deterministic.
3. Run `PYTHONPATH=src python3 -m unittest discover -s tests -v` and verify all tests pass.
4. Open a pull request describing the motivation and verification steps.
