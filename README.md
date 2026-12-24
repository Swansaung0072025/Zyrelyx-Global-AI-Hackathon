# ProofGrid

Proof-carrying agent execution platform for autonomous release-readiness engineering.

An AI agent must not claim "done" from a model response alone. Every consequential action produces inspectable evidence, passes deterministic validation, and becomes part of a persistent execution record. An independent verifier re-checks every critical claim — the generator is never its own validator.

Built for the Zyrelyx Global AI Hackathon 2026 (build window Dec 1–31, 2026; deadline Dec 31, 2026, 9:45 PM Myanmar time).

## Status

- **Working vertical slice**, verified in this build environment: 40 tests pass, 10/10 evaluation scenarios pass, smoke test passes, and the UI flow (one-click clean and defective demos, workflow history, evidence, events) was run in a real browser.
- **Shared-key access gate.** Set `PROOFGRID_ACCESS_KEY` to require HTTP Basic auth (user `proofgrid`, password = key) or the `X-ProofGrid-Key` header on every route except `/health`. With `APP_ENV=production`, the app refuses to start without a key. There are still no per-user accounts (see Security).
- **Active workflow limit.** `PROOFGRID_MAX_WORKFLOWS` (default 5) caps active workflows (pending, running, blocked). Extra creates return HTTP 429.
- **Per-IP rate limit.** `PROOFGRID_RATE_LIMIT_PER_MINUTE` (default 120) caps each client IP to 120 requests per 60 seconds on every route except `/health`. Extra requests return HTTP 429 with `Retry-After`. It runs before the key check, so wrong-key guesses count. Counters are in memory, so one instance only.
- **Live public URL (temporary tunnel).** `https://vegetables-examinations-mit-browser.trycloudflare.com` serves the app with production settings (access gate on, `PROOFGRID_DEMO_MODE=0`, approval gate active). It is a Cloudflare quick tunnel from this build VM, so it stays up only while the VM process runs. `public_smoke_test.py` passed all checks against it on 2026-12-24. The access key is not in the repository. For durable hosting, use `render.yaml` (Render Blueprint needs your account and a paid disk plan); steps are in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).
- **Walkthrough video.** `proofgrid-walkthrough-final.mp4` (2:10, 1920x1080, H.264) shows the current UI: clean demo, approval gate, evidence hashes, events, defective demo, history. The older `proofgrid-walkthrough.mp4` showed a different product and was removed. See [docs/VIDEO_PLAN.md](docs/VIDEO_PLAN.md).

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

For a public URL, set `PROOFGRID_ACCESS_KEY` to a long random value and `APP_ENV=production`. Judges then use HTTP Basic auth: user `proofgrid`, password = the key. API clients can send `X-ProofGrid-Key: <key>` instead. Locally, leave the key empty to turn the gate off. The home page has two one-click demo buttons (clean fixture → `release_ready`, defective fixture → `blocked`) and a workflow history list.

## Deploy

The repository includes `render.yaml` for Render. It creates one Python web service with a 1 GB persistent disk at `/var/data`, production settings, a generated access key, and `/health` as the health check. Deploy steps and exact public smoke-test commands are in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). The Render deploy itself needs your Render account and a paid disk plan, so it was not run in this build VM. A temporary public URL is live through a Cloudflare quick tunnel from the build VM (see Status and `docs/DEPLOYMENT.md`).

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
.venv/bin/python -m pytest tests -q -p no:warnings   # 40 tests
.venv/bin/python evaluation/run_eval.py              # 10 real scenarios -> results.jsonl
.venv/bin/python smoke_test.py                       # end-to-end smoke test
```

Last verified run in this environment (Linux, 2 vCPU, 4 GB RAM, Python 3.12.3):

- `pytest` (2026-12-24): 40 passed, 0 failed (includes access gate, active workflow limit, per-IP rate limit, and workflow history tests)
- `evaluation/run_eval.py`: 10/10 scenarios passed (clean → `release_ready`; defective → `blocked`; prompt injection → `blocked`; archive traversal / outside-root / corrupt archive / invalid path rejected; approval gate blocks then resumes; reject fails the workflow)
- `smoke_test.py`: all checks passed
- `ruff check src/ tests/` (ruff 0.17.8, 2026-12-24): `All checks passed!`; GitHub Actions CI run 51495507318 on commit `2c7f8aa` passed lint, security, and tests on Python 3.10–3.14
- HTTP check with `PROOFGRID_ACCESS_KEY` set (2026-12-24): `/health` 200 without key; `/agents`, `/workspaces`, `/` 401 without key; 200 with header or Basic auth
- Public URL check (2026-12-24): `public_smoke_test.py` passed all 8 check groups against `https://vegetables-examinations-mit-browser.trycloudflare.com`; gate codes `200`, `401`, `200`, `200`; `/health` also loaded in the Freebuff cloud browser (external to the VM)
- Browser check (2026-12-24): one-click clean demo → `release_ready`, one-click defective demo → `blocked`, 7 tasks each, history list shows both runs and opens a past run
- Walkthrough video (2026-12-24): `proofgrid-walkthrough-final.mp4` recorded from the running app and verified by decoding and inspecting frames
- Live HTTP run on port 3000: clean workflow ~3.5 s, 12 evidence artifacts, 17 events

## Documentation

| Document | Description |
|----------|-------------|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Architecture, agents, orchestration, data model |
| [docs/SECURITY.md](docs/SECURITY.md) | Threat model and what is / is not implemented |
| [docs/TESTING.md](docs/TESTING.md) | How to run tests and the evaluation harness |
| [docs/THIRD_PARTY_NOTICES.md](docs/THIRD_PARTY_NOTICES.md) | External and reused-component disclosures |
| [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) | Honest limits of this build |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Public URL, Render Blueprint, quick tunnel and public smoke test |
| [docs/VIDEO_PLAN.md](docs/VIDEO_PLAN.md) | Walkthrough video: what was recorded, how, and how to re-record |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Key design decisions |
| [docs/BUILD_LOG.md](docs/BUILD_LOG.md) | Build timeline |
| [docs/PRODUCT_SELECTION.md](docs/PRODUCT_SELECTION.md) | Product decision matrix |
| [docs/JUDGE_REVIEW.md](docs/JUDGE_REVIEW.md) | Self-review against the rubric (not real judges) |
| [docs/DEVPOST.md](docs/DEVPOST.md) | Submission copy |

## Security Note

This is a single-user demo build with a **shared-key access gate**, not user accounts. When `PROOFGRID_ACCESS_KEY` is set, every route except `/health` requires HTTP Basic auth (user `proofgrid`, password = key) or the `X-ProofGrid-Key` header; wrong or missing keys get 401. `APP_ENV=production` without a key stops the app at startup. Anyone with the shared key can use the whole API. A per-IP rate limit (`PROOFGRID_RATE_LIMIT_PER_MINUTE`, default 120 per minute) limits abuse. Active workflows are capped by `PROOFGRID_MAX_WORKFLOWS`. It binds to localhost by default. Input is restricted (allowed source roots, zip-only uploads with generated file names, archive traversal/bomb checks, no shell strings). See [docs/SECURITY.md](docs/SECURITY.md).

## Third-Party Disclosures

External dependencies: FastAPI, Starlette, Uvicorn, Pydantic, SQLAlchemy, Alembic, httpx, python-multipart, pytest.
Reused prior own work (disclosed, generic infrastructure only): CEIT-Agentic-Systems-Lab agent-runtime patterns.
See [docs/THIRD_PARTY_NOTICES.md](docs/THIRD_PARTY_NOTICES.md).

## License

MIT. See [LICENSE](LICENSE).
