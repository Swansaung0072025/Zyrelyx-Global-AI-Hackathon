# ProofGrid — Devpost Submission Copy

**Project name:** ProofGrid  
**Tagline:** Release-readiness you can verify, not just believe.

## Inspiration
AI agents increasingly claim work is "done" based on a convincing model response alone. There is no inspectable record linking a claim to the evidence that supports it, and no independent validation before release. I wanted to build a system where an agent cannot mark a task complete merely because it generated plausible text — it must produce evidence and pass deterministic validation.

## Problem statement
Engineering teams and autonomous agents ship code with no traceable record of what was actually checked. Model-generated summaries are not evidence. A dashboard that animates "agent activity" is not execution. Judges, users, and stakeholders cannot distinguish real work from a convincing transcript.

## Solution
ProofGrid — a proof-carrying agent execution platform for release-readiness engineering. A user submits a project (folder or ZIP). Specialist agents inspect it, run real deterministic checks (compile, test suite, dependency audit, secret scan), and produce evidence. An independent verifier re-checks every critical claim. The system issues a machine-verifiable release decision: release_ready or blocked, with conditions and evidence links.

## How it works
1. User supplies a project path or ZIP archive through the UI.
2. The project is copied into an isolated workspace; archives are safety-checked (zip bomb, path traversal) before extraction.
3. The orchestrator builds a typed DAG: repository inspection → static analysis, test execution, dependency audit (parallel) → remediation proposals → independent verification → release decision.
4. Every agent call logs inputs, outputs, status, and evidence references to an append-only execution log and SQLite database.
5. The independent verifier (a different agent) re-runs the checks; generator is never its own validator.
6. The release decision agent aggregates verified verdicts into release_ready / blocked with conditions.
7. Release publish requires an explicit human approval gate; rejected or failed paths are recorded honestly.
8. The evidence explorer lets anyone download artifacts and verify SHA-256 content hashes.

## Technical architecture
Single-process Python backend (FastAPI + SQLAlchemy/SQLite, Alembic migrations) and a vanilla-JS frontend reflecting real database state. Layers: API, orchestration engine (DAG with checkpoints, retries, timeouts, cancellation, resume), agent runtime (schema-validated handoffs and completion contracts), tool registry (read-only by default, authorization for writes), deterministic tools, evidence storage, observability event log. Documented in ARCHITECTURE.md with a Mermaid diagram.

## AI/model integration
Foundation models are optional and advisory. The deterministic core (compile, test, dependency audit, secret scan) never calls a model. Optional providers (local Ollama, OpenRouter, NVIDIA NIM) are configured through environment variables only; no API keys are bundled. Model output is never accepted as proof of completion.

## Multi-agent orchestration details
Seven specialist agents, each with a defined identity, input/output schema, permitted tools, permissions, timeout, budget, and success conditions:
1. repository_inspector — file inventory and key-file samples
2. static_analyzer — per-file Python compile check + hardcoded-secret scan
3. test_executor — real pytest run capturing actual output
4. dependency_auditor — imports vs installed packages, requirements.txt consistency
5. remediation_proposer — advisory unified diffs (never applies changes)
6. independent_verifier — re-runs every critical check independently
7. release_decision — aggregates verdicts into a machine-verifiable release decision

Handoffs carry task_id, agents, objective, inputs, constraints, tools, expected schema, dependencies, success conditions, deadline, and budget; the receiver validates before executing.

## Challenges encountered
- Building the verification loop (generator ≠ validator) within a 10-day window on a constrained machine (8 GB RAM, no Docker, no model API keys).
- Making resume safe: completed tasks are never re-executed on resume; side effects are not repeated.
- Choosing offline-first deterministic design so every flow works without credentials.

## What makes it innovative
Proof-carrying execution as a structural property: a task is complete only when its defined completion checks pass and an independent verifier confirms the evidence. The orchestrator never confuses proposed work with executed work.

## Real-world applications
Engineering teams verifying pull requests before merge, CI gatekeeping with evidence, auditable agent-assisted coding, release compliance in regulated environments.

## Future development
Multi-tenant workspaces, GitHub app/webhooks, CI integration, container-isolated test execution, model-assisted remediation drafting, usage-based pricing.

## Technology stack
Python 3.15, FastAPI, SQLAlchemy, Alembic, Pydantic, uvicorn, pytest; vanilla HTML/JS; uv. Reusable patterns from the participant's prior CEIT-Agentic-Systems-Lab (disclosed). Full disclosures in THIRD_PARTY_NOTICES.md.

## Live deployment URL
https://pontiac-cool-normally-equivalent.trycloudflare.com (public Cloudflare tunnel to the running server; ephemeral — tied to the tunnel process. Stable Python-capable hosting pending account authorization; see KNOWN_LIMITATIONS.md.)

## Repository URL
Local git repository ready; GitHub publication pending human step (create repo + push). Commit reference: see `git log` in the repository.

## Video URL
Walkthrough recording in preparation (screen-recording tool availability to be confirmed; exact script prepared per the competition playbook).

## Third-party disclosures
See THIRD_PARTY_NOTICES.md: FastAPI, Starlette, Uvicorn, Pydantic, SQLAlchemy, Alembic, httpx, python-multipart, pytest; plus disclosed reuse of generic infrastructure patterns from CEIT-Agentic-Systems-Lab (prior own work, not competition-core).
