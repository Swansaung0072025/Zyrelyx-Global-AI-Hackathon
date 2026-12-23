# ProofGrid — Devpost Submission Copy

**Project name:** ProofGrid
**Tagline:** Release-readiness you can verify, not just believe.

> Placeholders to fill before submitting: `PUBLIC_URL` and `VIDEO_URL`. Do not paste an unverified link.

## Inspiration

AI agents often say work is "done" based on a convincing text response. There is no inspectable record that links the claim to real evidence, and no independent validation before release. I wanted an AI system where a task cannot be marked complete unless real tools produced evidence and a different agent re-checked it.

## Problem

Teams shipping software — and agents writing software — need a traceable answer to "what was actually checked?" A summary written by the same model that did the work is not evidence. A dashboard that animates agent activity is not execution. Without a verifiable record, reviewers cannot tell real work from a convincing transcript.

## Solution

ProofGrid is a proof-carrying agent execution platform for release-readiness checks. A user submits a project folder (under an allowed root) or a ZIP archive. Seven specialist agents inspect it, run deterministic checks (compile, pytest, dependency audit, secret scan), propose advisories, independently re-check every critical claim, and issue a machine-verifiable decision: `release_ready` or `blocked`, with conditions linked to evidence.

## How it works

1. The user picks a project path or uploads a ZIP. Uploads must be valid zip files with safe names and are stored under a generated name. Archives are checked for traversal, symlinks and size before extraction.
2. The orchestrator builds a typed DAG: inspect → (analyze, test, audit) → remediate → verify → decide.
3. Each task gets a handoff contract (objective, tools, schema, dependencies, timeout, budget). Each agent returns a completion contract with evidence and validation.
4. Evidence is written as files with SHA-256 hashes and linked in SQLite. Every state change is written to an append-only JSONL log and an `events` table.
5. `independent_verifier` re-runs the checks itself; it does not trust the first agents' reports.
6. `release_decision` builds the report only from verifier verdicts.
7. Release publish passes through an approval gate. Approve resumes the workflow without re-running decided tasks. Reject fails the workflow.
8. The UI shows real database state: task statuses, the report, evidence downloads, and the event timeline.

## Technical architecture

Single-process Python: FastAPI, SQLAlchemy + SQLite (Alembic migrations), Pydantic. Vanilla JS frontend served by the same process.

- **API:** workspaces, projects, workflows, run, cancel, approve, tasks, events, evidence, agents, tools, health.
- **Orchestrator:** topological ordering, cycle detection, checkpoints after each task, bounded retries, timeouts, cancellation, approval gate, resume that skips decided tasks.
- **Agent runtime:** 7 specialists, each with declared tools, permissions, budgets and success conditions.
- **Tools:** 8 deterministic, read-only tools (project_inspect, read_file, python_compile, run_pytest, dependency_audit, secret_scan, generate_diff, archive_safety_check). Writes need explicit authorization.
- **State:** users, workspaces, projects, workflows, tasks, tool_calls, evidence, approvals, events.

See `docs/ARCHITECTURE.md` for the Mermaid diagram.

## AI / model integration

Foundation models are optional and not required: this build performs deterministic checks and does not call a model. Config and `.env.example` reserve provider settings for Ollama, OpenRouter and NVIDIA NIM, read from the environment only. No API keys are included. Model text is never accepted as proof of completion.

## What makes it innovative

Proof-carrying execution as a structural rule: generator ≠ validator, deterministic facts come from real tool output, evidence is content-hashed, and the final decision is derived only from independent verdicts. Workflow status, per-task status and evidence exist separately, so proposed work is never shown as executed work.

## Challenges

- Fixing a hidden intake form and a cached-JS issue found only when the page was opened in a real browser.
- Making resume safe: the approval gate now persists `blocked` and re-runs only the pending task.
- Keeping test isolation honest: test and evaluation setup now really uses separate temporary databases.
- Working without Docker or model API keys in the build environment.

## Real-world applications

Pre-merge checks with an audit trail, CI gatekeeping, auditable AI-assisted coding, release compliance evidence.

## Future work

Authentication and multi-tenant ownership, stable public hosting, GitHub app and CI integration, container-isolated test execution, model-assisted remediation drafted from verified findings, usage tracking.

## Technology stack

Python 3.12 (declared `>=3.10`), FastAPI, Pydantic, SQLAlchemy, Alembic, SQLite, Uvicorn, pytest, vanilla HTML/CSS/JS.

Third-party disclosures: FastAPI, Starlette, Uvicorn, Pydantic, SQLAlchemy, Alembic, httpx, python-multipart, pytest; plus disclosed reuse of generic agent-runtime patterns from the participant's prior CEIT-Agentic-Systems-Lab project (not competition-core). Full list in `docs/THIRD_PARTY_NOTICES.md`.

## Links

- **Live URL:** `PUBLIC_URL` — not yet available. Current build runs on the build VM; preview is private to the signed-in owner.
- **Repository:** https://github.com/Swansaung0072025/Zyrelyx-Global-AI-Hackathon
- **Video:** `VIDEO_URL` — `proofgrid-walkthrough.mp4` is in the repository; not yet uploaded.

## Verified results (2026-12-23)

- 27/27 pytest tests passed
- 10/10 evaluation scenarios passed (`evaluation/results.jsonl`)
- Smoke test: all 6 checks passed
- Browser run: clean fixture → `release_ready`, 7 agent tasks, 12 evidence artifacts, 17 events

## Known limitations (state these honestly)

No authentication, process-only sandbox for submitted code, no public deployment yet, no model provider wired in, video not yet uploaded.
