# ProofGrid — Performance Notes

Measured on the build VM on 2026-12-23. Not a benchmark against other systems.

## Environment

- Linux VM, 2 vCPU, 4 GB RAM
- Python 3.12.3
- SQLite (WAL mode)
- No network calls during runs (model provider = none)

## End-to-end workflow (over HTTP, server on port 3000)

| Fixture | Decision | Duration | Evidence artifacts | Events |
|---|---|---:|---:|---:|
| clean_project | release_ready | ~3.5 s | 12 | 17 |
| defective_project | blocked (2 conditions) | ~3.4 s | 12 | 17 |

## Evaluation harness (`evaluation/run_eval.py`)

| Scenario | Duration |
|---|---:|
| clean_project | ~5.1 s |
| defective_project | ~5.5 s |
| prompt_injection_readme | ~4.9 s |
| approval_gate_block_approve_resume | ~4.7 s |
| approval_gate_reject | ~4.3 s |
| non-workflow scenarios (path / archive / tool-input checks) | < 1 s each |

Durations include project copy, subprocess pytest runs (two runs per workflow: test agent and verifier) and evidence writes. The harness numbers are slower than the HTTP numbers because they were measured while other checks ran on the same VM.

## Limits

- One workflow at a time, synchronous request.
- No queue, no worker pool, no caching of test results.
- `PROOFGRID_MAX_WORKFLOWS` is enforced as a cap on active workflows (pending, running, blocked); extra creates return HTTP 429. It does not measure CPU or memory.
- Per-task timeout is `PROOFGRID_TASK_TIMEOUT_SECONDS` (default 300 s).

## Reproduce

```bash
.venv/bin/python -m pytest tests -q -p no:warnings
.venv/bin/python evaluation/run_eval.py
.venv/bin/python smoke_test.py
```

Actual per-scenario durations are written to `evaluation/results.jsonl` on each run.
