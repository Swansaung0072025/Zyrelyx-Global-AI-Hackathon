# ProofGrid — Build Log

**Window:** Dec 21–31, 2026 (deadline 2026-12-31 21:45 MMT)

## Dec 21 — Phase Zero & One (complete)

- Environment audit: Windows 11 MSYS2, Python 3.15.2 + uv, Node 24, git, wrangler authenticated (Cloudflare); no Docker, no model API keys, Ollama not running; 25 GB disk free
- Existing projects assessed: CEIT-Agentic-Systems-Lab (66/66 tests, shared agent-runtime patterns reusable), nexus-cf (Hono+D1+Workers reference), small Python labs
- Six product concepts scored; ProofGrid selected (82.5% weighted)
- PRODUCT_REQUIREMENTS.md, SUCCESS_METRICS.md, COMPETITOR_AND_DIFFERENTIATION.md written
- Repository scaffolded: `proofgrid/` with pyproject, alembic, src layout, frontend, tests, evaluation fixtures

## Dec 21 — Vertical slice (complete, same day)

- Tool registry + 8 deterministic tools (inspect, read, compile, pytest, dependency audit, secret scan, diff, archive safety)
- 7 specialist agents with completion contracts
- DAG orchestration engine: checkpoints, retries, timeouts, cancellation, resume, human approval gate
- FastAPI API + vanilla JS frontend
- E2E verified via live API: clean fixture → release_ready; defective → blocked with evidence-linked conditions; approval gate block → approve → release_ready; reject → failed
- 6 pytest tests pass; alembic upgrade/downgrade verified

## Dec 23 — Verification and hardening session (Linux VM, Python 3.12.3)

- Fresh install and test run: 27 tests pass, smoke test passes
- Fixed test isolation: setup called `init_engine()` with no argument and reset to the shared DB
- Fixed approval gate: `blocked` was never committed, and the "await human" branch ran after every decision; added tests for block → approve → resume and reject → failed
- Fixed fresh-start schema: `cli db init` created no tables (models not imported); app now creates schema on startup
- Security: upload filename traversal, allowed source roots for `source_path`, member-by-member zip extraction with symlink/size limits, CORS same-origin default
- Added `GET /workflows/{id}/events` backed by the `events` table; frontend timeline uses it
- Frontend: intake form was hidden by default; fixed. Layout clipped buttons; fixed. Screenshots in `docs/screenshot-*.png`
- Added `evaluation/run_eval.py` (10 real scenarios) and rewrote `evaluation/results.jsonl` as real JSONL output
- Docs corrected: README, ARCHITECTURE, SECURITY, TESTING, KNOWN_LIMITATIONS, JUDGE_REVIEW, DEVPOST, SUBMISSION_CHECKLIST, JUDGE_CHEAT_SHEET, benchmarks
- Verified over HTTP on the build VM (clean → `release_ready` ~3.5 s; defective → `blocked`; outside-root path → 400) and in a real browser (7 tasks, 12 evidence artifacts, 17 events)
- Not done: public hosting, video upload, Devpost submission, commit/push

## Dec 24 — Public-exposure hardening session (Linux VM, Python 3.12.3)

- Shared-key access gate: `PROOFGRID_ACCESS_KEY`; HTTP Basic user `proofgrid` or header `X-ProofGrid-Key`; every route except `/health`; 401 with `WWW-Authenticate`; `APP_ENV=production` without a key refuses to start
- `PROOFGRID_MAX_WORKFLOWS` enforced: active = pending, running, blocked; extra creates raise `WorkflowLimitError` and return HTTP 429
- `GET /workflows` history endpoint; UI workflow history list with View; one-click clean and defective demo buttons
- Test DB isolation: autouse fixture with unique DB per test; stale WAL/SHM files removed (fixed replay of old rows)
- CI lint step fixed: `uvx ruff check src/ tests/ || true` (previous `uv pip install ruff` failed with no venv; the `|| true` was removed later — see the Lint gate session)
- Docs updated and `VIDEO_PLAN.md` rewritten (stale tunnel URL and Windows-only paths removed); screenshots refreshed
- Verified: 36 tests pass, 10/10 eval scenarios pass, smoke test passes; gate 401/200 over HTTP with key set; browser one-click clean and defective demos, history and View work
- CI green on Python 3.10–3.14, security, and lint for `bbe1700`; PR #1 merged into `main` on 2026-12-24
- Not done: public hosting (no hosting token; Netlify URL returned 404), video re-record/upload, Devpost submission, eligibility confirmation

