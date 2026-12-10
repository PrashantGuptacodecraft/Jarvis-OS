# Desktop installation and operations

## Windows setup

The source launcher in the README uses this checkout's existing configuration, workspace and database. Python 3.11+ and Microsoft Edge WebView2 Runtime are required. pywebview 6.2.1 embeds the existing frontend directly in a Windows window. Tauri 2 would add Rust and the Microsoft C++ toolchain. The Python shell reuses the current backend lifecycle and dashboard. [pywebview API](https://pywebview.flowrl.com/api/) · [Tauri Windows prerequisites](https://v2.tauri.app/start/prerequisites/)

For installation in a dedicated Python environment, run these commands in that environment from the source directory.

```powershell
python -m pip install ".[desktop]"
jarvis-desktop
```

The installed wheel includes the dashboard, Python service and GUI entry point. Its default configuration directory is `%LOCALAPPDATA%\JARVIS-OS`. In that directory create `.env` from the example, choose a provider, and relaunch. An installed copy starts in offline mode without configuration. To use an existing workspace and history, stop the source launcher first and set absolute `JARVIS_WORKSPACE` and `JARVIS_DATA_DIR` paths in the installed copy's configuration. Uninstall with `python -m pip uninstall jarvis-os-desktop`. Configuration and data live outside the installed package.

## Configuration version 1

The optional `JARVIS_CONFIG_VERSION` defaults to 1. Existing environment variables take precedence over the local dotenv file. Gemini uses only Google's compatibility endpoint, with `GEMINI_API_KEY` or the Windows credential option below. Other providers retain their existing settings. Vision requires a separately chosen `JARVIS_VISION_MODEL` and consent for each image.

To store a Gemini key under the current Windows account, install the desktop extra and run `python -m jarvis.credentials`. Enter the key at the hidden prompt. Set `JARVIS_KEY_STORE=windows` and clear the plaintext key from the environment and dotenv file before restarting. The credential is named `JARVIS-OS/Gemini` in Windows Credential Manager. To revoke local storage, remove that entry there. Rotate the key at Google if it was disclosed. [Windows credential storage](https://learn.microsoft.com/en-us/windows/win32/api/wincred/nf-wincred-credwritew)

## Backup and rollback

Run `python -m jarvis.backup C:\Backups\jarvis.sqlite3` using an existing private parent directory and a new filename. The command uses SQLite online backup and checks integrity. It contains mission history, memories and revision contents. Back up the workspace separately with JARVIS stopped to keep file revisions aligned with the database. Keep credentials outside the backup.

The migration adds a preferences table on startup. Older releases ignore it. To roll back, stop JARVIS, keep a fresh backup, then use the previous source package and existing data paths. Waiting actions require fresh review after every restart. Restoring an older database can also restore enabled schedules, so inspect the schedule list before resuming automation.

## Acceptance and limits

Ctrl+K opens page navigation, Enter picks the first match and Escape closes it. Configuration saves the voice input language. The mission detail view displays exact tool arguments, approvals and the execution timeline. A signed review ticket lasts at most five minutes. An authenticated HTTP client can read a bounded server-sent event stream at `GET /api/missions/{id}/events?after={sequence}` and resume from the last ID. The dashboard continues polling.

The wheel targets a Python environment. Standalone signed distribution, a React/TypeScript migration, full screen-reader testing and hosted CI evidence remain open. Source and installed modes use the same SQLite format.
