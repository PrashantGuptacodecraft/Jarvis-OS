# J.A.R.V.I.S. Intelligence OS — v0.2 Advanced

A runnable, local-first personal-agent foundation for Windows (dashboard also runs on Linux/macOS). This is source code, not a finished commercial autonomous assistant or an installer. It includes an actual task engine and tools, not a mock dashboard.

## What changed in v0.2

- Recurring automation engine with durable schedule records, pause/delete and transactionally claimed missions.
- Ordered offline workflows with one approval per mutating action; local folder and file creation commands.
- Text/document search, optional real PDF and Word text extraction, guarded code/text edits with SHA-256 revision checks and reversible backups.
- Manual screen capture and image upload, preview and explicit consent before sending to a configured vision model.
- Follow-up missions with previous answer context, stop-all active mission control, file history and automation dashboard.
- Full engineering handoff in `docs/`, including `CODEX_MASTER_PROMPT.md`, `CODEX_PHASES.md`, architecture, security requirements and acceptance tests. `AGENTS.md` tells Codex how to extend the project safely.

**Start with this runnable baseline, not a claim of full production-grade autonomy.** Unrestricted UI interaction, advanced browser agent, true realtime wake-word voice, multi-agent router, semantic memory, MCP and mobile integrations remain future work described in the phase prompts.

## Quick start (Windows)

### Gemini in this checkout

