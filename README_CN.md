<p align="center">
  <img src="assets/banner.svg" alt="antigravity-codex-bridge" width="100%" />
</p>

<p align="center">
  <strong>Google Antigravity × OpenAI Codex CLI 双 Agent 人在环路（Human-in-the-Loop）实时协作桥接器与思考过程可视化面板</strong>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="#-零基础跨设备完整安装指南">从零安装到跑通</a> ·
  <a href="#-实时可视化与人在环路纠偏">实时可视化与纠偏</a> ·
  <a href="#-真实案例实证3-轮协作抓出-5-个隐藏-bug">真实案例</a> ·
  <a href="docs/SETUP_GUIDE_CN.md">详细排错手册</a>
</p>

<p align="center">
  <a href="https://github.com/knee521/antigravity-codex-bridge/actions/workflows/ci.yml"><img src="https://github.com/knee521/antigravity-codex-bridge/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/第三方依赖-零依赖-34d399" alt="零依赖" />
  <img src="https://img.shields.io/badge/支持平台-macOS%20%7C%20Linux%20%7C%20WSL-6366f1" alt="跨平台" />
  <img src="https://img.shields.io/badge/HITL-实时暂停与人工纠偏-fbbf24" alt="HITL" />
  <img src="https://img.shields.io/badge/兼容平台-Antigravity%20%7C%20Claude%20Code%20%7C%20Cursor-a78bfa" alt="多平台兼容" />
  <img src="https://img.shields.io/badge/License-Proprietary-red" alt="Commercial Proprietary License" />
</p>

---

## ✨ 为什么需要 `antigravity-codex-bridge`？

单 Agent 写代码常常“自己写代码、自己写测试、自己夸自己通过”，容易陷入**盲区与确认偏误**；而把两个 Agent 丢在后台盲跑，又会变成一个**黑盒**——一旦方向跑偏，你只能等它改完一堆烂代码才能发现。

**`antigravity-codex-bridge`** 用 **零外部依赖** 的方式同时解决这两个痛点：

| 协作模式 | 能否抓出隐藏边界 Bug？ | 思考与命令执行是否全程透明？ | 人类能否随时介入纠偏？ |
| :--- | :---: | :---: | :---: |
| 单一 Agent | ❌ 自己写代码自己验收，易漏盲区 | ⚠️ 局部可见 | ✅ 手动对话 |
| 后台黑盒多 Agent | ✅ 双模型交叉检验 | ❌ 跑完才看到最终结果 | ❌ 跑偏后只能返工 |
| **`antigravity-codex-bridge`** | **✅ Antigravity（架构/审计/模糊测试）+ Codex（编码/单测/修复）** | **✅ 浏览器 SSE 实时看板 + 桌面 Codex CLI 同步直播** | **✅ 一键暂停 + 实时注入纠偏指令（HITL）** |

### 核心特性

- **🧭 双 Agent 优势互补**：Antigravity 负责架构设计、边界锁定、独立源码审计与对抗性模糊测试；Codex CLI 负责落盘编码、单元测试、TDD 复现与修复。
- **📡 全过程实时可视化（浏览器看板 + 桌面终端双同步）**：
  - **内置 Web 实时看板（`http://127.0.0.1:8765`）**：通过 Server-Sent Events（SSE）实时流式展示每一轮 Antigravity 发出的提示词、Codex 的思考说明（`commentary` / `reasoning`）、执行的每一条 Shell 命令（含退出码和可折叠输出）、文件变更清单、最终回复与 Token 消耗。
  - **直连桌面 Codex CLI（`--remote unix://`）**：支持直接挂载到你桌面上已经打开的 Codex CLI 会话，让你在桌面终端里也能同步围观实时输出。
- **🧑‍✈️ 真正的人在环路（Human-in-the-Loop）**：发现方向不对时，随时在 Web 看板点击 **暂停下一轮** 或输入 **人工纠偏指令**（或终端运行 `agy-codex steer`），系统会原子写入 `control.json`，并在下一轮发出前自动把你的人工指令以最高优先级注入交互流程。
- **🔌 通用多端 Skill 支持**：内置标准 `SKILL.md` 与一键安装脚本（`python3 scripts/install.py`），自动适配 **Google Antigravity**、**Claude Code**、**Cursor**、**GitHub Copilot** 等主流 Agent，并附带 `python3 scripts/start_ui.py` 一键启动实时看板。
- **🪶 零第三方依赖、任意设备可跑通**：纯 Python 3.9+ 标准库实现，不依赖 Docker、不依赖 npm 构建前端，Clone 下来 1 分钟跑通。

---

## 📸 实时可视化看板实拍

> 以下为 `python3 -m agy_codex ui --demo`（`http://127.0.0.1:8765`）运行时的真实界面截图：

