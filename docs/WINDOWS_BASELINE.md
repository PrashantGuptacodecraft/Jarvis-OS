# Phase 0 Windows baseline

The source snapshot contained seven documentation files, five application modules plus configuration, three dashboard assets, three test modules and platform launch scripts. It contained no Git checkout. The HTTP surface covers missions, approvals, schedules, workspace revisions, vision, reminders, memories and skills. SQLite creates seven tables on demand. The scheduler claims work transactionally. Waiting calls survive restarts, while running and queued work becomes interrupted.

Windows 11 build 26300, Intel family 6 model 186, 16 logical processors, 15.7 GiB RAM and Intel Iris Xe graphics. Python 3.14.2 and Node 24.12.0. Installed FastAPI 0.136.1, Uvicorn 0.46.0, HTTPX 0.28.1, python-dotenv 1.2.2, Pillow 12.1.0, pypdf 6.12.2 and python-docx 1.2.0 fall within the repository ranges.

The original 16 Python tests passed in 11.151 seconds. After switching Windows app launches to absolute system paths, all 16 passed in 7.201 seconds. Node syntax validation passed. A separate Uvicorn process served the real dashboard and JavaScript on an ephemeral loopback port. A three-command workflow (system info, list files, time) completed in 0.496 seconds including HTTP submission and polling. This single observation uses temporary storage and local commands. It measures neither cloud latency nor general throughput.

## Priorities and rollout

1. Bind approvals to reviewed content and the current session. Preserve review of existing waiting calls. Protect desktop bootstrap and acquire exclusive instance ownership before recovery.
2. Keep the complete dashboard available while validating native lifecycle, keyboard navigation, private credential storage and packaging. Run Windows/Linux regression CI once the source is in a hosted repository.
3. Address file reparse points, crash consistency across file replacement and database updates, concurrent mission admission and private log retention before expanding capabilities. The current read-then-write file checks have race windows.
4. Measure real microphone, vision, app launch and provider behavior with explicit consent and disposable data. Browser speech availability and screen reader behavior need target-device checks. Later phases depend on desktop acceptance.

The files in data/ and workspace/ contain user information. Stop JARVIS before copying these directories for a backup. Restore both together while stopped. The baseline hardening uses the existing database format.
