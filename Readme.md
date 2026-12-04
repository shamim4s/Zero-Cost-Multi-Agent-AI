# Zero-Cost Multi-Agent AI Engineering Pipeline

A fully automated, zero-cost local AI engineering environment and multi-agent pipeline built on Windows. This stack routes requests through **FreeLLMAPI** as a unified local gateway (`http://localhost:3001`), powering **Claude Code CLI**, **Claude Desktop** (via Developer Gateway mode), **ECC (`ecc-universal`)**, community skill packs (`mattpocock/skills`, `obra/superpowers`), an autonomous background task daemon, and **`elder-plinius/G0DM0D3`**—without requiring paid Anthropic API credits or an Anthropic account login.

---

## Architecture Overview

```text
+-------------------------------------------------------------------+
|                   Client & Agent Interfaces                       |
|  - Claude Code CLI (claude)      - Claude Desktop (Gateway Mode)  |
|  - Background Agent Daemon       - G0DM0D3 (OpenAI-Compat UI)     |
+---------------------------------+---------------------------------+
                                  |
                  http://localhost:3001 (or /v1)
                  Auth: UNIFIED_API_KEY (freellmapi-...)
                                  v
+-------------------------------------------------------------------+
|                 FreeLLMAPI Local Gateway (Port 3001)              |
|  - Aggregates free-tier LLM providers                             |
|  - Exposes Anthropic & OpenAI-compatible endpoints                |
|  - Stores configuration & keys in server/data/freeapi.db          |
+-------------------------------------------------------------------+
```

---

## Directory Structure

When installed into your target folder (e.g., `D:\AI-DevTeam` or a custom directory), the environment is organized as follows:

```text
<INSTALL_ROOT>\
├── 1-install-freellmapi.bat          # Step 1: Cleans workspace, installs Git/Node, clones & builds FreeLLMAPI
├── Run-freellmapi.bat                # Step 2 & Daily Launcher: Starts gateway, extracts Unified Key to config.txt
├── 3-install-claude-and-plugins.bat  # Step 3: Installs & configures Claude CLI, Desktop, ECC, Skills & G0DM0D3
├── config.txt                        # Stores INSTALL_ROOT, FREELLM_DIR, and extracted UNIFIED_API_KEY
├── agent-daemon.ps1                  # Autonomous watcher script processing tasks dropped into inbox\
├── inbox\                            # Drop .txt prompt files here for hands-free Claude Code execution
├── freellmapi\                       # FreeLLMAPI local gateway repository & SQLite database
└── G0DM0D3\                          # Cloned elder-plinius/G0DM0D3 repository + freellmapi-gateway.json
```

---

## Prerequisites & Toolchain

The installation scripts automatically check for and install missing dependencies via `winget`, refreshing the active Windows `PATH` (`HKLM` and `HKCU`) immediately so no terminal restarts are required:

* **Windows 10 / 11** (Command Prompt or PowerShell)
* **Git for Windows** (`Git.Git`)
* **Node.js LTS** (`OpenJS.NodeJS.LTS`) — includes built-in `node:sqlite` (`DatabaseSync`) for zero-dependency key extraction
* **Windows Native Build Fixes** (handled automatically by Step 1):
  * `@rolldown/binding-win32-x64-msvc` for Vite/Rolldown bundling on Windows
  * `bindings` and `npm rebuild better-sqlite3 --foreground-scripts` for SQLite native bindings

---

## Installation Guide

