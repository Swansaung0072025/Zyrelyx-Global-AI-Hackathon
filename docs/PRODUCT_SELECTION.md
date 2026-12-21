# Product Selection — Phase One

**Decided:** 2026-12-21 | Zyrex Global AI Hackathon 2026 | Decision recorded before any implementation

## Candidate concepts evaluated

Six candidates scored 1–10 on ten criteria. Weights reflect the official rubric (architecture 35%, innovation 25%, utility 25%, demo 15%) plus feasibility under this environment (offline-first, no Docker, no model API keys, 8 GB RAM, 25 GB disk).

| # | Concept | One-line |
|---|---|---|
| C1 | **ProofGrid** (selected) | Proof-carrying release-readiness platform: agents inspect code, run deterministic checks, produce evidence, independent verifier decides release readiness |
| C2 | Autonomous infrastructure incident diagnosis & recovery | Watches logs/metrics, diagnoses incidents, proposes and applies remediations |
| C3 | Enterprise document processing & approval automation | Ingests unstructured docs, extracts, routes for human approval, creates audit trail |
| C4 | Autonomous data quality & reconciliation | Compares datasets, finds mismatches, proposes fixes, verifies reconciliation |
| C5 | Agent reliability / evaluation & monitoring infrastructure | Evaluates agent runs, traces failures, scores reliability, regression alerts |
| C6 | Security patching automation | Scans deps, proposes patches, verifies fixes (subset of C1 scope) |

## Weighted selection matrix

Criteria weights: originality 3, technical depth 4, multi-agent necessity 3, problem severity 3, commercial viability 2, demonstrability 3, implementation difficulty 3, deployment feasibility 2, model/API cost 2, verifiable evidence 3. Max = 280.

| Criterion (wt) | C1 ProofGrid | C2 Incident | C3 Docs | C4 Data quality | C5 Eval/monitoring | C6 Sec patching |
|---|---|---|---|---|---|---|
| Originality 3 | 8 → 24 | 6 → 18 | 5 → 15 | 6 → 18 | 7 → 21 | 6 → 18 |
| Technical depth 4 | 9 → 36 | 7 → 28 | 5 → 20 | 6 → 24 | 7 → 28 | 6 → 24 |
| Multi-agent necessity 3 | 9 → 27 | 8 → 24 | 4 → 12 | 6 → 18 | 7 → 21 | 5 → 15 |
| Problem severity 3 | 7 → 21 | 8 → 24 | 6 → 18 | 7 → 21 | 6 → 18 | 7 → 21 |
| Commercial viability 2 | 7 → 14 | 6 → 12 | 7 → 14 | 7 → 14 | 7 → 14 | 7 → 14 |
| Demonstrability 3 | 9 → 27 | 7 → 21 | 8 → 24 | 7 → 21 | 6 → 18 | 7 → 21 |
| Implementation difficulty 3 | 6 → 18 | 5 → 15 | 8 → 24 | 7 → 21 | 7 → 21 | 7 → 21 |
| Deployment feasibility 2 | 8 → 16 | 4 → 8 | 8 → 16 | 7 → 14 | 7 → 14 | 6 → 12 |
| Model/API cost 2 | 9 → 18 | 6 → 12 | 8 → 16 | 7 → 14 | 8 → 16 | 6 → 12 |
| Verifiable evidence 3 | 10 → 30 | 6 → 18 | 7 → 21 | 8 → 24 | 7 → 21 | 8 → 24 |
| **Weighted total /280** | **231 (82.5%)** | **180 (64%)** | **180 (64%)** | **189 (67%)** | **192 (69%)** | **182 (65%)** |

## Decision: ProofGrid

**Selected: C1 — ProofGrid, proof-carrying agent execution for release-readiness engineering.**

### Why ProofGrid maximizes expected competition performance

1. **Rubric alignment:** Directly targets the two heaviest categories — technical architecture (genuine multi-agent orchestration, durable state, evidence records, deterministic validation) and innovation (proof-carrying completion: an agent cannot claim done without inspectable evidence).
2. **Environment fit:** Deterministic by design — works fully offline with no model API keys, no Docker, SQLite. Model use is optional/advisory (Ollama local or OpenRouter/NIM if keys appear later), matching the resource inventory.
3. **Reusable foundation:** CEIT-Agentic-Systems-Lab `shared/` agent runtime (Tool/FunctionTool schema validation, ExecutionLog append-only record, model-provider adapter) transfers directly; disclosed as prior own work in THIRD_PARTY_NOTICES.md.
4. **Real utility & demo clarity:** Concrete user (engineering teams shipping software), concrete problem (release uncertainty, unverified agent claims), functional workflow (repo → plan → agents → checks → evidence → release decision), authentic execution evidence for judges to inspect.
5. **Scope control:** Smallest genuinely useful agent set (inspector, analyzer, tester, dependency auditor, verifier, release decision) — coherent product, not an incomplete framework.

### Explicit rejections

- C2/C4/C6: strong but need sandboxed execution or live data connections — deployment risk in this window; partially absorbed into ProofGrid's tool set.
- C3: multi-agent necessity is weak (mostly one extraction pipeline); scores low on the largest rubric category.
- C5: valuable but meta — harder to demonstrate concrete user workflow to judges in 5 minutes.

### Risks accepted

- No live model provider: all primary flows must work with deterministic code; model integration is additive, not load-bearing (documented in KNOWN_LIMITATIONS.md until verified).
- Deployment target to be confirmed (wrangler/Cloudflare authenticated; fallback = document exact blocker per playbook).