### 1. 全局协作视图（轮次/命令/文件/Token 统计 · 提示词 · Codex 思考 · 命令与 HITL 纠偏栏）
<p align="center">
  <img src="assets/dashboard-overview.png" alt="实时可视化看板总览" width="100%" />
</p>

### 2. Codex 实时思考、文件变更与 TDD 执行轨迹（`EXIT 1` 复现 → 修复 → `EXIT 0` 展开输出）
<p align="center">
  <img src="assets/dashboard-tdd-trace.png" alt="Codex 思考与命令执行轨迹" width="100%" />
</p>

<details>
<summary><strong>3. 点击展开：第 3 轮独立审计报告 + 人工实时纠偏指令（HITL 已注入）横幅</strong></summary>
<p align="center">
  <img src="assets/dashboard-hitl-audit.png" alt="人工纠偏与独立审计界面" width="100%" />
</p>
</details>

---

## 🏗️ 系统架构

```mermaid
flowchart LR
    H["🧑‍✈️ 人类开发者（人在环路）<br/>Web 实时看板（SSE）+ 桌面 Codex CLI"]
    A["🧭 Antigravity（反重力）<br/>架构设计 · 源码审计 · 对抗测试"]
    B["⚙️ agy-codex 桥接引擎<br/>JSONL 实时解析 · control.json 纠偏队列"]
    C["🤖 Codex CLI<br/>代码实现 · 单元测试 · TDD 修复"]

    A -->|"1. 架构规格 / 独立审计缺陷"| B
    H -->|"随时暂停 / 注入人工纠偏（HITL）"| B
    B -->|"2. 提示词 + 人工纠偏<br/>(codex exec / --remote unix://)"| C
    C -->|"3. 实时 JSONL 事件流<br/>(思考 / 命令 / 文件变更 / 回复)"| B
    B -->|"4. 浏览器实时可视化推送"| H
    B -->|"5. 返回结果供独立审计验收"| A
```

---

## 🚀 零基础跨设备完整安装指南

无论你用的是 **macOS、Linux 还是 Windows（WSL）**，按以下 5 步即可在任意一台全新设备上完整跑通：

### 第 1 步：安装 Codex CLI

任选一种适合你系统的方式：

```bash
# 方式 A：通过 npm 全局安装（macOS / Linux / Windows / WSL 通用，需 Node.js 18+）
npm install -g @openai/codex

# 方式 B：macOS 通过 Homebrew 安装
brew install --cask codex

# 方式 C：macOS 已安装 ChatGPT 桌面版
# ChatGPT 桌面版通常自带 codex CLI（位于 ~/.local/bin/codex）
```

验证安装成功：

```bash
codex --version
```

### 第 2 步：登录 Codex CLI

```bash
# 使用 ChatGPT 账号交互式登录（推荐）
codex login

# 检查登录状态
codex login status
# 正常会输出：Logged in using ChatGPT
```

> 如使用 OpenAI API Key，也可配置环境变量 `export OPENAI_API_KEY="sk-..."`。

### 第 3 步：安装并登录 Antigravity（反重力）桌面版

