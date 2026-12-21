# TASKS.md — ProofGrid (Zyrex Global AI Hackathon 2026)

**Status:** Phase Zero in progress | Deadline 2026-12-31 21:45 MMT | Internal target 18:45 MMT

## Phase Zero — environment & decision (Dec 21)
- [x] ENVIRONMENT_AUDIT.md
- [x] RESOURCE_INVENTORY.md
- [x] EXISTING_PROJECT_ASSESSMENT.md
- [ ] Evaluate 5+ product concepts + weighted selection matrix → PRODUCT_SELECTION.md
- [ ] COMPETITOR_AND_DIFFERENTIATION.md
- [ ] PRODUCT_REQUIREMENTS.md
- [ ] SUCCESS_METRICS.md
- [ ] Scaffold repo (pyproject, uv venv, src layout, frontend, tests, .gitignore, .env.example)
- [ ] First vertical slice: repo input → agents → tools → persisted state → evidence report (end-to-end, local)

## Phase One/Two — architecture (Dec 21–22)
- [ ] ARCHITECTURE.md (layers A–H, agent contracts, DB model, Mermaid diagrams)
- [ ] Model-provider abstraction + offline-first adapter (optional Ollama/OpenRouter/NIM)
- [ ] Orchestration engine: DAG workflow, dependencies, checkpoints, retries, timeouts, approval gates

## Phase Three — multi-agent runtime (Dec 22–23)
- [ ] Specialist agents: repository inspector, static analyzer, test runner, dependency auditor, remediation proposer, independent verifier, release decision agent
- [ ] Tool registry: read-only default, write requires authorization, audit logging
- [ ] Structured handoffs + completion contracts; deterministic validation of outputs

## Phase Four/Five — model strategy & differentiation (Dec 24–25)
- [ ] Proof-carrying execution records (evidence refs, validation results, statuses: proposed/executed/verified/rejected/awaiting-approval/failed)
- [ ] Independent verification layer (deterministic checks separate from model judgment)
- [ ] Checkpointing, resume, execution replay (no repeated side effects)
- [ ] Risk-aware human approval gates

## Phase Six — security (Dec 25–26)
- [ ] Threat model + SECURITY.md
- [ ] AuthN/AuthZ, workspace isolation, input validation, secret scan, path-traversal/archive defenses
- [ ] Sandbox policy: static analysis only if no safe sandbox (document truthfully)

## Phase Seven — product experience (Dec 26–27)
- [ ] Frontend: landing, workspace, new execution, orchestration view, evidence explorer, timeline, final report, approvals — backed by real DB state
- [ ] API contracts + health checks

## Phase Eight — testing & evaluation (Dec 27–28)
- [ ] Unit, integration, end-to-end tests (pytest)
- [ ] Adversarial/failure suite (18 scenarios from playbook)
- [ ] Evaluation fixtures (synthetic test projects) + metrics log

## Phase Nine/Ten — performance & deployment (Dec 28–29)
- [ ] Concurrency limits, duplicate-job prevention, cancellation correctness
- [ ] Deploy working product; health check; smoke test primary workflow on live URL
- [ ] Production logs inspected, no secrets exposed

## Phase Eleven — hardening (Dec 29–30)
- [ ] Full test suite green; fix regressions; DB integrity check
- [ ] README, ARCHITECTURE.md, SECURITY.md, TESTING.md, THIRD_PARTY_NOTICES.md, KNOWN_LIMITATIONS.md finalized
- [ ] Screenshots, Devpost copy, walkthrough video (3–5 min, real deployed product)

## Phase Twelve — judge review & submission (Dec 30–31)
- [ ] JUDGE_REVIEW.md (five reviewer personas), implement highest-value corrections
- [ ] Clean-install verification + production smoke test
- [ ] Devpost submission (human eligibility/team confirmation = manual step)
- [ ] FINAL STATUS: SUBMISSION READY / WITH DISCLOSED LIMITATIONS / NOT READY

## Definition of Done (acceptance contract)

Live URL tested; primary workflow passes on deployment; tests green; no hardcoded secrets; evidence accessible; human approval gates work; docs complete; submission before 21:45 MMT on 2026-12-31.