Open the local `.env`, enter your Google AI Studio key after `GEMINI_API_KEY=`, and restart JARVIS. This checkout selects `JARVIS_PROVIDER=gemini`. The model is configurable through `JARVIS_MODEL`. Gemini receives the objective and the tool results used for that mission. To run the offline examples below, select `JARVIS_PROVIDER=local` and restart. The distributed example defaults to local mode. [Google's compatible API](https://ai.google.dev/gemini-api/docs/openai)

For a native Windows window from the checkout, run the following in PowerShell. Close the existing dashboard service first if it uses the same data directory.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-desktop.txt
.\.venv\Scripts\python.exe desktop.py
```

The native window uses WebView2 and the same dashboard as the browser. Closing it shuts down its local service after active work returns. See [desktop installation, backup and rollback](docs/DESKTOP.md). The browser launcher remains available below.

1. Install Python 3.11 or newer from https://www.python.org/downloads/ (enable the PATH option).
2. Extract the ZIP to a normal folder. Double-click `start-windows.bat`. The first launch installs dependencies from PyPI. A terminal stays open while the service runs.
3. Open **http://127.0.0.1:8765** in Chrome or Edge. No API key is required for built-in commands.
4. Try `system info`, `time`, `list files`, `remember I prefer TypeScript`, `recall TypeScript`, or `open calculator`. For actions that need permission, inspect the exact arguments and click Approve or Deny.
5. Stop the server with Ctrl+C. Your data remains in the `data/` folder. Do not run two server processes against the same database.

On Linux/macOS: run `bash start.sh`. Windows application launching is Windows-only. For manual setup:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

## Optional capabilities

Run `install-optional-windows.bat` after first startup (or `python -m pip install -r requirements-optional.txt` in the activated environment). PDF/Word extraction requires pypdf and python-docx; screen capture and vision require Pillow. PDF extraction does not OCR scanned pages. Configure `JARVIS_VISION_MODEL` with an image-capable model supported by your configured endpoint, then restart. Open Vision, choose a local PNG/JPEG or explicitly capture your screen, preview it, enter a question and approve sharing with the model provider. Do not capture passwords or private information. This is on-demand vision, not continuous monitoring or desktop control.

## Try advanced offline commands

```
workflow:
system info
list files
time
```

Other examples: `create folder reports`, `find files project`, `read document example.pdf`, `file revision notes.md`, `undo edit REVISION_ID`. To create a new file, submit a mission with the first line `create file notes.md` and the following lines containing file text. Approve exact content before writing. In Automations, schedule an objective or workflow, choose a first run and interval (5 minutes minimum). Keep the server running. For editing, connect an AI model, use a small disposable file and ask the agent to obtain its revision and propose a replacement; File history exposes a guarded undo action. Stop active missions does not pause scheduled automations and cannot interrupt all already-running tools.

## Enable the AI brain

The built-in local mode is deterministic, not a language model. To enable general natural-language task planning, choose one of the following configurations in `.env` (copy `.env.example` if it does not exist), then restart the server. Do not commit your keys to Git.

### OpenAI or OpenAI-compatible API

```env
JARVIS_PROVIDER=openai
JARVIS_MODEL=gpt-4.1-mini
OPENAI_API_KEY=YOUR_KEY
```

Use a model that supports Chat Completions tool calling and is available to your API account. API billing is separate from ChatGPT subscriptions. You can change the model name. For a compatible provider:

```env
JARVIS_PROVIDER=compatible
JARVIS_BASE_URL=https://YOUR_PROVIDER/v1
JARVIS_API_KEY=YOUR_KEY
JARVIS_MODEL=YOUR_TOOL_CALLING_MODEL
```

Not every compatible endpoint implements tool calls correctly. Provider URLs and keys are configured by the owner, never by the AI.

### Ollama (local model, no cloud LLM key)

Install Ollama from https://ollama.com/, run `ollama pull qwen3:8b`, and ensure its local service is running. Model downloads and memory requirements depend on the model; smaller models may be less reliable at tool calling. Then set:

```env
JARVIS_PROVIDER=ollama
JARVIS_MODEL=qwen3:8b
JARVIS_BASE_URL=http://127.0.0.1:11434/v1
```

Ollama is independent of the built-in offline command mode. It must be installed separately. The app does not bundle model weights. The specific example models and external API connections were not live-tested in this build.

### Web search

Set `BRAVE_SEARCH_API_KEY` with a key from https://brave.com/search/api/. The search tool retrieves up to six public results per call, including URLs and snippets. It does not fetch whole pages. Use a connected model to perform multiple searches, compare snippets and produce cited answers. Verify important claims against original sources. Network access and API charges depend on your provider.

## Features actually implemented

- Responsive, animated command-center dashboard with actual mission statistics and logs.
- Local deterministic commands, OpenAI-compatible model adapter and Ollama adapter.
- Multi-step tool-call execution, two concurrent worker slots, configurable step limit, durable SQLite mission history.
- Approval of specific action arguments, cancellation and visible audit events. An already-started tool cannot always be interrupted.
- Seventeen registered tools: current time, system info, list/read/create workspace files, launch allowlisted Windows apps, open HTTPS URLs, Brave web search, recall/save memory, and local reminders.
- Persistent memory with simple keyword retrieval and manual deletion.
- User-authored reusable skill prompts that launch new missions.
- Local dashboard reminders with due status; no background OS push notifications.
- Browser speech recognition and text-to-speech when supported by the browser. Voice recognition may send audio to the browser's provider; it is not guaranteed offline. Choose en-IN or hi-IN. Voice input must be reviewed before execution.
- Localhost binding, host/origin checks, session token, HTML escaping through DOM text nodes, restrictive CSP, workspace path checks and no-overwrite file creation.

## Try an AI-mode workflow

After configuring a tool-calling model:

- `List my workspace files, read notes.txt if present, and summarize its contents.`
- `Create a concise project plan in project-plan.md in my workspace.` (approve creation; use a new filename if it already exists)
- `Search the web for official FastAPI documentation and summarize the relevant links.` (requires Brave key)
- `Remember that I prefer TypeScript for frontend development.` (approve exact memory)
- `Set a reminder for tomorrow at 10:00 India time to review my project.` (specify your timezone; inspect timestamp before approving)

Each mission is independent by default. With an AI model, Continue conversation passes a bounded previous objective and answer to a new mission. Use memory for durable user-approved facts. Mission logs retain tool outputs; deleting a memory entry does not erase historical logs.

## Architecture

```text
Browser dashboard --> FastAPI local API --> Mission worker pool
                                            |--> Model adapter (local / compatible / Ollama)
                                            |--> Tool registry --> Permission gate --> Execution
                                            |--> SQLite (missions, events, memory, reminders, skills)
                                            |--> Workspace (bounded text-file access)
```

`jarvis/agent.py` implements the model/tool loop; `jarvis/tools.py` defines schemas, permission rules and execution; `jarvis/store.py` handles persistence; `jarvis/main.py` provides HTTP endpoints; `jarvis/static/` contains the UI. `tests/test_core.py` exercises API and safety boundaries with a fake model.

## Security and limitations

This is a single-user development application, not a hardened security sandbox. Run it under a normal Windows user, not Administrator. Keep it bound to localhost; do not expose it to the internet or a shared network. The token guards against ordinary cross-origin web requests but does not authenticate other local users/processes. Do not put secrets or private files in the configured workspace. The app can send mission text, tool output, retrieved memory and workspace content to the configured cloud model. Database data and logs are not encrypted. Configure backups and protect the data directory. A malicious local process or concurrent filesystem modification is outside the threat model. Prompt-injection instruction separation is best effort; the actual approval gate is enforced in code. Browser-launch results are not proof the target page loaded. No arbitrary shell, payments, account login, unrestricted computer control or file deletion tools are supplied. Existing workspace text/code files can be edited only with a matching revision and approval; file contents are backed up to SQLite. Never put sensitive data in an objective or memory if you do not want it logged.

Mission recovery: queued/running tasks are marked interrupted on restart to avoid replaying uncertain external actions. Waiting approvals persist. Start a new mission only after inspecting prior effects. This is deliberately conservative rather than full durable replay.

## Next development milestones (not implemented)

1. Realtime voice pipeline with local wake word, offline STT/TTS and barge-in.
2. Standalone Windows installer and accessibility-tree automation with explicit app scopes.
3. User-authorized screenshots, visual grounding, isolated browser sessions and Playwright interaction.
4. Specialized research and coding agents, structured planning, task evaluation, citations from full pages, model routing.
5. Semantic vector retrieval, episodic memory, automatic skill extraction and reviewed/versioned skill workflows.
6. Durable multi-agent scheduling, OS notifications, MCP integrations, mobile client and smart-home devices.
7. OS-level sandboxing, encrypted storage, robust secret management, more security evaluation and end-to-end benchmarks.

## Tests

```bash
python -m unittest discover -s tests -v
```

16 automated test cases passed in the build environment, including two real generated PDF/Word fixtures and simulated model/vision responses. JavaScript syntax and Python compilation also passed. See `docs/VALIDATION.md`. Windows app launching, browser rendering/voice, real screenshot capture, live API keys/models and real web search were not exercised here. For the current Windows wheel and native-window evidence, see docs/VALIDATION.md.
