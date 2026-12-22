# ProofGrid — Judge's Cheat Sheet

## One-sentence summary

ProofGrid is an autonomous release-readiness platform where AI agents cannot claim "done" from a model response alone — every action produces inspectable evidence, passes deterministic validation, and is independently verified before any release decision.

## The problem

AI agents increasingly claim work is complete based on convincing text alone. There's no inspectable record linking a claim to supporting evidence, and no independent validation before release. Teams ship defects they can't trace.

## The solution

A user submits a software project (folder or ZIP). Seven specialist agents inspect it, run real deterministic checks, and produce evidence. An independent verifier re-checks every critical claim. The system issues a machine-verifiable release decision: **release_ready** or **blocked**.

## The seven specialist agents

| Agent | What it does | Tools |
|---|---|---|
| repository_inspector | Inventories all project files | project_inspect, read_file |
| static_analyzer | Compile-checks every .py file + scans for secrets | python_compile, secret_scan |
| test_executor | Runs the real pytest suite with actual output | run_pytest |
| dependency_auditor | Audits imports vs installed packages | dependency_audit |
| remediation_proposer | Creates advisory unified diffs (never applies) | read_file, generate_diff |
| independent_verifier | Re-runs every critical check independently | python_compile, run_pytest, dependency_audit, secret_scan |
| release_decision | Aggregates verdicts into release decision | (none — aggregates evidence) |

## Proof-carrying execution (the innovation)

Every task has a status: `proposed` → `executed` → `verified` / `rejected` / `awaiting_approval` / `failed`

An agent cannot mark a task complete from a model response alone. Every result links to evidence with SHA-256 content hashes. The independent verifier (agent #6) is a different agent from the generator — generator is never its own validator.

## Human approval gate

Release publish requires explicit human approval. The workflow blocks until approved or rejected. Rejected paths are recorded honestly.

## Live demo

- **URL:** https://pontiac-cool-normally-equivalent.trycloudflare.com (ephemeral Cloudflare tunnel; works while local server runs)
- **Repository:** https://github.com/Swansaung0072025/Zyrelyx-Global-AI-Hackathon.git
- **Video:** 3-minute walkthrough (proofgrid-walkthrough.mp4)

## Test results

| Suite | Tests | Passed | Failed |
|---|---|---|---|
| Full suite | 19 | 19 | 0 |
| End-to-end (clean fixture) | → release_ready | ✅ | — |
| End-to-end (defective fixture) | → blocked | ✅ | — |

## Tech stack

Python 3.15, FastAPI, SQLAlchemy/SQLite, Alembic, Pydantic, uvicorn, pytest; vanilla HTML/JS; uv.

## Honest limitations

- No live model provider by default (deterministic core works offline)
- No container/VM sandbox (process isolation only)
- Single-user demo workspace
- No live data connectors (intake is local path or ZIP)
- Deployment target pending account authorization

## Rubric alignment

| Criterion | Weight | How ProofGrid addresses it |
|---|---|---|
| Technical Architecture | 35% | Genuine multi-agent orchestration, durable state, evidence records, deterministic validation |
| Innovation | 25% | Proof-carrying execution — structural property, not a feature veneer |
| Real-World Utility | 25% | Concrete user (engineering teams), concrete problem (release uncertainty), functional workflow |
| Execution & Demo Clarity | 15% | Live URL, working API, real evidence, video walkthrough |
