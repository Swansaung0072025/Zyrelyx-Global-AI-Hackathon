# ProofGrid — Judge's Cheat Sheet

## One sentence

ProofGrid is a release-readiness platform where an agent cannot claim "done" from a text response: real tools must produce evidence, a different agent must re-check it, and the decision is derived from those verdicts.

## The problem

AI agents claim work is complete from convincing text alone. There is no inspectable record that links a claim to evidence, and no independent validation before release.

## What runs today

A user submits a project (path under allowed roots, or a ZIP). Seven specialist agents run:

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

## Proof-carrying execution

- Statuses: `pending`, `running`, `executed`, `verified`, `rejected`, `awaiting_approval`, `failed`, `cancelled`.
- Evidence artifacts are files with SHA-256 hashes, downloadable from the UI/API.
- The verifier is a separate agent and re-runs the checks itself.
- The decision agent reads only verifier verdicts.
- Every state change is written to the `events` table and JSONL log; the UI timeline shows those real events.
- Approval gate: approve resumes without re-running decided tasks; reject fails the workflow.

## Verified results (2026-12-23, Python 3.12.3, Linux VM)

| Check | Result |
|---|---|
| `pytest tests` | 27 passed |
| `evaluation/run_eval.py` | 10/10 scenarios passed |
| `smoke_test.py` | 6/6 checks passed |
| Browser run (clean fixture) | 7 tasks, `release_ready`, 12 evidence artifacts, 17 events |
| HTTP run (clean / defective) | ~3.5 s / ~3.4 s, `release_ready` / `blocked` with 2 conditions |

## Honest limitations

- No authentication (single-user demo; do not expose publicly without a proxy).
- No container sandbox; submitted code runs pytest as a subprocess on the host VM.
- No LLM wired in; checks are deterministic.
- No public URL yet; video file exists but was not re-verified or uploaded.
- Full list: `KNOWN_LIMITATIONS.md`.

## Links

- Repository: https://github.com/Swansaung0072025/Zyrelyx-Global-AI-Hackathon
- Public URL: not available yet (preview is private to the signed-in owner)
- Video: `proofgrid-walkthrough.mp4` in the repo, not yet uploaded
