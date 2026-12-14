<p align="center">
  <img src="assets/banner.svg" alt="antigravity-codex-bridge" width="100%" />
</p>

<p align="center">
  <strong>Human-in-the-Loop Dual-Agent Bridge, Live Thinking Visualizer &amp; Antigravity Skill for Google Antigravity × OpenAI Codex CLI</strong>
</p>

<p align="center">
  <a href="README_CN.md"><strong>简体中文</strong></a> ·
  <a href="#-zero-to-hero-setup-any-machine">Setup Guide</a> ·
  <a href="#-live-visualizer--human-in-the-loop">Live Visualizer</a> ·
  <a href="#-real-world-proof-3-round-audit-case-study">Case Study</a> ·
  <a href="docs/SETUP_GUIDE_CN.md">保姆级跨设备指南</a>
</p>

<p align="center">
  <a href="https://github.com/knee521/antigravity-codex-bridge/actions/workflows/ci.yml"><img src="https://github.com/knee521/antigravity-codex-bridge/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/Dependencies-Zero-34d399" alt="Zero Dependencies" />
  <img src="https://img.shields.io/badge/OS-macOS%20%7C%20Linux%20%7C%20WSL-6366f1" alt="Cross Platform" />
  <img src="https://img.shields.io/badge/HITL-Live%20Pause%20%26%20Steer-fbbf24" alt="HITL" />
  <img src="https://img.shields.io/badge/Agents-Antigravity%20%7C%20Claude%20Code%20%7C%20Cursor-a78bfa" alt="Multi-Agent" />
  <img src="https://img.shields.io/badge/License-MIT-blue" alt="MIT License" />
</p>

---

## ✨ Why `antigravity-codex-bridge`?

Running a single coding agent often suffers from **confirmation bias** (the model writes code and writes tests that confirm its own blind spots). Running two agents blindly in the background turns them into an **opaque black box** you cannot steer when they drift.

**`antigravity-codex-bridge`** solves both problems with **zero external dependencies**:

| Mode | Blind Spots Caught? | Live Visibility of Thinking & Commands? | Human Can Steer Mid-Flight? |
| :--- | :---: | :---: | :---: |
| Single Agent | ❌ Same model writes & grades its own work | ⚠️ Partial | ✅ Manual chat |
| Blind Multi-Agent Script | ✅ Two models cross-check | ❌ Opaque logs after finishing | ❌ Wait until it fails |
| **`antigravity-codex-bridge`** | **✅ Architect/Auditor (Antigravity) + Implementer (Codex)** | **✅ Real-time SSE Web UI + Desktop Codex CLI Sync** | **✅ 1-click Pause & Live Correction Injection** |

### Core Capabilities

- **🧭 Dual-Agent Division of Labor**: Antigravity acts as Architect, Spec Locker, Code Auditor, and Adversarial Fuzz Tester; Codex CLI acts as Implementer, Unit-Test Author, and TDD Fixer.
- **📡 Real-Time Visualization (Browser + Desktop CLI)**:
  - **Built-in Web Dashboard (`http://127.0.0.1:8765`)**: Streams Antigravity prompts, Codex thinking/commentary, every shell command (`exit_code` + collapsible stdout), file changes, replies, and token stats live via Server-Sent Events (SSE).
  - **Live Desktop Codex CLI Sync (`--remote unix://`)**: Optionally attaches straight onto your open desktop Codex CLI session so you watch Codex stream natively in your terminal too.
- **🧑‍✈️ True Human-in-the-Loop (HITL)**: Click **Pause Next Round** or submit an **Inject Correction** right in the browser (or CLI `agy-codex steer`) at any moment. Your steering instruction is atomically persisted to `control.json` and automatically prepended with highest priority before the next round starts.
- **🔌 Universal Multi-Agent Skill**: Ships with a standard `SKILL.md` and 1-command installer (`python3 scripts/install.py`) compatible with **Google Antigravity**, **Claude Code**, **Cursor**, **GitHub Copilot**, and **Windsurf**, plus `python3 scripts/start_ui.py` for 1-click live dashboard launch.
- **🪶 Zero Dependencies, Works Anywhere**: Pure Python 3.9+ standard library. No `pip install` hell, no Node server build step.

---

## 📸 Live Visualizer Preview

> Real screenshots captured from `python3 -m agy_codex ui --demo` (`http://127.0.0.1:8765`).

### 1. Full Collaboration Overview (Stats · Prompts · Codex Thinking · Commands · HITL Bar)
<p align="center">
  <img src="assets/dashboard-overview.png" alt="Live Visualizer Overview" width="100%" />
</p>

### 2. Live Codex Thinking, File Changes & TDD Execution (`EXIT 1` → Fix → `EXIT 0`)
<p align="center">
  <img src="assets/dashboard-tdd-trace.png" alt="Live Codex TDD Trace and Expanded Command Output" width="100%" />
</p>

