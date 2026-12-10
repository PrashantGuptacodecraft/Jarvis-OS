# Capability status

Legend: **Tested** = exercised locally in automated tests (some with fakes); **Configured** = implemented, requires service/hardware or optional dependencies, not live-tested here; **Partial** = working limited subset; **Planned** = no implementation, see phase prompts. No feature is claimed commercially production-ready.

| Capability | State | Evidence / remaining work |
|---|---|---|
| Local dashboard + REST API | Tested | HTTP serving, desktop WebView2 rendering and one approval workflow exercised on Windows; full manual UX open |
| Deterministic offline commands + ordered workflows | Tested | Multiple approvals and local file creation |
| General natural-language tool calls | Tested with fake model | OpenAI-compatible and Ollama endpoints need live tool-calling tests |
| Concurrent missions and cancellation | Tested | In-flight effects may finish; stop-all does not pause schedules |
| Durable mission history / interrupted recovery | Tested | No automatic replay after uncertain effects; true resumability planned |
| Explicit mission follow-up context | Implemented | Previous objective/answer only; requires model; verify live conversation |
| Personal memory | Tested, partial | Keyword retrieval and manual facts; no embeddings, automatic consolidation or graph |
| Saved skills | Tested, partial | Prompt or deterministic workflow templates; no automatic skill induction |
| Scheduled recurring missions | Tested | SQLite atomic schedule claim, live execution, pause/delete; coalesced missed runs; only while server runs |
| Reminders | Tested, partial | Dashboard reminders; native notifications planned |
| Workspace text and document search | Tested | bounded text and filename search; no embedding or PDF content indexing |
| PDF/Word extraction | Tested | Real generated PDF and DOCX fixtures; optional dependencies; scan/OCR not supported |
| Create folder/file, edit and rollback | Tested | Approval on mutation, SHA-256 checks and backup; no OS-level sandbox or arbitrary shell |
| Web search | Configured | Brave API snippets, not full-page deep research; API key required |
| Screen/image analysis | Configured | manual screen capture/upload and explicit consent; mocked endpoints tested, real capture and model untested |
| Voice input/output | Partial | Browser speech APIs, language selection; real mic and voice not tested; no local wake word, no reliable realtime barge-in |
| Windows app launching | Configured | Allowlisted programs only; not tested on Windows |
| Native application UI automation | Planned | Phase 3 |
| Browser agent and full-page research | Planned | Phase 4 |
| Coding agent with sandboxed tests | Planned | Phase 5; existing file edits are a bounded foundation |
| Dynamic model router and specialist agent system | Planned | Phase 6; one configured text model now, optional vision model |
| Semantic/episodic memory and teach-by-demonstration | Planned | Phase 7 |
| MCP, email/calendar, smart home | Planned | Phase 8 |
| Windows desktop | Partial | Native WebView2 shell and Python wheel install/uninstall tested. Standalone installer, comprehensive accessibility and hosted CI acceptance open |
| Gemini | Configured | Missing-key and HTTP request contract tests. Live inference requires a user key |
| Signed approvals | Tested | Exact arguments, expiry, replay, reboot invalidation and pre-existing waiting state |
| Preferences and backup | Tested | Voice setting saved in SQLite, backup integrity, existing destination protected |
| Windows Credential Manager | Implemented | Optional Gemini storage through pywin32. Real user credential lifecycle unverified |
| Mobile companion | Planned | Phase 9 |
| Production security evaluation, telemetry, operational release | Planned | Phase 10 |

The project does not bundle model weights, paid service credentials, Windows binaries, microphone hardware, signed installers or remote services. It is a single-user localhost development application; do not expose it publicly.
