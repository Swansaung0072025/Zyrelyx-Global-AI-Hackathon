# ProofGrid — Independent Self-Review (not real judges)

**Date:** 2026-12-24. This is an internal self-assessment before submission. No actual judge scored it.

## Reviewer A — Technical Architect

**Strengths (verified):** Typed DAG engine with dependency ordering, cycle detection, per-task DB checkpoints, bounded retries, timeouts, cancellation, approval gate with resume-without-re-running decided tasks. Seven agents with distinct tools and outputs. Real SQLite persistence, append-only JSONL event log plus `events` table and `GET /workflows/{id}/events`. Evidence files with SHA-256 hashes. Atomic restricted intake (allowed roots, safe zip extraction, generated upload names). Shared-key access gate on every route except `/health`, required in production. Per-IP rate limit before the gate with HTTP 429 and `Retry-After`. Active workflow limit enforced with HTTP 429. Workflow history API and UI.

**Weaknesses:** single-process, synchronous run; one shared key rather than accounts, no per-user ownership checks; the per-IP rate limit is in memory and per process; no per-tool-call token/cost tracking; no model provider wired in; crash recovery only verified via the approval gate. `retry_count` is used as a step counter, not a retry counter. Architecture estimate: **7.5/10**.

## Reviewer B — AI Systems Researcher

**Strengths:** The idea is structural: generator ≠ validator, deterministic checks for deterministic facts, evidence hashes, explicit statuses, decision derived only from independent verdicts. Prompt-injection content is treated as data and still produces `blocked`.

**Weaknesses:** There is no LLM in the loop, so "multi-agent" here means deterministic specialist components, not model-driven agents. This is honest but limits originality claims. Innovation estimate: **6.5/10**.

## Reviewer C — Enterprise Product Evaluator

**Strengths:** Clear user (team checking release readiness), real checks (compile, pytest, dependency audit, secret scan), readable report, approval gate, no fabricated data. A judge can reach a real result in one click, and the history list shows the persistent record. The access gate and workflow cap make public hosting defensible.

**Weaknesses:** No per-user accounts or multi-tenancy, no GitHub/CI integration, no container sandbox, no public URL yet, no commercial validation. Utility estimate: **6/10**.

## Reviewer D — Skeptical Software Engineer

**Fixed in earlier session (2026-12-23):**
- `POST /uploads` filename traversal → fixed (validated name, UUID storage, zip check).
- `source_path` accepted any host folder → fixed (allowed roots), verified 400.
- Zip extraction used `extractall` → fixed (member-by-member validation, size limits, symlink rejection).
- Fresh-start schema missing → fixed (`create_all` at startup).
- Approval gate did not persist `blocked` → fixed and covered by tests.
- Hidden intake form, stale JS, clipped buttons → fixed and verified in browser.

**Fixed in this session (2026-12-24):**
- Open API with no login → shared-key access gate (Basic auth or header), production guard; tested over HTTP (401/200).
- `PROOFGRID_MAX_WORKFLOWS` not enforced → enforced in the engine; HTTP 429; tested.
- No workflow history in UI → `GET /workflows` plus history list and View.
- Demo required typing paths → one-click clean and defective demo buttons.
- CI `lint` job failed because ruff was installed without a venv → now uses `uvx`, and it fails on findings (`|| true` removed; 91 findings fixed; ruff 0.17.8 reports no findings locally).
- No per-IP rate limit → in-memory per-IP limit before the access gate (`PROOFGRID_RATE_LIMIT_PER_MINUTE`, default 120/min, `/health` exempt, HTTP 429 with `Retry-After`); 4 new tests.
- Test DB isolation depended on `id(function)` and left WAL files → unique DB per test via autouse fixture, stale WAL/SHM removed.

**Remaining risks:** one shared key (no accounts), process-only sandbox, rate-limit counters are in memory (one process only), no duplicate-run guard beyond the active workflow cap. Reliability estimate: **7/10**.

## Reviewer E — Demo and Documentation Evaluator

**Verified:** app served on the build VM; UI flow works in the full cloud browser (one-click clean and defective demos, history, View, evidence, events); `README`, `ARCHITECTURE`, `SECURITY`, `TESTING`, `VIDEO_PLAN`, `THIRD_PARTY_NOTICES`, `KNOWN_LIMITATIONS`, `DEVPOST`, `SUBMISSION_CHECKLIST` updated to match what runs. Screenshots in `docs/screenshot-home.png` and `docs/screenshot-workflow.png` refreshed on 2026-12-24.

**Gaps:** no stable public URL (preview is private to the signed-in owner; old trycloudflare link is dead; Netlify URL returned 404 on 2026-12-24; no hosting token in the VM), walkthrough video exists in the repo but was not watched or re-recorded in this session and is not uploaded, Devpost submission not published. Demo estimate: **5.5/10**.

## Estimated rubric position (internal estimate only)

| Criterion | Weight | Estimate |
|---|---:|---:|
| Technical Architecture & Engineering Depth | 35% | 7.5/10 |
| Innovation & Originality | 25% | 6.5/10 |
| Real-World Utility & Scalability | 25% | 6/10 |
| Execution & Demo Clarity | 15% | 5.5/10 |
| **Weighted estimate** | | **6.6/10** |

## What is needed from the human participant

1. Decide on hosting (Render/Railway/Fly or similar), provide an account token, set `APP_ENV=production`, `PROOFGRID_ACCESS_KEY`, `PROOFGRID_DEMO_MODE=0`, and a persistent disk; run the smoke test against the public URL.
2. Record a new walkthrough video with the current UI (`docs/VIDEO_PLAN.md`), upload to YouTube, and paste the link.
3. Confirm eligibility (student, above legal age) and team members on Devpost.
4. Submit on Devpost before 2026-12-31 21:45 Myanmar time.