<details>
<summary><strong>3. Click to view Round 3 Independent Audit + Human-in-the-Loop Injected Correction Banner</strong></summary>
<p align="center">
  <img src="assets/dashboard-hitl-audit.png" alt="HITL Injected Correction and Audit Report" width="100%" />
</p>
</details>

---

## 🏗️ Architecture

```mermaid
flowchart LR
    H["🧑‍✈️ Human Operator<br/>Live Web UI (SSE) + Desktop Codex CLI"]
    A["🧭 Antigravity<br/>Architect · Auditor · Adversarial Tester"]
    B["⚙️ agy-codex Bridge<br/>JSONL Streamer · control.json HITL"]
    C["🤖 Codex CLI<br/>Implementer · Runner · TDD Fixer"]

    A -->|"1. Design Spec / Audit Findings"| B
    H -->|"Pause / Inject Correction (HITL)"| B
    B -->|"2. Prompt + Human Steering<br/>(exec / --remote unix://)"| C
    C -->|"3. Live JSONL Stream<br/>(Thinking, Commands, File Diffs, Reply)"| B
    B -->|"4. Real-Time SSE Dashboard"| H
    B -->|"5. Full Output for Independent Audit"| A
```

---

## 🚀 Zero-to-Hero Setup (Any Machine)

Follow these 5 steps on **macOS, Linux, or Windows (WSL)** to go from a fresh machine to a live Human-in-the-Loop Antigravity × Codex workflow.

### Step 1: Install Codex CLI

Choose the option for your OS:

```bash
# Option A — npm (macOS / Linux / Windows / WSL, requires Node.js 18+)
npm install -g @openai/codex

# Option B — macOS Homebrew
brew install --cask codex

# Option C — macOS ChatGPT Desktop App
# If you already installed ChatGPT Desktop, Codex CLI is often bundled at:
# ~/.local/bin/codex -> /Applications/ChatGPT.app/Contents/Resources/codex-cli/...
```

Verify installation:

```bash
codex --version
```

### Step 2: Sign In to Codex CLI

```bash
# Interactive sign-in with your ChatGPT account (recommended)
codex login

# Verify login status
codex login status
# Expected output: Logged in using ChatGPT
```

*(Alternatively, set `OPENAI_API_KEY` if you prefer API-key authentication.)*

### Step 3: Install & Sign In to Antigravity Desktop

