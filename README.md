# ProofGrid

Proof-carrying agent execution platform for the Zyrex Global AI Hackathon 2026.

An autonomous release-readiness engineering platform: specialist agents inspect a
project, run deterministic checks, and produce evidence that passes independent
validation before any release decision is made. No agent may claim "done" from a
model response alone.

## Status

In development for the Dec 1–31, 2026 build window. Submission deadline:
2026-12-31 21:45 Myanmar time (UTC+06:30).

## Quick start (local)

```bash
# 1. Create venv and install dependencies
uv venv
. .venv/bin/activate          # Git Bash: source .venv/bin/activate
uv pip install -e .

# 2. Configure (copy example; never commit real values)
cp .env.example .env

# 3. Initialize database
proofgrid db init

# 4. Run the server
uvicorn proofgrid.api.app:app --reload --port 8000

# 5. Open http://127.0.0.1:8000
```

## Architecture summary

- **Backend:** FastAPI + SQLAlchemy/SQLite (Alembic migrations)
- **Frontend:** Vanilla HTML/JS single-page app (no build step)
- **Agents:** Repository inspector, static analyzer, test executor, dependency auditor, remediation proposer, independent verifier, release decision agent
- **Orchestration:** Typed DAG workflow engine with checkpoints, retries, timeouts, and human approval gates
- **Core innovation:** Proof-carrying execution — every result links to evidence; an independent verifier re-checks critical claims; statuses are proposed/executed/verified/rejected/awaiting-approval/failed

## Model strategy

Offline-first. The deterministic core (compile, test, dependency audit, static checks) never calls a model. Model use is optional and replaceable (Ollama local, OpenRouter, NVIDIA NIM) for planning/summarization only; it never substitutes for validation.

## Repository layout

```
proofgrid/
├── docs/                   # Phase Zero–Three decision records
├── src/proofgrid/          # Python application
│   ├── api/                # FastAPI routes + contracts
│   ├── agents/             # Specialist agents + base contracts
│   ├── core/               # Config, events, execution log
│   ├── db/                 # SQLAlchemy models + session
│   ├── orchestration/      # DAG engine, state machine, approvals
│   ├── tools/              # Tool registry + built-in tools
│   └── validation/         # Deterministic validators
├── frontend/               # Static UI (HTML/JS)
├── tests/                  # pytest suite
├── evaluation/fixtures/    # Synthetic test projects
├── evaluation/results.jsonl
├── .env.example
├── .gitignore
├── pyproject.toml
└── README.md
```

## Third-party disclosures

FastAPI, SQLAlchemy, Pydantic, uvicorn, httpx, pytest, python-multipart (Python packages); CEIT-Agentic-Systems-Lab `shared/` agent-runtime patterns (prior own work, reused with attribution). Full list in `docs/THIRD_PARTY_NOTICES.md` before submission.

## License

Internal competition build. No license implied.