## Dec 24 — Deployment config session

- Added `render.yaml`: Render Blueprint with Python 3.12.3, `APP_ENV=production`, `PROOFGRID_DEMO_MODE=0`, generated `PROOFGRID_ACCESS_KEY`, `/var/data` persistent disk, `PROOFGRID_DATA_DIR=/var/data`, and `/health` health check
- Added `PROOFGRID_DATA_DIR` config so uploads, run copies and evidence live on the persistent disk; default stays `data`
- Added `public_smoke_test.py`: remote HTTP check for health, gate, catalogs, clean/defective fixtures, approval, history, events and evidence SHA-256
- Added `docs/DEPLOYMENT.md` with Blueprint steps, exact public smoke-test commands, curl checks and a restart check for disk persistence
- Verified locally against a production-settings server; not deployed to Render (no account in VM)

## Dec 24 — Rate limit session

- Added a per-IP sliding-window rate limit in the app middleware (`PROOFGRID_RATE_LIMIT_PER_MINUTE`, default 120 per 60 s; `0` = off; `/health` exempt; runs before the access-key check) with HTTP 429 and `Retry-After`
- Added `PROOFGRID_TRUST_PROXY_HEADERS` (off by default; `render.yaml` sets `1` and uses the last `X-Forwarded-For` entry); `render.yaml` sets the limit to 120
- Added 4 rate-limit tests (429 and `Retry-After`, per-IP isolation, runs before the gate, `0` disables, forwarded header trusted only when enabled); 40 tests pass
- Docs updated: README, SECURITY, KNOWN_LIMITATIONS, TESTING, DEPLOYMENT, ARCHITECTURE, DEVPOST, JUDGE_CHEAT_SHEET, JUDGE_REVIEW, SUBMISSION_CHECKLIST, TASKS, .env.example

## Dec 24 — Lint gate session

- Removed `|| true` from the CI lint step: `.github/workflows/ci.yml` now runs `uvx ruff check src/ tests/` and fails the build on any finding
- Fixed 91 ruff findings in `src/` and `tests/` with ruff 0.17.8: removed unused imports and variables, sorted imports and `__all__`, `ClassVar` annotations for class-level list/dict constants, explicit `check=False` on `subprocess.run`, `Annotated[UploadFile, File()]` for the upload parameter, collapsed one nested `if`
- Verified locally: `ruff check src/ tests/` → All checks passed (0 findings); 40 tests pass; 10/10 eval scenarios pass; `smoke_test.py` passes
- Docs updated: KNOWN_LIMITATIONS, TESTING, JUDGE_REVIEW, JUDGE_CHEAT_SHEET, SUBMISSION_CHECKLIST, TASKS, BUILD_LOG
- Committed as `2c7f8aa` and pushed to `main`; GitHub Actions run 51495507318 passed lint, security, and tests on Python 3.10–3.14 (2026-12-24)

## Dec 24 — Public deploy and video rebuild session