### Step 1: Install FreeLLMAPI (`1-install-freellmapi.bat`)
1. Place `1-install-freellmapi.bat`, `Run-freellmapi.bat`, and `3-install-claude-and-plugins.bat` in your chosen installation folder (avoid `C:\` root if possible; e.g., `D:\AI-DevTeam`).
2. Run `1-install-freellmapi.bat` in Command Prompt (`cmd.exe`).
3. Enter your target folder path when prompted (or press **Enter** to accept the default).
4. The script will:
   * Stop any stale `node.exe` or `tsx.exe` processes and clean any previous `freellmapi` folder.
   * Install **Git** and **Node.js LTS** if missing and inject them into the current session `PATH`.
   * Clone `tashfeenahmed/freellmapi`, install npm packages, apply Windows native fixes, generate a random 32-byte `ENCRYPTION_KEY` in `freellmapi\.env`, initialize `config.txt`, and automatically launch `Run-freellmapi.bat`.

### Step 2: Configure Providers & Extract Unified Key (`Run-freellmapi.bat`)
1. `Run-freellmapi.bat` opens a dedicated **FreeLLMAPI Gateway** window running `npm run dev` on port `3001`.
2. Open **`http://localhost:3001`** in your browser.
3. Add and save your free LLM provider API keys in the FreeLLMAPI dashboard so the gateway initializes `freellmapi\server\data\freeapi.db` and generates your `unified_api_key`.
4. Return to the paused setup terminal and press any key.
5. The script automatically queries `freeapi.db` via Node's `DatabaseSync`, extracts your `freellmapi-...` key, backs up `config.txt` to `config.txt.bak`, and writes `UNIFIED_API_KEY` into `config.txt`.
6. When prompted `Run 3-install-claude-and-plugins.bat now? (Y/N)`, press **Enter** (`Y`).

### Step 3: Install Agents, Skills & G0DM0D3 (`3-install-claude-and-plugins.bat`)
1. Reads `UNIFIED_API_KEY` automatically from `config.txt`.
2. Installs **Claude Code CLI** (`@anthropic-ai/claude-code`) and **Claude Desktop** (`Anthropic.Claude`).
3. Binds Claude Code to `http://localhost:3001` via `npx freellmapi setup-claude` and writes `~/.claude/settings.json` (`ANTHROPIC_BASE_URL` and `ANTHROPIC_AUTH_TOKEN`).
4. Installs **ECC** (`npx ecc-universal setup --scope user --mode standard`).
5. Clones community skill packs into `~/.claude/skills/`:
   * `mattpocock/skills`
   * `obra/superpowers`
6. Generates `agent-daemon.ps1` and creates the `inbox\` folder.
7. Clones `elder-plinius/G0DM0D3` and writes `G0DM0D3\freellmapi-gateway.json` pre-populated with `http://localhost:3001/v1` and your `UNIFIED_API_KEY`.

---

## Claude Desktop Setup (Bypassing Login Screen)

Claude Desktop displays an Anthropic/Google Sign In screen by default. To connect it to your local FreeLLMAPI gateway without signing into an Anthropic account:

1. On the Claude Desktop **Sign In** screen, click the **top-left menu icon (`☰`)** without signing in.
2. Navigate to **Help** → **Troubleshooting** → **Enable Developer Mode**.
3. Open the menu again and select **Developer** → **Configure Third-Party Inference**.
4. Set the connection type to **Gateway**.
5. Enter the gateway details:
   * **Gateway URL:** `http://localhost:3001` (or `http://localhost:3001/v1` if an OpenAI-style v1 endpoint is requested)
   * **Authentication:** Static API Key / `Bearer`
   * **API Key:** Copy the `UNIFIED_API_KEY` value (`freellmapi-...`) from `<INSTALL_ROOT>\config.txt`
6. Click **Apply Changes** and allow Claude Desktop to restart into Gateway mode.

---

## Daily Usage Guidelines

### 1. Starting the Gateway (Required First Step)
Whenever you restart your PC or want to use any AI tool in this stack, launch FreeLLMAPI first by running:
```cmd
<INSTALL_ROOT>\Run-freellmapi.bat
```
Keep the **FreeLLMAPI Gateway** terminal window open while working.

### 2. Using Claude Code CLI
Open any project directory in terminal and run:
```cmd
claude
```
All prompts, tool calls, ECC workflows, and installed skills (`mattpocock-skills`, `superpowers`) automatically route through `http://localhost:3001`.

### 3. Autonomous Background Task Daemon (`inbox\`)
To run hands-free background tasks:
1. Start the watcher script in PowerShell:
   ```powershell
   powershell -ExecutionPolicy Bypass -File "<INSTALL_ROOT>\agent-daemon.ps1"
   ```
2. Drop any `.txt` file containing a prompt/task specification into `<INSTALL_ROOT>\inbox\`.
3. The daemon picks up the file, executes `claude -p "<prompt>" --dangerously-skip-permissions` inside `<INSTALL_ROOT>`, and deletes the processed `.txt` file.

### 4. Using G0DM0D3 with FreeLLMAPI
1. Navigate to `<INSTALL_ROOT>\G0DM0D3` and follow its project launch instructions.
2. In G0DM0D3's model/provider settings, configure a custom OpenAI-compatible endpoint using the values saved in `<INSTALL_ROOT>\G0DM0D3\freellmapi-gateway.json`:
   * **Base URL:** `http://localhost:3001/v1`
   * **API Key:** Your `UNIFIED_API_KEY` from `config.txt`

---

## Troubleshooting

| Issue | Cause | Resolution |
| :--- | :--- | :--- |
| **`npm` or `node` not recognized** | Running inside an older terminal session opened before `winget` installed Node.js. | Run `Run-freellmapi.bat` again; it queries `HKLM` and `HKCU` registry `Path` values directly and prepends `C:\Program Files\nodejs`. |
| **`Database not found: freeapi.db`** | FreeLLMAPI was started for the first time, but no provider keys were saved in the web UI yet. | Open `http://localhost:3001`, add at least one free provider key, save it, and then press a key in the `Run-freellmapi.bat` prompt. |
| **Claude Desktop shows Sign In screen** | Developer Mode / Third-Party Gateway has not been enabled yet. | Use the top-left `☰` menu → **Help** → **Troubleshooting** → **Enable Developer Mode**, then configure **Gateway** under **Developer**. |
| **`better-sqlite3` native error** | Missing Windows build tools or mismatched Node ABI version. | Inside `<INSTALL_ROOT>\freellmapi`, run `npm install bindings --no-save` followed by `npm rebuild better-sqlite3 --foreground-scripts`. |