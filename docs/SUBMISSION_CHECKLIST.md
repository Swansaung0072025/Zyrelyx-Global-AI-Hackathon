# ProofGrid — Devpost Submission Checklist

Follow these steps in order. All copy-paste text is ready below.

## Prerequisites

- [ ] You have a Devpost account
- [ ] You're a student at YTU (eligible for the hackathon)
- [ ] You have access to this computer (Proofgrid is running locally)
- [ ] All files are in `C:\Users\NYAN SWAN SAUNG\proofgrid\`

## Step 1: Push code to GitHub ✅ (Already done)

Code is already pushed to:
https://github.com/Swansaung0072025/Zyrelyx-Global-AI-Hackathon.git

Latest commit: e0af9cf

## Step 2: Upload video to YouTube

1. Go to YouTube Studio (studio.youtube.com)
2. Click "Create" → "Upload videos"
3. Select: `C:\Users\NYAN SWAN SAUNG\proofgrid\proofgrid-walkthrough.mp4`
   - Duration: ~3 minutes (178 seconds)
   - Shows: ProofGrid running, real API calls, evidence hash verification, approval gate approve/reject
4. Title: "ProofGrid — Proof-Carrying Agent Execution Platform (Zyrex Global AI Hackathon 2026)"
5. Description: Copy the "About the project" text from Step 4 below
6. Set visibility: Public
7. Copy the YouTube URL — you'll need it in Step 4

## Step 3: Upload thumbnail to Devpost

1. File: `C:\Users\NYAN SWAN SAUNG\proofgrid\proofgrid-thumbnail.png`
   - Size: 215 KB PNG (under 5 MB limit)
   - Dimensions: 782×461 (≈3:2 ratio)
   - Shows: ProofGrid shield logo, tagline, hackathon label

## Step 4: Fill in Devpost submission

Go to Devpost and start a new submission for "Zyrex Global AI Hackathon 2026".

### Elevator pitch / Tagline
```
Release-readiness you can verify, not just believe.
```

### About the project (Project Story)
Copy this entire Markdown block:

```
# ProofGrid

## Inspiration

AI agents increasingly claim work is "done" based on a convincing model response alone. There is no inspectable record linking a claim to the evidence that supports it, and no independent validation before release. I wanted to build a system where an agent cannot mark a task complete merely because it generated plausible text — it must produce evidence and pass deterministic validation.

## Problem Statement

Engineering teams and autonomous agents ship code with no traceable record of what was actually checked. Model-generated summaries are not evidence. A dashboard that animates "agent activity" is not execution. Judges, users, and stakeholders cannot distinguish real work from a convincing transcript.

## Solution

ProofGrid is a proof-carrying agent execution platform for release-readiness engineering. A user submits a project (folder or ZIP). Specialist agents inspect it, run real deterministic checks (compile, test suite, dependency audit, secret scan), and produce evidence. An independent verifier re-checks every critical claim. The system issues a machine-verifiable release decision: `release_ready` or `blocked`, with conditions and evidence links.

## How It Works

1. User supplies a project path or ZIP archive through the UI.
2. The project is copied into an isolated workspace; archives are safety-checked (zip bomb, path traversal) before extraction.
3. The orchestrator builds a typed DAG: repository inspection → static analysis, test execution, dependency audit (parallel) → remediation proposals → independent verification → release decision.
4. Every agent call logs inputs, outputs, status, and evidence references to an append-only execution log and SQLite database.
5. The independent verifier (a different agent) re-runs the checks; generator is never its own validator.
6. The release decision agent aggregates verified verdicts into release_ready / blocked with conditions.
7. Release publish requires an explicit human approval gate; rejected or failed paths are recorded honestly.
8. The evidence explorer lets anyone download artifacts and verify SHA-256 content hashes.

## Technical Architecture

Single-process Python backend (FastAPI + SQLAlchemy/SQLite, Alembic migrations) and a vanilla-JS frontend reflecting real database state. Layers: API, orchestration engine (DAG with checkpoints, retries, timeouts, cancellation, resume), agent runtime (schema-validated handoffs and completion contracts), tool registry (read-only by default, authorization for writes), deterministic tools, evidence storage, observability event log.

## AI / Model Integration

Foundation models are optional and advisory. The deterministic core (compile, test, dependency audit, secret scan) never calls a model. Optional providers (local Ollama, OpenRouter, NVIDIA NIM) are configured through environment variables only; no API keys are bundled. Model output is never accepted as proof of completion.

## Multi-Agent Orchestration Details

