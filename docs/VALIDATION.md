# Build validation

## Windows desktop foundation, 10 December 2026

The original 16 tests passed on Windows before implementation. See [Windows baseline](WINDOWS_BASELINE.md) for hardware, package versions, observed local workflow latency and the prioritized backlog.

- `python -m unittest discover -s tests -v` passed 22 tests in 13.321 seconds. Real filesystem, SQLite, timers and loopback HTTP were used. New cases cover desktop authentication and shutdown, duplicate ownership, old waiting-state review, changed arguments, expiry and replay, Gemini request routing and missing key, settings, event streaming, write limits, Windows reserved paths and backup. The Gemini transport test substitutes the HTTP response.
- `python -m compileall -q jarvis desktop.py` and `node --check jarvis/static/app.js` passed.
- `.\.venv\Scripts\python.exe -c "import runpy; runpy.run_path('tests/windows_desktop_smoke.py',run_name='__main__')"` passed with pywebview 6.2.1 and pythonnet 3.2.1. A real hidden WebView2 window rendered the dashboard and submitted an offline folder creation. The fixture checked the directory was absent before approval and present afterward. The first run exposed a null form submitter in the UI, which was fixed before the passing run. This check exercises DOM controls inside the native window.
- `python -m pip wheel --no-index --no-deps --no-build-isolation --wheel-dir dist .` produced the 0.3.0 wheel. Verified bundled source and assets against the checkout and checked the archive excluded credentials and SQLite files. In a disposable Windows venv, pip installed the wheel, its GUI entry point existed, and the installed backend served authenticated bootstrap. Pip uninstall removed the entry point. The test environment supplied dependencies, so a clean-machine offline installation remains open.
- The new GitHub Actions workflow defines Windows and Linux checks. This extracted source has no Git remote or hosted run. Live Gemini calls require the user's key. Real microphone, screen sharing, Credential Manager key lifecycle, full keyboard and screen-reader evaluation, and signed standalone installation remain unverified. Uvicorn emitted deprecation warnings from its installed optional WebSocket backend during lifecycle testing.

### Changed files

| Area | Files |
|---|---|
| Provider and credentials | Local ignored `.env`, `.env.example`, `jarvis/config.py`, `jarvis/credentials.py` |
| Desktop and packaging | `desktop.py`, `jarvis/instance.py`, `pyproject.toml`, `requirements-desktop.txt`, `start-windows.bat`, `.gitignore` |
| Backend and persistence | `jarvis/main.py`, `jarvis/agent.py`, `jarvis/store.py`, `jarvis/tools.py`, `jarvis/advanced.py`, `jarvis/backup.py` |
| Interface | `jarvis/static/app.js`, `jarvis/static/style.css` |
| Checks | `tests/test_foundation.py`, `tests/windows_desktop_smoke.py`, `.github/workflows/checks.yml` |
| Documentation | `README.md`, `docs/WINDOWS_BASELINE.md`, `docs/DESKTOP.md`, `docs/ARCHITECTURE.md`, `docs/SECURITY.md`, `docs/VALIDATION.md`, `docs/FEATURE_STATUS.md`, `docs/ACCEPTANCE_TESTS.md` |

## Earlier v0.2 validation

Environment: Linux container, Python 3.13, Node available, no user API credentials or Windows desktop hardware. Tested with temporary workspaces/databases. This is a development release, not a production certification.

## Executed checks

- `python -m unittest discover -s tests -v`: 16 tests passed (six baseline, eight advanced, two document extraction fixtures). Tests exercised actual PDF/DOCX extraction, deterministic file creation, sequential per-action approvals, live recurring schedule execution, one-time schedule claiming and pause, SHA-256 edit/rollback protection, document search, protected paths, stop-all, API security and simulated model/vision handling.
- `node --check jarvis/static/app.js`: passed.
- `python -m compileall -q jarvis`: passed.
- Live Uvicorn server on a temporary local port and fresh data directory: bootstrap, dashboard/JS HTTP routes, 17 tool descriptors, and a two-step offline workflow completed successfully.
- Playwright/Chromium browser test: attempted, blocked by environment administrator policy (`ERR_BLOCKED_BY_ADMINISTRATOR` on localhost). Browser rendering and interactions are not verified; run the manual steps in ACCEPTANCE_TESTS.md on the target computer.

## Not verified

Real OpenAI-compatible or Ollama inference, Brave search API, real screenshot capture/vision inference, microphone and TTS, Windows app launching, Windows installation scripts, Windows reparse points and OS-level permission enforcement. No native packaged executable. Optional PDF/Word libraries were installed in this test environment; install optional dependencies on the user's machine to use them. Test suite uses fake model/vision responses only in relevant cases and does not claim live external inference. The current dashboard and engine work via tested HTTP endpoints; GUI and Windows integration require local verification.

## Handoff

Run `test-windows.bat` after setup, install optional dependencies and run it again. Test one external provider at a time with a disposable workspace. Open Codex in repository root and follow AGENTS.md, CODEX_MASTER_PROMPT.md and CODEX_PHASES.md. Update this file with actual local test evidence, dependency versions and any failures.
