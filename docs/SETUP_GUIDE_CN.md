# 跨设备从零到跑通：完整安装与排错手册

本手册面向 **macOS / Linux / Windows (WSL)** 任意一台全新设备，覆盖从安装 Codex CLI 与 Antigravity 桌面版、登录验证、打通双 Agent 交互，到启动实时可视化看板和人在环路（HITL）纠偏的完整步骤。

---

## 1. 环境前置要求

- **Python 3.9 及以上**（`python3 --version`），无需安装任何第三方 pip 包。
- **Node.js 18+**（仅用于 `npm install -g @openai/codex` 方式安装 Codex CLI；如使用 Homebrew 或 ChatGPT 桌面版内置 CLI 则不需要）。
- **Git**（用于克隆仓库与 Codex 工作区识别）。

---

## 2. 安装并登录 Codex CLI

### macOS
```bash
# 方式 1：Homebrew（推荐）
brew install --cask codex

# 方式 2：npm
npm install -g @openai/codex
```
> 如果你已安装 ChatGPT 桌面端，Codex CLI 通常会自动软链到 `~/.local/bin/codex`。`agy-codex` 会自动扫描该路径，即使 `~/.local/bin` 尚未加入 `PATH` 也能找到它。

### Linux / Windows WSL (Ubuntu / Debian)
```bash
# 确认 Node.js >= 18
node -v
npm install -g @openai/codex
```

### 登录与验证
```bash
codex login
codex login status
```
看到 `Logged in using ChatGPT`（或已配置有效 `OPENAI_API_KEY`）即表示认证成功。

---

## 3. 安装并登录 Antigravity 桌面版

1. 访问 [https://antigravity.google](https://antigravity.google) 下载对应系统的 **Antigravity Desktop** 安装包（官方入门文档：[https://antigravity.google/docs/getting-started](https://antigravity.google/docs/getting-started)）。
2. 安装后启动 Antigravity 桌面版，使用 Google 账号登录。
3. 打开 **Settings（设置）**：
   - **Tool Execution Policy**：建议选择 `proceed-in-sandbox` 或 `request-review`，以便 Antigravity 运行 `agy-codex` 桥接命令。
   - **Skills & Customizations**：安装完本项目后，这里会自动识别 `codex-bridge` 技能。

---

## 4. 一键安装与体检

```bash
git clone https://github.com/knee521/antigravity-codex-bridge.git
cd antigravity-codex-bridge
python3 scripts/install.py
```

安装完成后，运行 `doctor` 确认全部绿色通过：

```bash
PYTHONPATH=src python3 -m agy_codex doctor
```

如果你只想在**单个项目**内启用 Skill（而不是全局 `~/.gemini/config/skills/`）：

```bash
python3 scripts/install.py --workspace /path/to/your/project
```

---

## 5. 两种运行模式说明

### 模式 A：独立沙箱模式（所有设备通用，默认）
适用于任何 macOS / Linux / WSL 设备，即使没有手动打开桌面 Codex CLI 窗口也能直接跑通：

```bash
agy-codex run \
  --run-id demo-task \
  --workspace /path/to/your/repo \
  --sandbox workspace-write \
  "请检查仓库结构并制定实现方案"
```

### 模式 B：直连桌面 Codex CLI 实时会话（`--remote unix://`）
当你在桌面终端手动打开了 `codex`（启动了本地 `app-server` 守护进程）并希望在桌面终端窗口同步看到每一轮交互时：

1. 查看当前桌面会话 UUID：
   ```bash
   agy-codex sessions --limit 5
   ```
2. 传入 `--remote unix:// --thread-id <UUID>`：
   ```bash
   agy-codex run \
     --run-id desktop-live \
     --workspace /path/to/your/repo \
     --remote unix:// \
     --thread-id <UUID> \
     "请按第 1 轮方案实现功能并跑单元测试"
   ```

> **注意**：`codex exec resume --remote unix://` 的配置（如审批策略）由本地守护进程服务端管理，因此 `agy-codex` 在使用 `--remote` 时会自动省略不被远程模式接受的局部 `-c` 覆盖参数，避免报错。

---

## 6. 常见问题排查（Troubleshooting）

| 问题现象 | 原因 | 解决方法 |
| :--- | :--- | :--- |
| `codex not found` | `~/.local/bin` 或 npm 全局目录未加入 `PATH` | 运行 `agy-codex doctor` 查看探测路径，或设置 `export AGY_CODEX_BIN=/path/to/codex` |
| `codex exec` 提示非 Git 仓库报错 | 目标目录尚未 `git init` | 在目标目录执行 `git init`，或在 `agy-codex run` 中加上 `--skip-git-repo-check` |
| 浏览器看板打不开或端口被占用 | 默认 `8765` 端口已被占用 | 指定其他端口：`agy-codex ui --port 8899 --open` |
| `--remote unix://` 报审批拒绝 | 桌面守护进程会话开启了强制人工审批 | 在桌面 Codex CLI 窗口确认权限设置，或切换为独立模式 `--remote none --sandbox workspace-write` |
| Antigravity 未加载 `codex-bridge` 技能 | 刚安装完技能需刷新或检查路径 | 确认 `~/.gemini/config/skills/codex-bridge/SKILL.md` 存在，并新开一个 Antigravity 对话 |