1. 前往官方页面下载 **Google Antigravity 桌面版**：[https://antigravity.google](https://antigravity.google)（安装说明见 [Getting Started](https://antigravity.google/docs/getting-started)）。
2. 启动 **Antigravity 桌面版**，使用 Google 账号完成登录。
3. 在左侧 **Settings（设置）** 中确认终端执行权限允许运行项目命令（推荐 `proceed-in-sandbox` 或 `request-review`）。

### 第 4 步：克隆本项目并一键打通配置

```bash
git clone https://github.com/knee521/antigravity-codex-bridge.git
cd antigravity-codex-bridge
python3 scripts/install.py
```

`install.py` 会自动完成 3 件事：
1. 将 Antigravity 技能安装到全局目录 `~/.gemini/config/skills/codex-bridge/SKILL.md`（对本机所有工作区自动生效）。
2. 在 `~/.local/bin/agy-codex` 创建快捷命令行入口。
3. 自动执行 `agy-codex doctor` 体检，逐项核查 **Codex CLI 路径、Codex 登录状态、桌面守护进程、Antigravity 桌面版与 Skill 安装状态**。

### 第 5 步：立即启动实时可视化看板（自带真实 3 轮演示！）

不需要消耗任何 Token，先直接体验完整的可视化交互全过程：

```bash
PYTHONPATH=src python3 -m agy_codex ui --demo --open
```

浏览器打开 **[http://127.0.0.1:8765](http://127.0.0.1:8765)**，即可看到完整的 3 轮交互时间轴、Codex 思考过程、每条命令的退出码与折叠输出、人工纠偏条以及 Token 统计！

---

## 🎮 实时可视化与人在环路纠偏

### 方式 1：在 Antigravity 桌面版中直接自然语言驱动（推荐）

装好 Skill 后，在 Antigravity 打开任意项目，直接说：

> 「请使用 `codex-bridge` 技能与 Codex CLI 协作实现 `<你的需求>`，并启动 `http://127.0.0.1:8765` 实时可视化看板，方便我全程观看思考和执行过程，必要时我可以随时纠偏。」

### 方式 2：挂载到你桌面上正在运行的 Codex CLI 窗口

如果你已经在桌面终端打开了 `codex`，可以让桥接器直连同一个本地守护进程，**桌面终端和浏览器看板同时直播**：

```bash
# 1. 查看桌面 Codex 最近的会话 UUID
agy-codex sessions --limit 5

# 2. 启动实时可视化看板
agy-codex ui --port 8765 --open &

# 3. 挂载到桌面现有会话执行一轮协作
agy-codex run \
  --run-id my-task \
  --title "核心功能开发" \
  --workspace /path/to/your/project \
  --remote unix:// \
  --thread-id <你的桌面会话UUID> \
  "第 1 轮先只读检查目录并输出架构设计，暂不修改文件。"
```

### 方式 3：发现跑偏时随时介入（Human-in-the-Loop）

- **在浏览器看板（`http://127.0.0.1:8765`）**：
  - 点击右上角 **「暂停下一轮」**：当前轮次结束后自动挂起，等你审阅完再点 **「恢复执行」**。
  - 在底部纠偏栏输入指令（例如：*「不要引入第三方依赖，保持 Python 3.9 兼容」*），点击 **「注入纠偏」**，下一轮会自动作为最高优先级要求注入。
- **在终端命令行**：
  ```bash
  agy-codex pause my-task
  agy-codex steer my-task "改用标准库实现，并补齐边界异常单元测试"
  agy-codex resume-hitl my-task
  ```
- **一键导出全程 Markdown 审计报告**：
  ```bash
  agy-codex export my-task -o transcript.md
  ```

---

## 🧪 真实案例实证：3 轮协作抓出 5 个隐藏 Bug

仓库 [`examples/demo-mini-wal-kv/`](examples/demo-mini-wal-kv/) 内置了一段真实的 3 轮双 Agent 协作记录（零依赖构建支持 WAL 崩溃恢复、CRC32 校验、嵌套 Savepoint 和原子 Compaction 的本地 KV 引擎 `mini_wal_kv`）：

| 轮次 | 执行角色 | 真实过程与结果 |
| :--- | :--- | :--- |
| **第 1 轮** | Antigravity ↔ Codex | 对齐 WAL 二进制帧格式与恢复边界，Antigravity 额外锁定 5 条易踩坑规格（UTF-8 孤立代理码点、Python `bool` 是 `int` 子类陷阱、I/O 熔断等）。 |
| **第 2 轮** | Codex CLI | 完成 4 个核心模块 + 4 份测试文件，自测时自动发现并修复漏导入问题，最终 **24/24 单元测试通过**。 |
| **独立审计** | Antigravity | 通读源码并独立编写对抗测试 + 500 步随机差分模糊测试：500 步模糊测试一次通过，同时**抓出 5 个 Codex 自测未覆盖的真实边界 Bug**（非单调 `txid` 倒退、熔断后 `close()` 异常优先级颠倒、`savepoint("")` 未拦截、缺少 `in_transaction`、`__contains__` 违背容器协议）。 |
| **第 3 轮** | Codex CLI → Antigravity | Codex 采用 TDD 先写 5 组失败回归测试复现问题，再逐一修复并同步更新文档；最终验收 **29/29 单元测试 + 6/6 独立对抗与 500 步模糊测试全部通过**！ |

---

## 🛠️ 常用命令速查

| 命令 | 说明 |
| :--- | :--- |
| `agy-codex doctor` | 一键体检（Codex CLI、登录、桌面守护进程、Antigravity、Skill） |
| `agy-codex sessions` | 列出本地 Codex CLI 历史与活跃会话 UUID |
| `agy-codex run ...` | 执行一轮 Antigravity → Codex 交互，保存全量日志并响应 HITL 纠偏 |
| `agy-codex watch <run_id>` | 终端彩色实时围观 Codex 思考与命令执行 |
| `agy-codex ui [--demo] [--open]` | 启动浏览器实时可视化与人工纠偏看板 |
| `agy-codex steer <run_id> "<内容>"` | 向指定任务队列注入人工纠偏指令 |
| `agy-codex pause / resume-hitl <run_id>` | 暂停或恢复下一轮自动执行 |
| `agy-codex export <run_id> -o out.md` | 导出完整 Markdown 对话与执行报告 |

更多安装细节与常见问题排查，请查看 **[详细跨设备安装与排错手册](docs/SETUP_GUIDE_CN.md)**。

---

## 📜 授权协议

本项目采用 [商业闭源授权协议（Commercial Proprietary License）](LICENSE)。Copyright (c) 2026 knee521. All rights reserved.