- Inspected `proofgrid-walkthrough.mp4` by extracting 36 frames (ffmpeg via imageio-ffmpeg): the whole 2:58 showed a different product — a Windows desktop app called "Buddy agent harness for Ple" (Kagi widget, Docker install, Kanban), not ProofGrid. No audio stream. The file was wrong and was removed.
- Recorded `proofgrid-walkthrough-final.mp4` from the real app on `127.0.0.1:8138` (`PROOFGRID_DEMO_MODE=0`, fresh DB) with Playwright headless Chromium at 1920x1080, with an on-screen cursor and burned-in caption bar. Flow: intro → clean demo → checks passed / awaiting approval → evidence SHA-256 list → event timeline → Approve → report `release_ready` → defective demo → report `blocked` with conditions → history → View reopened the approved run → outro.
- Converted VP9 to H.264/yuv420p + silent AAC, faststart: 2:10.64, 1920x1080, 25 fps, 5.7 MB. Decoded and inspected contact sheets of the final file; content matches the current UI.
- Public URL: started the app with production settings (`APP_ENV=production`, `PROOFGRID_DEMO_MODE=0`, access gate on, data dir `.local-deploy/data`) on `127.0.0.1:8137` and exposed it with a Cloudflare quick tunnel: `https://vegetables-examinations-mit-browser.trycloudflare.com`. No hosting account was needed; no money spent.
- Verified the public URL: `/health` 200 without key; `/workspaces` 401 without key, 200 with `X-ProofGrid-Key`, `/` 200 with Basic auth (codes 200, 401, 200, 200); `public_smoke_test.py` passed all 8 check groups (clean workflow held at the approval gate then completed `release_ready`, defective workflow `blocked`, history, evidence SHA-256 match); `/health` JSON loaded in the Freebuff cloud browser, external to the VM. Clean run `9d1c319cea284a4bb16fec246f7e6f2a`, defective run `5e5beb62fa1f487ca9ec61d55e75020c`.
- Access key generated locally and kept in `.local-deploy/access-key.txt` (gitignored, chmod 600); never committed and not printed in the report.
- Checked the official Zyrelyx Global AI Hackathon Devpost page and rules: students only and above legal age of majority, all countries except standard exceptions; solo or teams up to 4; window Dec 1–31, 2026; deliverable is a working agent app deployed to a live or inspectable environment, source or architecture docs, a technical demo video and a write-up; no video length stated; third-party components must be credited; judging weights 35/25/25/15.
- Tunnel limit: the quick tunnel is tied to the VM process and dies if the VM stops. Durable hosting still needs the participant's Render account and a paid disk plan (`render.yaml`). Devpost submission, private key delivery, YouTube upload and eligibility/team confirmation need the participant.

## Dec 24 — Cloudflare hosting check

- Installed the Cloudflare CLI `cf` 1.4.0 (`npm install -g --prefix "$HOME/.local" cf`) and the user completed OAuth login. Also installed the 25 official Cloudflare skills under `~/.agents/skills` and saved a `cloudflare` skill to the user's Freebuff account skills. `cf auth whoami`: account `3545bd0d0fa21c7aada9af457e9c6201` (saungnyanswan@gmail.com), token valid.
- Checked whether Cloudflare can give a durable public URL: `cf zones list` shows 0 zones (no domain), so a named tunnel has no public hostname to route; `cf tunnels list` is empty; `cf accounts subscriptions get` and `cf accounts entitlements get` are empty (free plan); `cf containers usage` returns 401 (Containers requires the Workers Paid plan), and Containers disk is ephemeral so SQLite would not persist; Python Workers cannot run pytest subprocesses or a persistent SQLite file. The VM has no init or cron (PID 1 is `sleep infinity`), so no process auto-starts after a VM restart.
- Result: no Cloudflare setup was done; nothing on Cloudflare can host this app durably right now. The Cloudflare quick tunnel stays the live URL and the Render Blueprint stays the durable-hosting path. Findings recorded in DEPLOYMENT, KNOWN_LIMITATIONS, DEVPOST and TASKS.

## Remaining (per playbook schedule)

- Dec 28: durable deploy on Render (optional; needs participant account) + production smoke test
- Dec 29: full test suite, judge-style self-review, fixes
- Dec 30: docs freeze, screenshots, Devpost copy, walkthrough video
- Dec 31: clean-install verification, final smoke test, Devpost submission before 21:45 MMT (participant)