Seven specialist agents, each with a defined identity, input/output schema, permitted tools, permissions, timeout, budget, and success conditions:

1. **repository_inspector** — file inventory and key-file samples
2. **static_analyzer** — per-file Python compile check + hardcoded-secret scan
3. **test_executor** — real pytest run capturing actual output
4. **dependency_auditor** — imports vs installed packages, requirements.txt consistency
5. **remediation_proposer** — advisory unified diffs (never applies changes)
6. **independent_verifier** — re-runs every critical check independently (generator ≠ validator)
7. **release_decision** — aggregates verdicts into a machine-verifiable release decision

Handoffs carry task_id, agents, objective, inputs, constraints, tools, expected schema, dependencies, success conditions, deadline, and budget; the receiver validates before executing.

## Challenges Encountered

- Building the verification loop (generator ≠ validator) within a 10-day window on a constrained machine (8 GB RAM, no Docker, no model API keys).
- Making resume safe: completed tasks are never re-executed on resume; side effects are not repeated.
- Choosing offline-first deterministic design so every flow works without credentials.

## What Makes It Innovative

Proof-carrying execution as a structural property: a task is complete only when its defined completion checks pass and an independent verifier confirms the evidence. The orchestrator never confuses proposed work with executed work.

## Real-World Applications

Engineering teams verifying pull requests before merge, CI gatekeeping with evidence, auditable agent-assisted coding, release compliance in regulated environments.

## Future Development

Multi-tenant workspaces, GitHub app/webhooks, CI integration, container-isolated test execution, model-assisted remediation drafting, usage-based pricing.

## Technology Stack

Python 3.15, FastAPI, SQLAlchemy, Alembic, Pydantic, uvicorn, pytest; vanilla HTML/JS; uv.

Third-party disclosures: FastAPI, Starlette, Uvicorn, Pydantic, SQLAlchemy, Alembic, httpx, python-multipart, pytest; plus disclosed reuse of generic infrastructure patterns from CEIT-Agentic-Systems-Lab (prior own work, not competition-core).
```

### Built with (tags — add one at a time)
- Python
- FastAPI
- SQLAlchemy
- SQLite
- Alembic
- Pydantic
- Uvicorn
- pytest
- JavaScript
- HTML
- CSS
- uv
- GitHub
- Cloudflare

### Try it out links

| URL | Description |
|---|---|
| https://github.com/Swansaung0072025/Zyrelyx-Global-AI-Hackathon.git | Source code repository |
| https://pontiac-cool-normally-equivalent.trycloudflare.com | Live demo (works while local server is running) |

### Image gallery

Upload: `C:\Users\NYAN SWAN SAUNG\proofgrid\proofgrid-thumbnail.png`

### Video demo link

Paste your YouTube URL from Step 2.

## Step 5: Submit

Click "Submit" on Devpost before **9:45 PM Myanmar time on December 31, 2026**.

**Recommended:** Finish by 6:45 PM Myanmar time for a 3-hour buffer.

## Step 6: Verify

- [ ] Devpost submission page loads
- [ ] All links work (GitHub, YouTube, live demo)
- [ ] Thumbnail displays correctly
- [ ] Video plays correctly
- [ ] Submission confirms successfully

## Files reference

| File | Location | Purpose |
|---|---|---|
| Source code | `C:\Users\NYAN SWAN SAUNG\proofgrid\src\proofgrid\` | Main application |
| Tests | `C:\Users\NYAN SWAN SAUNG\proofgrid\tests\` | 19 tests, all passing |
| Smoke test | `C:\Users\NYAN SWAN SAUNG\proofgrid\smoke_test.py` | One-command verification |
| Video | `C:\Users\NYAN SWAN SAUNG\proofgrid\proofgrid-walkthrough.mp4` | 3-min walkthrough |
| Thumbnail | `C:\Users\NYAN SWAN SAUNG\proofgrid\proofgrid-thumbnail.png` | Devpost thumbnail |
| Docs | `C:\Users\NYAN SWAN SAUNG\proofgrid\docs\` | Architecture, security, testing, etc. |
| Deployment | `C:\Users\NYAN SWAN SAUNG\proofgrid\deploy.sh` | One-command deploy |

## Need help?

The code, video, thumbnail, and all documentation are committed to GitHub at:
https://github.com/Swansaung0072025/Zyrelyx-Global-AI-Hackathon.git

All 19 tests pass. The smoke test verifies everything works:
```bash
cd C:\Users\NYAN SWAN SAUNG\proofgrid
PYTHONPATH=src .venv/Scripts/python.exe smoke_test.py
```
