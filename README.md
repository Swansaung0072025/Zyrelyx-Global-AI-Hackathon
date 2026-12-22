# ProofGrid

[![Tests](https://img.shields.io/badge/tests-15%20passing-brightgreen)](https://github.com/Swansaung0072025/Zyrelyx-Global-AI-Hackathon/actions)
[![Python 3.15](https://img.shields.io/badge/python-3.15-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/fastAPI-0.115.0-green)](https://fastapi.tiangolo.com)
[![SQLite](https://img.shields.io/badge/db-sqlite-lightgrey)](https://sqlite.org)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow)](LICENSE)
[![Hackathon: Zyrelyx 2026](https://img.shields.io/badge/hackathon-Zyrelyx%202026-orange)](https://zyrelyx-global-ai-hackathon.devpost.com)

Proof-carrying agent execution platform for autonomous release-readiness engineering.

An AI agent must not claim "done" from a model response alone. Every consequential action produces inspectable evidence, passes deterministic validation, and becomes part of a persistent execution record. An independent verifier re-checks every critical claim — the generator is never its own validator.

## Status

**Built for the Zyrex Global AI Hackathon 2026** (Dec 1–31, 2026).  
**Status:** Functional vertical slice — all core flows implemented, tested, and verified.

## Quick Start (Local)

```bash
# 1. Clone the repository
git clone https://github.com/Swansaung0072025/Zyrelyx-Global-AI-Hackathon.git
cd Zyrelyx-Global-AI-Hackathon

# 2. Create virtual environment and install dependencies
uv venv
uv pip install -e . --no-deps

# 3. Configure (copy example; never commit real values)
cp .env.example .env

# 4. Initialize the database
python -m proofgrid.cli db init

# 5. Start the server
python -m uvicorn proofgrid.api.app:app --reload --port 8137

# 6. Open http://127.0.0.1:8137
```

Or use the deployment script:

```bash
./deploy.sh 8137
```

## What ProofGrid Does

| Step | What Happens |
|------|-------------|
| 1. Submit | User provides a project folder or ZIP archive |
| 2. Inspect | Repository inspector inventories all files |
| 3. Analyze | Static analyzer compile-checks every .py file and scans for secrets |
| 4. Test | Test executor runs the real pytest suite |
| 5. Audit | Dependency auditor checks imports vs installed packages |
| 6. Remediate | Remediation proposer creates advisory unified diffs |
| 7. Verify | Independent verifier re-runs every check (generator ≠ validator) |
| 8. Decide | Release decision agent issues `release_ready` or `blocked` |
| 9. Approve | Human approval gate before release publish |

## Core Innovation: Proof-Carrying Execution

Every agent result carries evidence:

- A successful test → links to actual pytest output
- A dependency warning → links to real package metadata
- A code finding → references real files and lines
- A completed remediation → includes a real unified diff
- A release approval → satisfies explicit validation conditions

**Statuses:** `proposed` → `executed` → `verified` / `rejected` / `awaiting_approval` / `failed`

An agent cannot mark a task complete from a model response alone.

## Architecture

```
User → Frontend → FastAPI API → Orchestration Engine → DAG → Specialist Agents
                                                      ↓
                                              SQLite + Event Log
                                              Evidence Artifacts
```

Seven specialist agents, each with defined identity, tools, permissions, and success conditions:
- `repository_inspector`
- `static_analyzer`
- `test_executor`
- `dependency_auditor`
- `remediation_proposer`
- `independent_verifier`
- `release_decision`

## Test Suite

```bash
PYTHONPATH=src .venv/Scripts/python.exe -m pytest tests -v
```

**15 tests passing** — unit, integration, end-to-end, and adversarial.

## Documentation

| Document | Description |
|----------|-------------|
| `ARCHITECTURE.md` | System architecture with Mermaid diagram |
| `SECURITY.md` | Threat model and controls |
| `TESTING.md` | How to run tests and evaluation |
| `THIRD_PARTY_NOTICES.md` | All external dependency disclosures |
| `KNOWN_LIMITATIONS.md` | Honest limitations and scope |
| `DECISIONS.md` | Key architectural decisions |
| `BUILD_LOG.md` | Development timeline |
| `PRODUCT_SELECTION.md` | Product decision matrix |
| `JUDGE_REVIEW.md` | Independent self-review against rubric |
| `DEVPOST.md` | Competition submission copy |

## Third-Party Disclosures

External dependencies: FastAPI, Starlette, Uvicorn, Pydantic, SQLAlchemy, Alembic, httpx, python-multipart, pytest.

Reusable prior own work (disclosed, not competition-core): CEIT-Agentic-Systems-Lab agent-runtime patterns.

See `THIRD_PARTY_NOTICES.md` for full disclosures.

## Known Limitations

- No live model provider by default (deterministic core works offline)
- No container/VM sandbox (Docker unavailable on build host)
- Single-user demo workspace (multi-tenancy is post-competition)
- No live data connectors (intake is local path or ZIP)
- Deployment target pending account authorization

See `KNOWN_LIMITATIONS.md` for details.

## License

MIT. Internal competition build.

---

**Built for the Zyrex Global AI Hackathon 2026.**  
Deadline: December 31, 2026, 9:45 PM Myanmar time (UTC+06:30).