1. Download **Google Antigravity Desktop** from the official website: [https://antigravity.google](https://antigravity.google) (see [Getting Started Docs](https://antigravity.google/docs/getting-started)).
2. Launch **Antigravity Desktop** and sign in with your Google account.
3. *(Recommended)* In **Settings**, confirm terminal execution policy allows running project commands (e.g. `proceed-in-sandbox` or `request-review`).

### Step 4: Clone & Install `antigravity-codex-bridge` (1 Command)

```bash
git clone https://github.com/knee521/antigravity-codex-bridge.git
cd antigravity-codex-bridge
python3 scripts/install.py
```

What `install.py` automatically does:
1. Installs the Antigravity Skill into `~/.gemini/config/skills/codex-bridge/SKILL.md` (globally discovered by Antigravity across all projects).
2. Creates an `agy-codex` launcher in `~/.local/bin/agy-codex`.
3. Runs `agy-codex doctor` to verify **Codex CLI**, **Codex Login**, **Desktop Daemon**, **Antigravity**, and **Skill installation**.

### Step 5: Preview the Live Visualizer Immediately (Demo Included!)

Try the built-in real 3-round collaboration trace right now — no API tokens needed:

```bash
PYTHONPATH=src python3 -m agy_codex ui --demo --open
```

Open **[http://127.0.0.1:8765](http://127.0.0.1:8765)** to inspect every Antigravity prompt, Codex thinking commentary, executed shell command (with exit codes & stdout), file change, HITL banner, and token usage!

---

## 🎮 Live Visualizer & Human-in-the-Loop

### Option 1: Let Antigravity Orchestrate Everything Automatically

Once installed, open any project in **Antigravity Desktop** and say:

> *"Use `codex-bridge` to build `<your feature>` with Codex CLI. Start the live visualizer at `http://127.0.0.1:8765` so I can monitor thinking/commands in real time and intervene if needed."*

### Option 2: Attach Directly to Your Open Desktop Codex CLI Window

If you already opened `codex` in your desktop terminal, you can watch Codex stream **inside both your terminal AND the browser dashboard**:

```bash
# 1. List your active desktop Codex sessions
agy-codex sessions --limit 5

# 2. Launch the Live Web Visualizer
agy-codex ui --port 8765 --open &

# 3. Run a round targeting your live desktop session
agy-codex run \
  --run-id my-task \
  --title "Feature X" \
  --workspace /path/to/your/repo \
  --remote unix:// \
  --thread-id <YOUR_DESKTOP_THREAD_UUID> \
  "Inspect the codebase and propose an architecture before editing any files."
```

### Option 3: Steer or Pause Mid-Flight (Human-in-the-Loop)

At any moment while inspecting a round:
- **In Browser (`http://127.0.0.1:8765`)**: Click **Pause Next Round** or type a correction in the bottom HITL bar and press **Inject Correction**.
- **In Terminal**:
  ```bash
  agy-codex pause my-task
  agy-codex steer my-task "Do not add external dependencies; keep Python 3.9 compatibility."
  agy-codex resume-hitl my-task
  ```
- Export the complete verbatim audit trail at any time:
  ```bash
  agy-codex export my-task -o transcript.md
  ```

---

## 🧪 Real-World Proof: 3-Round Audit Case Study

Included in [`examples/demo-mini-wal-kv/`](examples/demo-mini-wal-kv/) is a real 3-round build of a crash-safe transactional KV store (`mini_wal_kv` — WAL + CRC32 + nested Savepoints + atomic Compaction):

| Round | Who Acted | Outcome |
| :--- | :--- | :--- |
| **Round 1** | Antigravity ↔ Codex | Aligned WAL binary format, crash-recovery boundaries, and locked 5 extra edge-case specs (UTF-8 lone surrogates, Python `bool`-is-`int` trap, I/O circuit breaker). |
| **Round 2** | Codex CLI | Implemented 4 modules + 4 test suites; self-caught a missing `CorruptionError` import; passed **24/24 unit tests**. |
| **Audit** | Antigravity | Read every line of Codex's code and ran an independent adversarial + 500-step randomized differential fuzz suite: **500-step fuzzer passed**, AND caught **5 real edge-case bugs** missed by Codex's own tests (`next_txid` regression on out-of-order IDs, `ClosedError` vs `StorageError` precedence after `close()`, empty savepoint name `""`, missing `in_transaction`, and `__contains__` violating Python container protocol). |
| **Round 3** | Codex CLI → Antigravity | Codex wrote 5 failing regression tests first (TDD), fixed all 5 bugs, updated `README.md`, and final verification passed **29/29 unit tests + 6/6 adversarial & 500-step fuzz tests**! |

---

## 📁 Repository Layout

```text
antigravity-codex-bridge/
├── .agents/skills/codex-bridge/SKILL.md   # Ready-to-use Antigravity Skill
├── src/agy_codex/
│   ├── discovery.py                       # Cross-platform Codex / daemon / Antigravity doctor
│   ├── events.py                          # Codex --json JSONL normalizer & Markdown exporter
│   ├── hitl.py                            # Atomic file-backed Human-in-the-Loop controller
│   ├── bridge.py                          # Multi-round runner (local exec & --remote unix://)
│   ├── ui_server.py                       # Zero-dependency HTTP + SSE Live Visualizer server
│   ├── web/index.html                     # Bilingual Dark-Mode Dashboard with HITL Controls
│   └── cli.py                             # `agy-codex` CLI (`doctor/sessions/run/watch/steer/ui/export`)
├── scripts/
│   ├── install.py                         # Cross-platform 1-command installer
│   └── install.sh                         # POSIX wrapper
├── examples/demo-mini-wal-kv/             # Sanitized real 3-round demo run
├── docs/SETUP_GUIDE_CN.md                 # Detailed Chinese setup & troubleshooting manual
├── tests/                                 # Full mocked unit + HTTP + HITL test suite
└── .github/workflows/ci.yml               # Multi-OS (Ubuntu + macOS) Python 3.9–3.12 CI
```

---

## 🧭 CLI Reference

| Command | Description |
| :--- | :--- |
| `agy-codex doctor` | Check Codex CLI, login status, desktop daemon, Antigravity app, and Skill installation |
| `agy-codex sessions` | List recent Codex CLI threads from `$CODEX_HOME/session_index.jsonl` |
| `agy-codex run ...` | Run one round with Codex CLI, persist prompt + JSONL trace, honor HITL pause/corrections |
| `agy-codex watch <run_id>` | Live ANSI terminal watcher for Codex commentary, commands, and replies |
| `agy-codex ui [--demo] [--open]` | Start the real-time SSE Web Visualizer + Human-in-the-Loop dashboard |
| `agy-codex steer <run_id> "<msg>"` | Queue a live human correction for the next round |
| `agy-codex pause / resume-hitl <run_id>` | Pause or resume execution between rounds |
| `agy-codex export <run_id> -o out.md` | Export a complete Markdown transcript |

---

## 🗺️ Roadmap

- [x] Zero-dependency Python 3.9+ bridge engine & cross-platform `doctor`
- [x] Live SSE Web Visualizer (EN / 中文) with Pause & Live Correction Injection
- [x] Direct Desktop Codex CLI daemon sync (`--remote unix://`)
- [x] Native Antigravity Skill + 1-command installer
- [ ] Optional live diff viewer per file change
- [ ] Multi-worker parallel Codex shard dashboard
- [ ] PyPI release (`pip install antigravity-codex-bridge`)

---

## 🤝 Contributing & License

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md).  
Released under the [MIT License](LICENSE). If this project helped you build safer AI workflows, consider giving it a ⭐!
