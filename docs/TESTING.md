# ProofGrid — Testing

## Commands

Run from the repository root:

```bash
.venv/bin/python -m pytest tests -q -p no:warnings   # unit, integration, adversarial, security
.venv/bin/python evaluation/run_eval.py              # real scenarios -> evaluation/results.jsonl
.venv/bin/python smoke_test.py                       # HTTP smoke test with TestClient
```

On Windows use `.venv\Scripts\python.exe`.

## Test files

| File | Tests | Covers |
|---|---:|---|
| `tests/test_tools.py` | 4 | compile pass/fail, secret detection, diff, traversal archive |
| `tests/test_engine.py` | 2 | clean fixture → `release_ready`; defective fixture → `blocked`; evidence persisted |
| `tests/test_adversarial.py` | 6 | prompt-injection text ignored, zip bomb, path traversal, corrupt archive, secret patterns, empty file |
| `tests/test_api.py` | 3 | `/health`, `/agents` (7), `/tools` (8) |
| `tests/test_resume_cancel.py` | 4 | cancellation, auto-approve release run, status transitions |
| `tests/test_security_and_events.py` | 8 | upload name handling, non-zip rejection, outside-root rejection, traversal archive at intake, real event log API, approval gate block → approve (no re-run), reject → failed |

Each test gets its own temporary SQLite database (`tests/conftest.py`).

## Last verified result (2026-12-23, Linux, 2 vCPU, 4 GB RAM, Python 3.12.3)

```
27 passed
```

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

10/10 passed. Each workflow run took about 4–5.5 s in this environment.

## Fixtures

- `evaluation/fixtures/clean_project/` — one module, 2 passing tests → `release_ready`
- `evaluation/fixtures/defective_project/` — syntax error, failing test, unsatisfied `mymod==99.99.99` → `blocked`
- `evaluation/fixtures/injected_project/` — README with prompt-injection text and a fake `sk-` pattern → `blocked` (secret scan still fires)

## Not covered

Model-provider outage and rate limits (no model is called), concurrent duplicate workflow runs, mid-run crash recovery outside the approval gate. See `KNOWN_LIMITATIONS.md`.
