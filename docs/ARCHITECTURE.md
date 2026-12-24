# ProofGrid — Architecture

**Status:** implemented and verified on 2026-12-24 (40 tests, 10 evaluation scenarios, smoke test, real browser run)  
**Stack:** Python 3.12 verified (declared `>=3.10`), FastAPI, SQLAlchemy/SQLite (Alembic), Pydantic, uvicorn; vanilla HTML/JS frontend; pip/venv.

## Product objective

ProofGrid is a proof-carrying agent execution platform for release-readiness engineering. An engineering team submits a project; specialist agents inspect it, run deterministic checks, and produce evidence that an independent verifier re-checks before any release decision is issued. No agent may mark a task complete from a model response alone.

## Architecture layers

### Layer A — User interface (`frontend/`)

Single-page vanilla HTML/JS app served by the FastAPI backend (`/`). Views:
- One-click demo buttons for the bundled clean and defective fixtures
- Workspace + project intake (local path or ZIP upload)
- Workflow history list (last 20 runs; View reopens a past run)
- Workflow execution dashboard with real task statuses
- Evidence explorer (downloadable artifacts with content hashes)
- Release decision report
- Human approval gates (approve/reject release publish)

The frontend reads exclusively from the API; it never simulates backend state.

### Layer B — Application API (`src/proofgrid/api/app.py`)

Endpoints:
- `GET /health` — health check (public; every other route is behind the access gate when `PROOFGRID_ACCESS_KEY` is set)
- `POST /workspaces`, `GET /workspaces` — workspace management
- `POST /projects` — project intake (path or uploaded archive; archive safety-checked before extraction)
- `POST /workflows`, `GET /workflows` (history, newest first, `limit` up to 100), `GET /workflows/{id}` — workflow lifecycle
- `POST /workflows/{id}/run` — start/resume execution
- `GET /workflows/{id}/tasks`, `/evidence`, `/events` — execution introspection (events come from the `events` table)
- `POST /workflows/{id}/cancel`, `/approve` — cancellation and human approval
- `GET /agents`, `/tools` — agent and tool catalogs
- `GET /evidence/{workflow_id}/{kind}` — evidence artifact download
- `POST /uploads` — archive intake (zip only, safe filename, stored under a generated name)
- `GET /` and `/static/*` — frontend

Access is protected by a **shared-key gate** (`PROOFGRID_ACCESS_KEY`): HTTP Basic auth (user `proofgrid`, password = key) or the `X-ProofGrid-Key` header on every route except `/health`; missing or wrong credentials get 401 with `WWW-Authenticate`. With `APP_ENV=production` and no key the app refuses to start. There are no user accounts and ownership is modelled in the schema but not enforced per user. See `SECURITY.md`. Intake is restricted to `PROOFGRID_ALLOWED_SOURCE_ROOTS` defaulting to `evaluation/fixtures` and `data/uploads`. A per-IP rate limit (`PROOFGRID_RATE_LIMIT_PER_MINUTE`, default 120 requests per 60 seconds; `/health` exempt) runs before the gate and returns HTTP 429 with `Retry-After`. Active workflows are capped by `PROOFGRID_MAX_WORKFLOWS`; `POST /workflows` over the cap returns 429.

### Layer C — Orchestration engine (`src/proofgrid/orchestration/engine.py`)

Typed DAG workflow engine:
- Default release-readiness DAG: inspect → [analyze, test, audit] → remediate → verify → decide
- Dependency-aware scheduling; topological order; cycle detection
- Checkpoint after every task (DB commit + append-only event log)
- Bounded retries, timeouts, cancellation
- Human approval gate before release publish (pending → approved/rejected; resume re-executes only pending work)
- Resume skips already-decided tasks (no repeated side effects)
- Active workflow cap (`PROOFGRID_MAX_WORKFLOWS`, default 5): counts pending, running and blocked workflows; extra creates raise `WorkflowLimitError`

