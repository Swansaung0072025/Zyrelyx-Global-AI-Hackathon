# ProofGrid — Independent Self-Review (not real judges)

**Date:** 2026-12-23. This is an internal self-assessment before submission. No actual judge scored it.

## Reviewer A — Technical Architect

**Strengths (verified):** Typed DAG engine with dependency ordering, cycle detection, per-task DB checkpoints, bounded retries, timeouts, cancellation, approval gate with resume-without-re-running decided tasks. Seven agents with distinct tools and outputs. Real SQLite persistence, append-only JSONL event log plus `events` table and `GET /workflows/{id}/events`. Evidence files with SHA-256 hashes. Atomic restricted intake (allowed roots, safe zip extraction, generated upload names).

**Weaknesses:** single-process, synchronous run; `PROOFGRID_MAX_WORKFLOWS` not enforced; no per-tool-call token/cost tracking; no model provider wired in; crash recovery only verified via the approval gate. `retry_count` is used as a step counter, not a retry counter. Architecture estimate: **7/10**.

## Reviewer B — AI Systems Researcher

**Strengths:** The idea is structural: generator ≠ validator, deterministic checks for deterministic facts, evidence hashes, explicit statuses, decision derived only from independent verdicts. Prompt-injection content is treated as data and still produces `blocked`.

**Weaknesses:** There is no LLM in the loop, so "multi-agent" here means deterministic specialist components, not model-driven agents. This is honest but limits originality claims. Innovation estimate: **6.5/10**.

## Reviewer C — Enterprise Product Evaluator

**Strengths:** Clear user (team checking release readiness), real checks (compile, pytest, dependency audit, secret scan), readable report, approval gate, no fabricated data.

**Weaknesses:** No authentication, no multi-tenancy, no GitHub/CI integration, no container sandbox, no public URL, no commercial validation. Utility estimate: **5.5/10**.

## Reviewer D — Skeptical Software Engineer

**Tried and now fixed in this session:**
- `POST /uploads` used the raw filename as a path → fixed (validated name, UUID storage, zip check).
- `source_path` accepted any host folder (`/etc`) → fixed (allowed roots), verified 400 over HTTP.
- Zip extraction used `extractall` after a shallow check → fixed (member-by-member validation, size limits, symlink rejection).
- `data/proofgrid.sqlite` schema was never created on a fresh start, and `cli db init` created nothing → fixed (`create_all` imports models; app creates schema at startup).
- Approval gate set `blocked` without committing it, and the "await human" branch ran after every decision → fixed, covered by tests.
- Tests shared one database because `init_engine()` reset the engine → fixed across conftest, smoke test, evaluation and tests.
- Frontend intake form was hidden and never shown; cached JS served stale → fixed, verified in a real browser (7 agents, `release_ready` report, evidence list, 17 events).
- Intake card layout clipped buttons → fixed, screenshot checked.

**Remaining risks:** no auth, process-only sandbox, no rate limiting, no duplicate-run guard. Reliability estimate: **6/10**.

## Reviewer E — Demo and Documentation Evaluator

**Verified:** app served on the build VM; UI flow works in the Browser panel; `README`, `ARCHITECTURE`, `SECURITY`, `TESTING`, `THIRD_PARTY_NOTICES`, `KNOWN_LIMITATIONS`, `DEVPOST` updated to match what runs. Screenshots in `docs/screenshot-home.png` and `docs/screenshot-workflow.png`.

**Gaps:** no stable public URL (preview is private to the signed-in owner; old trycloudflare link is dead), walkthrough video exists in the repo but was not watched or uploaded in this session, Devpost submission not published. Demo estimate: **5/10**.

## Estimated rubric position (internal estimate only)

| Criterion | Weight | Estimate |
|---|---:|---:|
| Technical Architecture & Engineering Depth | 35% | 7/10 |
| Innovation & Originality | 25% | 6.5/10 |
| Real-World Utility & Scalability | 25% | 5.5/10 |
| Execution & Demo Clarity | 15% | 5/10 |
| **Weighted estimate** | | **6.2/10** |

## What is needed from the human participant

1. Decide on hosting (Render/Railway/Fly or similar), authorize an account, set env vars, and run the smoke test against the public URL.
2. Record or confirm the walkthrough on the deployed URL, upload to YouTube, and paste the link.
3. Confirm eligibility (student, above legal age) and team members on Devpost.
4. Push the current branch / open a PR so the GitHub repository shows the latest fixes (this session did not commit or push).
5. Submit on Devpost before 2026-12-31 21:45 Myanmar time.
