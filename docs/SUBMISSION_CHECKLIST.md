# ProofGrid — Submission Checklist

State as of 2026-12-23. Only boxes backed by a real check are ticked.

## Done and verified in this session

- [x] Working app: FastAPI + SQLite + vanilla JS, schema created on first start
- [x] Full workflow verified over HTTP on the build VM: clean → `release_ready`, defective → `blocked`
- [x] Full workflow verified in a real browser: 7 agents, report, 12 evidence artifacts, 17 events
- [x] 27 pytest tests pass; 10/10 evaluation scenarios pass; smoke test passes
- [x] Security fixes: upload filename handling, allowed source roots, safe zip extraction, CORS same-origin default
- [x] Docs corrected to match the code: README, ARCHITECTURE, SECURITY, TESTING, KNOWN_LIMITATIONS, JUDGE_REVIEW, DEVPOST
- [x] Third-party notices present (`docs/THIRD_PARTY_NOTICES.md`)
- [x] Screenshots: `docs/screenshot-home.png`, `docs/screenshot-workflow.png`
- [x] Submission copy: `docs/DEVPOST.md`
- [x] Repo secret grep: only intentional test fixtures

## Not done (manual or external)

- [ ] **Public URL.** Needs a hosting account (Render, Railway, Fly, etc.) with a Python runtime. The Freebuff preview is private to the signed-in owner; the old trycloudflare URL is expired.
- [ ] **Walkthrough video upload.** `proofgrid-walkthrough.mp4` exists in the repo, but it was not re-recorded on the deployed URL and is not on YouTube.
- [ ] **Devpost submission.** Not created or published.
- [ ] **Eligibility and team confirmation.** Student status, legal age, team members — only the human can confirm.
- [ ] **Commit and push.** This session's changes are uncommitted on the working branch.

## Submission copy

Use `docs/DEVPOST.md`. Before pasting, replace the Live URL and Video URL placeholders with real links you have checked.

## Deadline

Official: **December 31, 2026, 8:45 PM India time = 9:45 PM Myanmar time (UTC+6:30)**.
Judging: January 1–8, 2027. Winners: January 9, 2027.
Internal target: finish by 6:45 PM Myanmar time on December 31.
