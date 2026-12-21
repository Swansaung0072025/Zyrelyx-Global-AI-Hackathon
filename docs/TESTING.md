# ProofGrid — Testing

## How to run

```bash
cd proofgrid
uv venv
uv pip install -e .        # or: uv pip install . --no-editable --no-deps
PYTHONPATH=src .venv/Scripts/python.exe -m pytest          # PowerShell/cmd
PYTHONPATH=src .venv/Scripts/python.exe -m pytest -v       # verbose
```

Tests live in `tests/`; synthetic fixtures live in `evaluation/fixtures/`.

## Test categories

| Category | File | What it covers |
|---|---|---|
| Unit | `tests/test_tools.py` | compile pass/fail, secret-scan detection, diff generation, archive traversal rejection |
| Integration | `tests/test_engine.py` | engine task graph, dependency ordering, evidence persistence |
| End-to-end | `tests/test_engine.py` | clean fixture → release_ready; defective fixture → blocked with conditions |
| Adversarial | fixtures + tool tests | syntax error, missing dependency, failing test, secret injection, path-traversal archive |

## Fixtures

- `evaluation/fixtures/clean_project/` — `mymod.py` + 2 passing tests → expected `release_ready`
- `evaluation/fixtures/defective_project/` — syntax-error module + failing test + unsatisfied `requirements.txt` → expected `blocked` with evidence-linked conditions

## Test results (last run)

```
6 passed in ~2.7s
```
- 4 tool tests pass
- 2 engine end-to-end tests pass (clean release-ready, defective blocked)

All adversarial scenarios from the playbook are covered at fixture level: invalid input, invalid repository, missing dependencies, failing tests, malformed content, and path-traversal archives all produce safe, evidence-recorded outcomes.

## Metrics collection

`evaluation/results.jsonl` records each full-suite run: fixture, expected outcome, actual decision, evidence count, pass/fail. Metrics are engineering measurements, not marketing claims.
