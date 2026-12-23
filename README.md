# ProofGrid

Proof-carrying agent execution platform for autonomous release-readiness engineering.

An AI agent must not claim "done" from a model response alone. Every consequential action produces inspectable evidence, passes deterministic validation, and becomes part of a persistent execution record. An independent verifier re-checks every critical claim — the generator is never its own validator.

Built for the Zyrelyx Global AI Hackathon 2026 (build window Dec 1–31, 2026; deadline Dec 31, 2026, 9:45 PM Myanmar time).

## Status

- **Working vertical slice**, verified in this build environment: 27 tests pass, 10/10 evaluation scenarios pass, smoke test passes, and a full workflow was run through the UI in a real browser.
- **Local single-user demo.** There is no login in this build (see Security). Do not expose it to the internet without an authenticating reverse proxy.
- **Public hosting is not done.** The app runs on the build VM and in the Freebuff Browser preview panel. A stable public URL needs a hosting account (manual step).

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/Swansaung0072025/Zyrelyx-Global-AI-Hackathon.git
cd Zyrelyx-Global-AI-Hackathon

# 2. Create a virtual environment and install dependencies
python3 -m venv .venv
.venv/bin/pip install -e .

# 3. Configure (copy the example; never commit real values)
cp .env.example .env

# 4. Start the server (creates the SQLite schema on first start)
.venv/bin/python -m uvicorn proofgrid.api.app:app --host 127.0.0.1 --port 8137

# 5. Open http://127.0.0.1:8137
```

On Windows use `.venv\Scripts\python.exe` in place of `.venv/bin/python`.
`./deploy.sh 8137` does steps 2–4 for you.

By default, project intake accepts only paths under `evaluation/fixtures` and `data/uploads` (plus uploaded `.zip` files). Set `PROOFGRID_ALLOWED_SOURCE_ROOTS` to add your own project folders.

## What ProofGrid Does

| Step | Agent | What Happens |
|------|-------|-------------|
| 1. Submit | — | User provides a project path (allowed roots) or uploads a ZIP |
| 2. Inspect | `repository_inspector` | Lists files, sizes, types, key-file samples |
| 3. Analyze | `static_analyzer` | Compile-checks every `.py` file and scans for hardcoded secrets |
| 4. Test | `test_executor` | Runs the project's real pytest suite and records actual output |
| 5. Audit | `dependency_auditor` | Compares imports with installed packages and `requirements.txt` |
| 6. Remediate | `remediation_proposer` | Produces advisory unified diffs (never writes to the project) |
| 7. Verify | `independent_verifier` | Re-runs every critical check independently (generator ≠ validator) |
| 8. Decide | `release_decision` | Issues `release_ready` or `blocked` with conditions |
| 9. Approve | human | Release publish needs explicit approval (demo mode logs auto-approval) |

## Core Innovation: Proof-Carrying Execution

Every agent result carries evidence:

- A successful test → links to the actual pytest output
- A dependency warning → links to real package metadata
- A code finding → references real files and lines
- A proposed remediation → includes a real unified diff
- A release decision → aggregates the independent verifier's verdicts

Every evidence artifact is stored as a file with a SHA-256 hash. Task statuses are
`pending`, `running`, `executed`, `verified`, `rejected`, `awaiting_approval`, `failed`, `cancelled`.
The orchestrator never treats proposed work as executed work.

## Architecture

```
User → Frontend → FastAPI API → Orchestration Engine → DAG → Specialist Agents
                                                      ↓
                                              SQLite + Event Log
                                              Evidence Artifacts (SHA-256)
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full diagram, agent contracts, and data model.

## Tests and Evaluation

```bash
.venv/bin/python -m pytest tests -q -p no:warnings   # 27 tests
.venv/bin/python evaluation/run_eval.py              # 10 real scenarios -> results.jsonl
.venv/bin/python smoke_test.py                       # end-to-end smoke test
```

Last verified run in this environment (Linux, 2 vCPU, 4 GB RAM, Python 3.12.3):

- `pytest`: 27 passed, 0 failed
- `evaluation/run_eval.py`: 10/10 scenarios passed (clean → `release_ready`; defective → `blocked`; prompt injection → `blocked`; archive traversal / outside-root / corrupt archive / invalid path rejected; approval gate blocks then resumes; reject fails the workflow)
- `smoke_test.py`: all 6 checks passed
- Live HTTP run on port 3000: clean workflow ~3.5 s, 12 evidence artifacts, 17 events

## Documentation

| Document | Description |
|----------|-------------|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Architecture, agents, orchestration, data model |
| [docs/SECURITY.md](docs/SECURITY.md) | Threat model and what is / is not implemented |
| [docs/TESTING.md](docs/TESTING.md) | How to run tests and the evaluation harness |
| [docs/THIRD_PARTY_NOTICES.md](docs/THIRD_PARTY_NOTICES.md) | External and reused-component disclosures |
| [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) | Honest limits of this build |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Key design decisions |
| [docs/BUILD_LOG.md](docs/BUILD_LOG.md) | Build timeline |
| [docs/PRODUCT_SELECTION.md](docs/PRODUCT_SELECTION.md) | Product decision matrix |
| [docs/JUDGE_REVIEW.md](docs/JUDGE_REVIEW.md) | Self-review against the rubric (not real judges) |
| [docs/DEVPOST.md](docs/DEVPOST.md) | Submission copy |

## Security Note

This is a single-user demo build with **no authentication**. Anyone who can reach the API can create workspaces and run workflows. It binds to localhost by default. Input is restricted (allowed source roots, zip-only uploads with generated file names, archive traversal/bomb checks, no shell strings), but do not put it on the public internet without an authenticating proxy.

## Third-Party Disclosures

External dependencies: FastAPI, Starlette, Uvicorn, Pydantic, SQLAlchemy, Alembic, httpx, python-multipart, pytest.
Reused prior own work (disclosed, generic infrastructure only): CEIT-Agentic-Systems-Lab agent-runtime patterns.
See [docs/THIRD_PARTY_NOTICES.md](docs/THIRD_PARTY_NOTICES.md).

## License

MIT. See [LICENSE](LICENSE).
