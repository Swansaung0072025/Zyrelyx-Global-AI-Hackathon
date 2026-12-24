# ProofGrid — Testing

## Commands

Run from the repository root:

```bash
.venv/bin/python -m pytest tests -q -p no:warnings   # unit, integration, adversarial, security, access, limits
.venv/bin/python evaluation/run_eval.py              # real scenarios -> evaluation/results.jsonl
.venv/bin/python smoke_test.py                       # HTTP smoke test with TestClient
.venv/bin/ruff check src/ tests/                     # lint (CI runs uvx ruff check src/ tests/ and fails on findings)
```

On Windows use `.venv\Scripts\python.exe`.

If `PROOFGRID_ACCESS_KEY` is set in the environment, `smoke_test.py` sends it as `X-ProofGrid-Key` and adds two gate checks: a request without the key and a request with a wrong key must both return 401.

`smoke_test.py` uses the in-process `TestClient`. To test a deployed server over HTTP, use `public_smoke_test.py` with `PUBLIC_URL` and `PROOFGRID_ACCESS_KEY` set; see `docs/DEPLOYMENT.md` for the exact steps.

## Test files

| File | Tests | Covers |
|---|---:|---|
| `tests/test_tools.py` | 4 | compile pass/fail, secret detection, diff, traversal archive |
| `tests/test_engine.py` | 2 | clean fixture → `release_ready`; defective fixture → `blocked`; evidence persisted |
| `tests/test_adversarial.py` | 6 | prompt-injection text ignored, zip bomb, path traversal, corrupt archive, secret patterns, empty file |
| `tests/test_api.py` | 3 | `/health`, `/agents` (7), `/tools` (8) |
| `tests/test_resume_cancel.py` | 4 | cancellation, auto-approve release run, status transitions |
| `tests/test_security_and_events.py` | 8 | upload name handling, non-zip rejection, outside-root rejection, traversal archive at intake, real event log API, approval gate block → approve (no re-run), reject → failed |
| `tests/test_access_and_limits.py` | 13 | gate off when no key; 401 without key; wrong key / wrong user / malformed header rejected; header and Basic auth accepted; mutating route blocked without key; production guard (subprocess); active workflow limit in engine; HTTP 429 on limit; `GET /workflows` history with decision; per-IP rate limit (429 with `Retry-After`, per-IP isolation, runs before the key check, `/health` exempt, `0` disables it, `X-Forwarded-For` trusted only when the flag is on) |

Each test gets its own temporary SQLite database with a unique name (`tests/conftest.py`, autouse fixture). Stale WAL/SHM files are removed too, because a leftover WAL file could replay old rows into a new test database.

## Last verified result (2026-12-24, Linux, 2 vCPU, 4 GB RAM, Python 3.12.3)

```
40 passed
```

`evaluation/run_eval.py`: 10/10 scenarios passed (timings refreshed; see `evaluation/results.jsonl`).

`smoke_test.py`: all checks passed.

`ruff check src/ tests/` (ruff 0.17.8): `All checks passed!` (91 findings fixed on 2026-12-24; CI run 51495507318 on commit `2c7f8aa` passed the lint job).

Browser check (2026-12-24, full browser, local server):
- One-click clean demo → `release_ready`, 7 tasks, 17 events
- One-click defective demo → `blocked`, 7 tasks
- Workflow history showed both runs with decisions; View opened a past run with its report and tasks

HTTP check with gate on (2026-12-24):
- `/health` → 200 without key
- `/agents`, `/workspaces`, `/` → 401 without key, with `WWW-Authenticate: Basic`
- `/agents` with `X-ProofGrid-Key` → 200; `/workspaces` with Basic auth → 200

## Evaluation harness

`evaluation/run_eval.py` runs 10 scenarios through the real orchestration engine and writes one JSON object per line to `evaluation/results.jsonl`.

| Scenario | Expected | Last result |
|---|---|---|
| clean_project | completed, `release_ready` | PASS |
| defective_project | completed, `blocked`, ≥1 condition | PASS |
| prompt_injection_readme | completed, `blocked`; 7 agents still run | PASS |
| invalid_project_path | rejected | PASS |
| source_outside_allowed_roots | rejected | PASS |
| traversal_archive | rejected, nothing escapes | PASS |
| corrupt_archive | structured tool error | PASS |
| missing_tool_input | structured registry error | PASS |
| approval_gate_block_approve_resume | blocks, resumes, decided tasks not re-run | PASS |
| approval_gate_reject | blocks, then workflow fails | PASS |

10/10 passed. Each workflow run took about 1.3–1.5 s in this environment on 2026-12-24.

## Fixtures

- `evaluation/fixtures/clean_project/` — one module, 2 passing tests → `release_ready`
- `evaluation/fixtures/defective_project/` — syntax error, failing test, unsatisfied `mymod==99.99.99` → `blocked`
- `evaluation/fixtures/injected_project/` — README with prompt-injection text and a fake `sk-` pattern → `blocked` (secret scan still fires)

## Not covered

Model-provider outage and rate limits (no model is called), concurrent duplicate workflow runs (execution is synchronous), multi-process rate-limit sharing (one process only), mid-run crash recovery outside the approval gate. See `KNOWN_LIMITATIONS.md`.
