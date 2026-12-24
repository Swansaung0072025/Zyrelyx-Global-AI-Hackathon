# Product Requirements — ProofGrid

**Version:** 1.0 | **Date:** 2026-12-21 | Status: approved for implementation

## Problem statement

Engineering teams and AI agents increasingly claim work is "done" based on model output alone. There is no inspectable record linking a claim to the evidence that supports it, and no independent validation before release. Teams ship defects they cannot trace; judges and users cannot distinguish real execution from convincing text.

## Product

ProofGrid — an autonomous release-readiness engineering platform. A user supplies a project (repository path or archive). ProofGrid plans, executes, and verifies an engineering workflow through specialist agents, each producing evidence that passes deterministic validation, and issues a machine-verifiable release decision.

## Users & roles

- **User (engineer/team lead):** submits project, configures workflow, reviews evidence, approves risky actions, receives release report.
- **Specialist agents (autonomous):** repository inspector, static analyzer, test executor, dependency auditor, remediation proposer, independent verifier, release decision agent.
- **Orchestrator:** plans workflow, respects dependencies, manages retries/timeouts/approvals, persists state.

## Functional requirements (MVP for hackathon)

1. **FR-01 Project intake:** user supplies a local project path or ZIP archive; system copies it into an isolated workspace.
2. **FR-02 Workflow creation:** orchestrator builds a typed DAG (inspect → analyze → test → audit → verify → decide).
3. **FR-03 Agent execution:** specialist agents run permitted tools; every call logged with inputs, outputs, status, evidence refs.
4. **FR-04 Deterministic validation:** test results come from actual test runs; dependency warnings from real metadata/scanner output; code findings reference real files and lines.
5. **FR-05 Independent verification:** a verifier agent distinct from the generator re-checks critical claims; generator ≠ validator.
6. **FR-06 State & recovery:** workflow state persisted in SQLite; interrupted workflows inspectable and resumable; no silent re-execution of side effects.
7. **FR-07 Human approval gates:** explicit approval required before publishing code, merging, deploying, or destructive operations (demo mode logs auto-approval).
8. **FR-08 Evidence explorer:** every claim links to retrievable artifacts (test output, diff, scan report, file/line refs).
9. **FR-09 Release decision:** final report states release-ready / blocked with conditions, confidence, limitations, and next actions.
10. **FR-10 API + UI:** FastAPI backend + vanilla-JS frontend reflecting real DB state; health check endpoint.

## Non-functional requirements

- Offline-first: all core flows run without model API keys; model integration optional/advisory.
- No hardcoded secrets; env-only config; `.gitignore`; secret scan clean.
- Read-only tools default; write ops require authorization.
- Bounded retries, timeouts, cancellation; no infinite loops.
- Deterministic outputs for deterministic operations (no model use for compile/test/scan).
- Single-user demo: shared-key access gate (`PROOFGRID_ACCESS_KEY`), no per-user accounts; intake restricted to allowed source roots; active workflow cap (see SECURITY.md).

## Out of scope for MVP

- Multi-tenancy, team collaboration, GitHub app/webhooks, CI/CD integration, vector search/embeddings, training any model, mobile clients, Docker-based sandboxing.

## Acceptance criteria (Definition of Done subset)

- Live URL reachable; health check passes.
- End-to-end: submit a real (synthetic defective) project → agents run real tools → evidence recorded → independent verification → release report.
- Unit + integration + adversarial tests green; failure scenarios fail safely.
- No hardcoded secrets; secret scan clean.
- README, ARCHITECTURE.md, SECURITY.md, THIRD_PARTY_NOTICES.md complete.
- 3–5 minute walkthrough video of the deployed product. (Shipped: `proofgrid-walkthrough-final.mp4`, 2:10; the official rules state no required length and the task target was 2–3 minutes.)
- Devpost submission package complete before 21:45 MMT, 2026-12-31.
