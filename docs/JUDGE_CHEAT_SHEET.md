# ProofGrid — Judge's Cheat Sheet

## One sentence

ProofGrid is a release-readiness platform where an agent cannot claim "done" from a text response: real tools must produce evidence, a different agent must re-check it, and the decision is derived from those verdicts.

## The problem

AI agents claim work is complete from convincing text alone. There is no inspectable record that links a claim to evidence, and no independent validation before release.

## What runs today

A user clicks one of the two demo buttons (or submits a project path under allowed roots, or a ZIP). Seven specialist agents run:

| Agent | Work | Tools |
|---|---|---|
| repository_inspector | File inventory, key-file samples | project_inspect, read_file |
| static_analyzer | Compile every `.py` file, scan for secrets | python_compile, secret_scan |
| test_executor | Run the real pytest suite | run_pytest |
| dependency_auditor | Imports vs installed packages, requirements consistency | dependency_audit |
| remediation_proposer | Advisory unified diffs (never applied) | read_file, generate_diff |
| independent_verifier | Re-runs every critical check | python_compile, run_pytest, dependency_audit, secret_scan |
| release_decision | Aggregates verifier verdicts into the report | none |

Decision: `release_ready` or `blocked`, with conditions and evidence links.

The UI has one-click **Run clean demo → release_ready** and **Run defective demo → blocked** buttons, plus a workflow history list (last 20 runs, View reopens a past run).

## Proof-carrying execution

- Statuses: `pending`, `running`, `executed`, `verified`, `rejected`, `awaiting_approval`, `failed`, `cancelled`.
- Evidence artifacts are files with SHA-256 hashes, downloadable from the UI/API.
- The verifier is a separate agent and re-runs the checks itself.
- The decision agent reads only verifier verdicts.
- Every state change is written to the `events` table and JSONL log; the UI timeline shows those real events.
- Approval gate: approve resumes without re-running decided tasks; reject fails the workflow.

## Safe to expose

- Shared-key access gate: set `PROOFGRID_ACCESS_KEY`; every route except `/health` needs HTTP Basic auth (user `proofgrid`, password = key) or `X-ProofGrid-Key`. Missing or wrong key → 401. `APP_ENV=production` without a key → app refuses to start.
- Active workflow cap: `PROOFGRID_MAX_WORKFLOWS` (default 5) counts pending, running, and blocked workflows; extra creates → HTTP 429.
- Per-IP rate limit: `PROOFGRID_RATE_LIMIT_PER_MINUTE` (default 120 requests per 60 seconds; `/health` exempt) returns HTTP 429 with `Retry-After`. It runs before the key check, so wrong-key guesses count.
- There is still one shared key, not user accounts. The rate limit is per IP and in memory, not per user.

## Verified results (2026-12-24, Python 3.12.3, Linux VM)

| Check | Result |
|---|---|
| `pytest tests` | 40 passed |
| `evaluation/run_eval.py` | 10/10 scenarios passed |
| `smoke_test.py` | all checks passed |
| `ruff check src/ tests/` | All checks passed (0 findings; CI lint fails on any finding) |
| Browser run | one-click clean → `release_ready` (7 tasks, 17 events); one-click defective → `blocked`; history and View work |
| HTTP gate check | `/health` 200 open; other routes 401 without key; 200 with header or Basic auth |
| Public URL (2026-12-24) | `public_smoke_test.py` passed all 8 groups against `https://donor-configuring-benjamin-prostate.trycloudflare.com`; codes 200/401/200/200; `/health` loaded in the Freebuff cloud browser outside the VM |
| Walkthrough video (2026-12-24) | `proofgrid-walkthrough-final.mp4` (2:10, 1920x1080, H.264), recorded from the running app, decoded and frame-inspected |

## Honest limitations

- One shared key, not accounts; no per-user ownership checks. The per-IP rate limit is in memory and not per user.
- No container sandbox; submitted code runs pytest as a subprocess on the host VM.
- No LLM wired in; checks are deterministic.
- The public URL is a temporary Cloudflare quick tunnel from the build VM; it dies if the VM stops. Durable hosting needs a Render account (Blueprint ready). The video is in the repository, not on YouTube. The access key is shared privately.
- Full list: `KNOWN_LIMITATIONS.md`.

## Links

- Repository: https://github.com/Swansaung0072025/Zyrelyx-Global-AI-Hackathon
- Public URL (temporary tunnel): https://donor-configuring-benjamin-prostate.trycloudflare.com — Basic auth user `proofgrid`, password = shared key (not in the repo)
- Video: https://github.com/Swansaung0072025/Zyrelyx-Global-AI-Hackathon/blob/main/proofgrid-walkthrough-final.mp4
