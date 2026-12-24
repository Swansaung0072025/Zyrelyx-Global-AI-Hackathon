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
- [x] **Public URL live (temporary tunnel).** `https://vegetables-examinations-mit-browser.trycloudflare.com` serves the app from the build VM with production settings (gate on, `PROOFGRID_DEMO_MODE=0`). Gate codes `200`, `401`, `200`, `200`; `public_smoke_test.py` passed all 8 groups against the HTTPS URL (clean run held for approval then `release_ready`, defective run `blocked`, history, evidence SHA-256 match); `/health` also loaded in the Freebuff cloud browser (external to the VM). Access key: `.local-deploy/access-key.txt` on the VM, never committed.
- [x] **Walkthrough video rebuilt.** Old `proofgrid-walkthrough.mp4` was inspected frame by frame: it showed a different product (Windows desktop app "Buddy agent harness for Ple", 2:58) and was removed. `proofgrid-walkthrough-final.mp4` (2:10, 1920x1080, H.264, captions, silent audio) was recorded from the running app with Playwright and verified by decoding and inspecting frames: clean demo → approval gate → approve → `release_ready`, evidence hashes, events, defective demo → `blocked`, history, View reopened run.
- [x] Official competition rules checked (Devpost page + rules, 2026-12-24): students only and above legal age of majority, all countries except standard exceptions, solo or teams up to 4, build window Dec 1–31 2026, required deliverables (live or inspectable working app, source or architecture docs, technical demo video, write-up), third-party disclosure required (done in `docs/THIRD_PARTY_NOTICES.md`), judging weights 35/25/25/15. No required video length is stated.
- [x] Devpost copy complete in `docs/DEVPOST.md` with live URL, video link and verified results; only the private access-key line and the actual form submission remain.

## Not done (manual or external)

- [ ] **Devpost submission.** Needs the participant's Devpost account and explicit authorization to submit. Copy is ready in `docs/DEVPOST.md`.
- [ ] **Access key delivery.** The shared key lives only at `.local-deploy/access-key.txt` on the build VM; the participant must send it to judges privately (never commit it).
- [ ] **Durable hosting (optional but recommended for judging window).** The quick tunnel dies if the VM stops. For a URL that survives restarts, create the Render Blueprint (`render.yaml`, paid plan with disk), then run `public_smoke_test.py` against it and repeat the restart check in `docs/DEPLOYMENT.md` section 4.4; paste the Render URL in `docs/DEVPOST.md`.
- [ ] **YouTube upload (optional).** The verified video is in the repository (2:10, 1920x1080). Uploading to YouTube needs the participant's account; then replace the Video link in `docs/DEVPOST.md`.
- [ ] **Eligibility and team confirmation.** The participant must confirm: student status, being above the legal age of majority in Myanmar, country eligibility, and solo vs team (up to 4 members, all listed before the deadline).

## Submission copy

Use `docs/DEVPOST.md`. Live URL and video link are filled and verified. Add the access key only in the private access-instructions field or a Devpost message; never put it in the repository or public text.

## Deadline

Official: **December 31, 2026, 8:45 PM India time = 9:45 PM Myanmar time (UTC+6:30)**.
Judging: January 1–8, 2027. Winners: January 9, 2027.
Internal target: finish by 6:45 PM Myanmar time on December 31.
