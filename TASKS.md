# ProofGrid — Tasks

State after the 2026-12-24 session (verified on Linux VM, Python 3.12.3).

## Done and verified
- [x] Phase Zero docs: ENVIRONMENT_AUDIT, RESOURCE_INVENTORY, EXISTING_PROJECT_ASSESSMENT
- [x] Product decision: PRODUCT_SELECTION, COMPETITOR_AND_DIFFERENTIATION, PRODUCT_REQUIREMENTS, SUCCESS_METRICS
- [x] Architecture: DAG engine, checkpoints, retries, timeouts, cancellation, approval gate with resume
- [x] 7 specialist agents, 8 deterministic tools, tool registry with authorization
- [x] Independent verifier (generator ≠ validator) and release decision agent
- [x] Evidence files with SHA-256 hashes; append-only JSONL log
- [x] Events table + `GET /workflows/{id}/events`; frontend timeline shows real events
- [x] Frontend intake form visible; errors shown; approval buttons wired
- [x] Approval gate: blocks, persists `blocked`, resumes on approve without re-running decided tasks; reject fails the workflow
- [x] Security: upload filename handling, allowed source roots, safe zip extraction, CORS same-origin default
- [x] Shared-key access gate (`PROOFGRID_ACCESS_KEY`, Basic auth or `X-ProofGrid-Key`); production refuses to start without a key
- [x] `PROOFGRID_MAX_WORKFLOWS` enforced (active workflows; HTTP 429 over the cap)
- [x] Per-IP rate limit (`PROOFGRID_RATE_LIMIT_PER_MINUTE`, default 120/min; `/health` exempt; HTTP 429 + `Retry-After`; runs before the key check; `PROOFGRID_TRUST_PROXY_HEADERS`)
- [x] One-click clean and defective demo buttons on the home page
- [x] Workflow history list + `GET /workflows` + View past run
- [x] Schema created on startup and by `cli db init`
- [x] Test DB isolation: unique temp DB per test, stale WAL/SHM removed
- [x] 40 pytest tests pass; 10/10 evaluation scenarios pass; smoke test passes
- [x] HTTP end-to-end verified with gate on and off; browser run verified with refreshed screenshots
- [x] Docs corrected to match the code (`VIDEO_PLAN.md` rewritten; stale tunnel URL removed)
- [x] CI lint gate active (`uvx ruff check src/ tests/`, no `|| true`); 91 findings fixed, 0 findings on ruff 0.17.8; pushed as `2c7f8aa` and CI run 51495507318 passed lint, security, and tests on Python 3.10–3.14
- [x] PR #1 merged into `main` (2026-12-24, `main` at `bbe1700`)
- [x] Render Blueprint (`render.yaml`: production env, `/var/data` disk, generated key), configurable `PROOFGRID_DATA_DIR`, `public_smoke_test.py`, and exact steps in `docs/DEPLOYMENT.md`

## Not done (manual or external)
- [ ] Public deployment (config ready; needs Render account). Preview is private to the signed-in owner. Netlify URL returned 404 on 2026-12-24.
- [ ] Walkthrough video: file exists, not re-recorded or watched, not uploaded
- [ ] Devpost submission
- [ ] Eligibility and team confirmation
- [ ] Optional: per-user accounts, container sandbox, GitHub/CI integration, model provider integration
