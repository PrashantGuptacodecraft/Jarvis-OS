# Architecture and contracts

## Current data flow

```mermaid
flowchart TD
  U[Local browser dashboard] --> A[FastAPI HTTP gateway]
  A --> M[Mission engine / two workers]
  M --> L[Configured model adapter or deterministic commands]
  M --> P[Approval state machine]
  P --> T[Typed bounded tool registry]
  T --> W[Authorized workspace]
  T --> X[Allowlisted apps and search API]
  A --> V[Explicit capture / image analysis]
  A --> D[(SQLite)]
  M --> D
  S[Recurring scheduler] --> D
  S --> M
```

`jarvis/main.py` handles HTTP/token/origin checks and routes. `agent.py` owns mission lifecycle and pending tool calls. `tools.py` validates arguments and operates on a dedicated workspace. `advanced.py` implements bounded document retrieval and vision adapter. `store.py` owns persistence; `static/` is an unbundled dashboard. Single process, two worker threads and a scheduler thread. Use a single server instance per database. SQLite is the source of truth for mission status and next schedule run; database backups contain user information.

## Mission lifecycle

queued → running → waiting (exact tool arguments) → queued → running → complete/failed. User can cancel queued/running/waiting missions. Restart marks queued/running interrupted to avoid accidental replay. Waiting approvals remain reviewable. A completed mission may still contain a tool error, denial or incomplete objective; inspect logs, not just status. Follow-up explicitly links a bounded previous objective and answer as untrusted historical context. Tool output truncation is signaled. Future runtime must distinguish success, partial success, denied and failed explicitly.

## Scheduling

Schedule claims and mission insertion share one SQLite transaction. The next due time is advanced from claim time. Missed occurrences are coalesced, not replayed. Schedule pause doesn't undo a mission already created. Pending high-risk actions remain gated. No OS service yet. The two-worker pool and active mission cap bound concurrency; expand only with idempotency and lease tests.

## File policy

Workspace-relative paths only, deny hidden paths and symlinks, bound sizes, reject known secret-like filenames and unsupported document types. New files are exclusive-create, existing edits require SHA-256 revision and explicit approval, backup before replace, undo only if hash still matches. This is not a filesystem sandbox; concurrent external mutation can race, and protected-name filtering cannot detect all secrets. Use a dedicated folder and keep secrets elsewhere.

## Target architecture

Add typed capability contracts (name, JSON Schema, side-effect risk, scope, timeout, idempotency, required consent, verification and rollback), provider adapters, deterministic workflow planner, policy engine, mission event journal and job leases. A specialized worker gets only the minimum capabilities required; never send credentials to a model. Native/UI/vision integrations should run as least-privilege processes with explicit scope and per-step receipts. Desktop UI subscribes to mission events, handles approvals, previews sensitive context, and exposes pause/kill controls. Add semantic memory, skill versioning, and provider/latency/cost telemetry only after foundations are reliable. See phase prompts for migration order.

## Desktop foundation

The native shell starts Uvicorn on a prebound ephemeral IPv4 loopback socket. A private WebView2 session receives a fresh secret in the URL fragment. The dashboard removes the fragment, retains the token in session storage for reloads and authenticates bootstrap and subsequent calls. An OS file lock on the data directory protects recovery and the scheduler in both launch modes. Closing the window signals graceful Uvicorn shutdown. The shell exposes no Python tool bridge to the page. Preferences use an additive SQLite table. See [desktop operations](DESKTOP.md).
