---
name: codex-bridge
description: >-
  Human-in-the-Loop dual-agent bridge and live thinking/execution visualizer
  connecting your primary coding agent (Claude Code, Cursor, GitHub Copilot,
  Windsurf, or Google Antigravity) as Architect & Auditor with OpenAI Codex CLI
  as Implementer & TDD Fixer. Use when the user asks to delegate coding to
  Codex CLI, run independent adversarial audits across two models, attach to a
  desktop Codex CLI session, or monitor and steer agent execution live.
---

# Dual-Agent Human-in-the-Loop Bridge (`codex-bridge`)

Compatible with **Claude Code**, **Cursor**, **GitHub Copilot**, **Windsurf**, **Google Antigravity**, and any agent supporting the `SKILL.md` standard.

## Core Architecture & Roles

- **Primary Agent (You — Claude / Cursor / Copilot / Antigravity)**:
  Architect, specification writer, independent code auditor, adversarial tester,
  and final verifier.
- **Secondary Agent (OpenAI Codex CLI)**:
  Code implementer, unit test author, debugger, and TDD fixer.
- **Human Operator (Human-in-the-Loop)**:
  Watches every prompt, Codex thinking step, shell command, exit code, and file
  edit live at `http://127.0.0.1:8765`, and can pause or inject steering
  corrections between rounds.

## Standard 4-Step Workflow

### Step 1: Preflight Check (`doctor`)

Run the cross-platform preflight check before starting:

```bash
PYTHONPATH="$AGY_CODEX_BRIDGE_HOME/src" python3 -m agy_codex doctor
```

- If `Codex CLI` is missing, guide the user to install it (`npm install -g @openai/codex` or `brew install --cask codex`).
- If `Codex Login` fails, ask the user to run `codex login` in their terminal.
- If `Desktop Daemon` is running and the user wants to watch inside their open desktop Codex CLI window, list recent sessions:

```bash
PYTHONPATH="$AGY_CODEX_BRIDGE_HOME/src" python3 -m agy_codex sessions --limit 5
```

### Step 2: Launch the Live HITL Visualizer

Start the zero-dependency SSE web dashboard in the background:

```bash
python3 "$AGY_CODEX_BRIDGE_HOME/scripts/start_ui.py" --port 8765
```

Tell the user to open `http://127.0.0.1:8765` to watch live thinking, commands,
and use **Pause Next Round** / **Inject Correction** at any time.

### Step 3: Multi-Round Dual-Agent Loop

Always pass a consistent `--run-id` across rounds so all rounds appear in one
unified timeline and share one atomic `control.json` HITL queue.

1. **Round 1 — Architecture & Edge-Case Alignment (Read-Only)**
   Ask Codex to inspect the workspace and propose an architecture + edge cases
   without editing files yet.
2. **Round 2 — Implementation & Self-Tests**
   Review Codex's design, lock down missing edge cases, and delegate coding +
   unit tests to Codex:

```bash
# Standalone sandboxed mode (works on any macOS/Linux/WSL machine):
PYTHONPATH="$AGY_CODEX_BRIDGE_HOME/src" python3 -m agy_codex run \
  --run-id my-feature \
  --title "Feature Implementation" \
  --round-title "Round 2: Implementation & Tests" \
  --workspace /path/to/workspace \
  --sandbox workspace-write \
  --prompt-file round2_prompt.txt

# Or attach directly to an open Desktop Codex CLI session:
PYTHONPATH="$AGY_CODEX_BRIDGE_HOME/src" python3 -m agy_codex run \
  --run-id my-feature \
  --workspace /path/to/workspace \
  --remote unix:// \
  --thread-id <SESSION_UUID> \
  --prompt-file round2_prompt.txt
```

3. **Round 3 — Independent Audit, Adversarial Testing & Iteration**
   - Independently read Codex's code and write adversarial / fuzz tests (never
     rely solely on Codex's own tests).
   - Send exact file paths, line numbers, and failing reproductions back to
     Codex via `agy_codex run --run-id my-feature` (automatically resumes the
     same `thread_id` and consumes any pending Human-in-the-Loop corrections!).
   - After each round finishes, summarize the round's prompts, Codex thinking,
     executed commands, and outputs immediately in chat.

### Step 4: Final Verification & Transcript Export

Re-run both test suites, then export a clean Markdown transcript:

```bash
PYTHONPATH="$AGY_CODEX_BRIDGE_HOME/src" python3 -m agy_codex export my-feature -o transcript.md
```
