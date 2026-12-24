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
- [x] Public URL live through a Cloudflare quick tunnel: `https://vegetables-examinations-mit-browser.trycloudflare.com` (production settings, gate on, demo mode 0); `/health` 200, gate codes 200/401/200/200; `public_smoke_test.py` passed all 8 groups; `/health` loaded externally in the Freebuff cloud browser
- [x] Old `proofgrid-walkthrough.mp4` inspected frame by frame: it showed a different product (Windows desktop app "Buddy agent harness for Ple") and was removed
- [x] New `proofgrid-walkthrough-final.mp4`: 2:10, 1920x1080, H.264, recorded from the running app with Playwright (clean demo → approval gate → approve → release_ready, evidence hashes, events, defective demo → blocked, history, View); decoded and frame-inspected
- [x] Official Devpost rules checked (eligibility, team size, deliverables, build window, disclosures, judging weights); record in `docs/DEVPOST.md`
- [x] PR #1 merged into `main` (2026-12-24, `main` at `bbe1700`)
- [x] Render Blueprint (`render.yaml`: production env, `/var/data` disk, generated key), configurable `PROOFGRID_DATA_DIR`, `public_smoke_test.py`, and exact steps in `docs/DEPLOYMENT.md`
- [x] VM-restart recovery helper: `scripts/restart_public.sh` (starts the production server and a quick tunnel, writes the new URL, runs `public_smoke_test.py`; syntax-checked; not run, so the current public URL stays stable)

## Not done (manual or external)
- [ ] Submit on Devpost (needs the participant's account and explicit authorization); copy is ready in `docs/DEVPOST.md`
- [ ] Send the shared access key to judges privately (key is at `.local-deploy/access-key.txt` on the build VM, not in the repo)
- [ ] Durable hosting for the judging window: the quick tunnel dies if the VM stops; Render Blueprint (`render.yaml`) needs the participant's account and a paid disk plan. Cloudflare checked 2026-12-24: no zone on the account (no named-tunnel hostname), Containers need a paid plan and have ephemeral disk
- [ ] YouTube upload of the verified video (needs the participant's account); the file is in the repo
- [ ] Confirm eligibility and team (student, above legal age of majority, country, solo or team up to 4)
- [ ] Optional: per-user accounts, container sandbox, GitHub/CI integration, model provider integration
