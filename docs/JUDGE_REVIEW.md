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

**Weaknesses:** No per-user accounts or multi-tenancy, no GitHub/CI integration, no container sandbox, the public URL is a temporary tunnel (not durable hosting), no commercial validation. Utility estimate: **6/10**.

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

**Fixed on 2026-12-24 (public deploy and video rebuild):** old `proofgrid-walkthrough.mp4` was a recording of a different product and was removed; new `proofgrid-walkthrough-final.mp4` (2:10, 1920x1080, captions) was recorded from the running app and frame-inspected; a public HTTPS URL is live through a Cloudflare quick tunnel and `public_smoke_test.py` passed all 8 groups against it, with `/health` checked from the Freebuff cloud browser. **Gaps:** the tunnel is tied to the build VM (not durable hosting), the video is not on YouTube, the Devpost submission is not published, eligibility is not confirmed. Demo estimate: **7.5/10**.

## Estimated rubric position (internal estimate only)

| Criterion | Weight | Estimate |
|---|---:|---:|
| Technical Architecture & Engineering Depth | 35% | 7.5/10 |
| Innovation & Originality | 25% | 6.5/10 |
| Real-World Utility & Scalability | 25% | 6/10 |
| Execution & Demo Clarity | 15% | 5.5/10 |
| **Weighted estimate** | | **6.6/10** |

## What is needed from the human participant

1. Submit the completed entry in `docs/DEVPOST.md` on Devpost (needs the participant's account and explicit authorization); send the shared access key privately to judges (key at `.local-deploy/access-key.txt` on the build VM).
2. For durable hosting across restarts: deploy `render.yaml` on Render (needs the participant's account and a paid disk plan), run `public_smoke_test.py` against it and repeat the restart check in `docs/DEPLOYMENT.md`, then paste the Render URL in `docs/DEVPOST.md`. The current quick-tunnel URL works while the VM process runs.
3. Optional: upload `proofgrid-walkthrough-final.mp4` to YouTube (needs the participant's account) and paste the link.
4. Confirm eligibility (student, above legal age of majority in Myanmar, country) and team members (solo or up to 4) before the deadline.
5. Submit before 2026-12-31 21:45 Myanmar time (8:45 PM India time).
