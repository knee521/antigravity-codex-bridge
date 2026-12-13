---
name: codex-bridge
description: >-
  Orchestrate Human-in-the-Loop dual-agent collaboration between Google Antigravity
  (architect, reviewer, adversarial tester) and OpenAI Codex CLI (implementer,
  executor) with real-time thinking/command visualization and live human steering.
  Use when the user asks to delegate coding to Codex CLI, visualize the full
  Antigravity-Codex conversation, attach to a desktop Codex CLI session, or run
  a supervised dual-agent review-and-fix workflow.
---

# Antigravity × Codex CLI Human-in-the-Loop Bridge

Use this skill whenever the user wants Antigravity and Codex CLI to collaborate
transparently with real-time visualization and human steering.

## Roles

- **Antigravity (You)**: Architect, specification writer, independent code auditor,
  adversarial tester, and final verifier.
- **Codex CLI**: Code implementer, unit test author, debugger, and refactorer.
- **Human Operator**: Watches thinking, commands, and replies live in the Web UI
  or desktop Codex CLI, and can pause or inject steering corrections at any time.

## Standard Workflow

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

### Step 2: Start the Live Visualizer (Optional / Recommended)

Start the zero-dependency live dashboard in the background so the human can
watch every prompt, Codex thinking step, command execution, file edit, and
inject real-time HITL corrections:

```bash
PYTHONPATH="$AGY_CODEX_BRIDGE_HOME/src" python3 -m agy_codex ui --port 8765
```

Tell the user to open `http://127.0.0.1:8765`.

### Step 3: Multi-Round Collaboration Loop

Always pass a consistent `--run-id` across rounds so all rounds appear in one
unified timeline and share one HITL control plane.

- **Round 1 — Architecture & Edge-Case Alignment (No File Edits)**
  Ask Codex to inspect the workspace and propose an architecture + edge cases
  without editing files yet.
- **Round 2 — Implementation & Self-Tests**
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

- **Round 3 — Independent Audit, Adversarial Testing & Iteration**
  1. Independently read Codex's source files and write an adversarial or
     differential fuzz test suite (do NOT blindly trust Codex's own tests).
  2. Send exact file paths, line numbers, and failing reproductions back to
     Codex via `agy_codex run --run-id my-feature` (which automatically resumes
     the same `thread_id` and consumes any pending Human-in-the-Loop corrections!).
  3. After each round finishes, summarize the round's prompts, Codex thinking,
     executed commands, and outputs immediately in chat so the user has full
     real-time transparency.

### Step 4: Final Verification & Transcript Export

Re-run both Codex's test suite and your independent adversarial tests, then
export a clean Markdown transcript:

```bash
PYTHONPATH="$AGY_CODEX_BRIDGE_HOME/src" python3 -m agy_codex export my-feature -o transcript.md
```
