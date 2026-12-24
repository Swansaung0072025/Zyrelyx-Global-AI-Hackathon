# ProofGrid — Submission Checklist

State as of 2026-12-24. Only boxes backed by a real check are ticked.

## Done and verified

- [x] Working app: FastAPI + SQLite + vanilla JS, schema created on first start
- [x] Full workflow verified over HTTP on the build VM: clean → `release_ready`, defective → `blocked`
- [x] Full workflow verified in a real browser (2026-12-24): one-click clean demo → `release_ready`, one-click defective demo → `blocked`, 7 tasks each, history list shows both and View opens a past run, 17 events
- [x] 40 pytest tests pass; 10/10 evaluation scenarios pass; smoke test passes
- [x] Shared-key access gate: `PROOFGRID_ACCESS_KEY` (HTTP Basic user `proofgrid` or `X-ProofGrid-Key`), 401 without a key, `/health` open, `APP_ENV=production` refuses to start without a key; verified by tests and over HTTP
- [x] `PROOFGRID_MAX_WORKFLOWS` enforced (active = pending, running, blocked); HTTP 429 over the cap; verified by tests
- [x] Per-IP rate limit: `PROOFGRID_RATE_LIMIT_PER_MINUTE` (default 120/min, `/health` exempt, runs before the key check, HTTP 429 with `Retry-After`); verified by tests
- [x] Workflow history: `GET /workflows` plus UI history list and View button
- [x] Security fixes: upload filename handling, allowed source roots, safe zip extraction, CORS same-origin default
- [x] Docs corrected to match the code: README, ARCHITECTURE, SECURITY, TESTING, KNOWN_LIMITATIONS, JUDGE_REVIEW, DEVPOST, VIDEO_PLAN, JUDGE_CHEAT_SHEET, benchmarks
- [x] Third-party notices present (`docs/THIRD_PARTY_NOTICES.md`)
- [x] Screenshots refreshed: `docs/screenshot-home.png`, `docs/screenshot-workflow.png` (2026-12-24, current UI)
- [x] Render deployment config (`render.yaml`: production env vars, 1 GB persistent disk at `/var/data`, `/health` check, generated access key) and `public_smoke_test.py` with exact steps in `docs/DEPLOYMENT.md`
- [x] Submission copy: `docs/DEVPOST.md`
- [x] Repo secret grep: only intentional test fixtures
- [x] PR #1 merged into `main` on 2026-12-24 (`main` at `bbe1700`); CI passed for tests on Python 3.10–3.14, security, and lint
- [x] CI lint gate: `uvx ruff check src/ tests/` runs without `|| true`, so a finding fails the build; 91 findings fixed, ruff 0.17.8 reports `All checks passed!` locally; pushed as `2c7f8aa` and GitHub Actions run 51495507318 passed lint, security, and tests on Python 3.10–3.14 (2026-12-24)

## Not done (manual or external)

- [ ] **Public URL.** `render.yaml` and `public_smoke_test.py` are ready (see `docs/DEPLOYMENT.md`), but the deploy was not run because no Render account or token exists in this VM. The Freebuff preview is private to the signed-in owner; the old trycloudflare URL is expired. After you create the Render Blueprint: run the public smoke test, repeat it after a restart to confirm the disk, then put the URL in `docs/DEVPOST.md` and give the key to judges privately.
- [ ] **Walkthrough video.** `proofgrid-walkthrough.mp4` exists in the repo but was not watched or re-recorded (no ffmpeg/recorder in this VM) and is not on YouTube. Use `docs/VIDEO_PLAN.md`; upload the new recording and put the link in `docs/DEVPOST.md`.
- [ ] **Devpost submission.** Not created or published.
- [ ] **Eligibility and team confirmation.** Student status, legal age, team members — only the human can confirm.

## Submission copy

Use `docs/DEVPOST.md`. Before pasting, replace the Live URL and Video URL placeholders with real links you have checked.

## Deadline

Official: **December 31, 2026, 8:45 PM India time = 9:45 PM Myanmar time (UTC+6:30)**.
Judging: January 1–8, 2027. Winners: January 9, 2027.
Internal target: finish by 6:45 PM Myanmar time on December 31.