Default DAG definition (logical task ids → agents):

```
inspect  → repository_inspector
analyze  → static_analyzer    (depends: inspect)
test     → test_executor      (depends: inspect)
audit    → dependency_auditor (depends: inspect)
remediate→ remediation_proposer (depends: analyze, test, audit)
verify   → independent_verifier (depends: test, audit)
decide   → release_decision   (depends: remediate, verify)
```

### Layer D — Agent runtime (`src/proofgrid/agents/`)

Agent contract: every agent declares identity, purpose, input/output schemas, permitted tools, permissions, timeout, tool budget, and success conditions. Agents validate their handoff before executing and return a completion contract (status, work done, tools used, evidence, validation, limitations, failure, next action).

Specialist agents:
1. `repository_inspector` — file inventory + key-file samples
2. `static_analyzer` — per-file compile check + secret scan
3. `test_executor` — real pytest run with actual output
4. `dependency_auditor` — imports vs installed packages + requirements consistency
5. `remediation_proposer` — advisory unified diffs (never applies changes)
6. `independent_verifier` — re-runs every critical check independently (generator ≠ validator)
7. `release_decision` — aggregates verdicts into release_ready / blocked

### Layer E — Tool execution (`src/proofgrid/tools/`)

Registry with declared purpose, input schema, read-only default, explicit authorization for writes. Built-in tools: project_inspect, read_file, python_compile, run_pytest, dependency_audit, secret_scan, generate_diff, archive_safety_check. All deterministic; none call models; all results audit-logged.

### Layer F — Memory and state (`src/proofgrid/db/`)

SQLite (Alembic-managed schema). Entities: users, workspaces, projects, workflows, tasks, tool_calls, evidence, approvals, events. Foreign keys model ownership at every level (user → workspace → project → workflow → …), but the API does not authenticate callers in this build. The database schema is created on startup with `create_all` (idempotent), so a fresh checkout runs without a manual step.

Append-only JSONL execution log per workflow (`data/runs/<id>/execution.log`) plus `data/evidence/<workflow>/<task>/` artifacts with SHA-256 content hashes.

### Layer G — Observability

Structured JSONL events (workflow.created, task.started, task.finished, approval.recorded, ...), execution IDs, agent IDs, task-level traces, tool-call records with inputs/outputs/durations, retry records, latency, failure reasons.

### Layer H — Persistence and deployment

Single-file SQLite database; zero external services; runs offline. Dependencies are declared in `pyproject.toml` (no lockfile). `alembic` migrations are versioned. Config via environment variables only (`.env.example` template; no secrets committed). For a public URL: `APP_ENV=production`, `PROOFGRID_ACCESS_KEY`, `PROOFGRID_DEMO_MODE=0`, a persistent disk for `data/`, one worker. A temporary public URL runs through a Cloudflare quick tunnel from the build VM; `render.yaml` is the durable Render Blueprint.

## Mermaid diagram

```mermaid
flowchart TD
    U[User] -->|project path / ZIP| UI[(Frontend SPA)]
    UI -->|HTTP JSON| API[FastAPI API]
    API --> ENG[Orchestration Engine]
    ENG --> DAG[Workflow DAG]
    DAG --> A1[repository_inspector]
    DAG --> A2[static_analyzer]
    DAG --> A3[test_executor]
    DAG --> A4[dependency_auditor]
    A1 --> A5[remediation_proposer]
    A2 --> A5
    A3 --> A5
    A4 --> A5
    A3 --> A6[independent_verifier]
    A4 --> A6
    A5 --> A7[release_decision]
    A6 --> A7
    ENG --> DB[(SQLite + Alembic)]
    ENG --> LOG[append-only event log]
    ENG --> EV[evidence artifacts]
    API <--> UI
```

## Data model (key entities)

workflow → tasks → tool_calls / evidence; workflow → approvals / events. Every row transitively owned by a user via workspace foreign keys.
