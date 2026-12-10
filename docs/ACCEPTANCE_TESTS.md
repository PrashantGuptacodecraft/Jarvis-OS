# Verification checklist

## Current build

Run from repository root:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m compileall -q jarvis
node --check jarvis/static/app.js
```

Manual smoke test on Windows with Python 3.11+: run start-windows.bat, open localhost, issue `system info`, `list files`, `workflow:` followed by `time` and `list files` on separate lines; verify logs and final result. Try `create folder demo` and deny once, then approve once. Check folder exists only after approval. Create a text file via `create file demo/example.md` followed by file content on the next line. Search it using `find files example`. Create a recurring time mission due now; inspect last run and pause it. Use a disposable sample text file and a connected model to edit it; review exact content, then request undo in File history. Verify hash mismatch blocks undo after an external edit. Restart while a mission waits for approval, confirm that pending call remains gated. Cancel all active missions, separately pause automation. Test with a fake/missing provider and verify truthful error handling.

Optional integration tests: install requirements-optional.txt, prepare non-sensitive PDF/DOCX, issue `read document sample.pdf`, confirm actual extracted text; capture screen only after closing private windows, preview it, analyze with configured image-capable model and confirm the selected image was processed. Try invalid image/consent denial. Use microphone and TTS in Chrome/Edge with English and Hindi; verify permission handling and stop controls. With your own model and search keys, ask for a multi-step task, approve each mutation, check actual file contents and referenced sources. These live integration tests are not covered by mocked tests.

## Required eventual release gates

For the native desktop smoke, install `requirements-desktop.txt` and run the command in [Windows validation](VALIDATION.md). It opens a hidden WebView2 window and uses a temporary workspace. For manual acceptance, open the source desktop launcher, use Ctrl+K to select Configuration and change the voice language, restart and check the saved value, then use only keyboard controls to review, deny and approve separate disposable file operations. Test with a screen reader. Verify browser-mode parity separately, including audio and camera-independent image consent controls.

| Area | Acceptance evidence |
|---|---|
| Native app | Windows install/uninstall, normal user, startup/shutdown, signed release where appropriate, actual keyboard navigation |
| Voice | Local wake word without continuous upload, interruption cancels TTS, 20+ English/Hindi/Hinglish utterances measured, microphone disabled visible |
| Desktop | Inspect scoped app tree, choose exact element, preview mutation, verify result, cancel and fail safely on changed UI |
| Browser | Isolated profile, allowed-origin navigation, private network blocked, injected page instructions ignored, no unapproved form submit/download |
| Research | Multiple independent full-page sources, grounded citations, conflicting claims surfaced, source unavailable handled truthfully |
| Coding | Disposable project, real diff, explicit approval, allowed tests, rollback, no secret reads or arbitrary model shell |
| Agent runtime | Durable state, per-tool receipt, no duplicate side effects after crash, cancellation and retry budget tests |
| Memory | Scoped retrieval, provenance, editable/deletable facts, no secret ingestion, retention verified across backups/logs |
| Skill learning | Draft skill from authorized demo, sandbox replay and approval, version rollback, permission escalation rejected |
| Integrations | OAuth least scope, revoked token handled, external sends/purchases gated, untrusted MCP responses validated |
| Security | Documented adversarial corpus, path/reparse checks, approval binding, credential protection, dependencies audited, no unauthorized high-risk execution in tests |
| Release | Repeatable builds, dependency lockfiles, CI, migration/backups, telemetry opt-in, user docs, actual metrics and known issues |

These are targets, not achieved benchmarks. Record environment, exact versions, fixtures, test output, failing cases and remediation in `docs/VALIDATION.md` for each release.
