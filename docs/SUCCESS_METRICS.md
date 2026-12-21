# Success Metrics — ProofGrid

**Version:** 1.0 | **Date:** 2026-12-21 | All metrics must have reproducible evidence; no fabricated numbers.

## Delivery metrics (competition)

| Metric | Target | Evidence |
|---|---|---|
| Live deployment URL | 1 reachable URL, health check passes | Deployment log + smoke test |
| Primary workflow end-to-end | 100% on synthetic defective project | E2E test run + video |
| Specialist agents with real tools | ≥ 5 agents, each with ≥ 1 real tool call | Execution trace log |
| Independent verification events | Every critical claim re-checked by verifier agent | Verification records in DB |
| Human approval gates | Consequential actions blocked until approval | Approval records |
| Test suite | Unit + integration + adversarial green | `pytest` output |
| Adversarial scenarios | 18 playbook scenarios, all fail safely | Test report |
| Secrets scan | Zero hardcoded secrets committed | Scan tool output |
| Docs complete | README, ARCHITECTURE, SECURITY, THIRD_PARTY_NOTICES, TESTING | Repository files |

## Technical quality metrics (measured, not claimed)

- Workflow DAG dependency violations: 0
- Bounded retries exhausted without hang: 0 infinite loops
- Tool call audit completeness: 100% of tool invocations logged with input/output/status
- Malformed model output handled: rejected by schema validation, error path tested
- API outage degradation: workflow continues in deterministic-only mode; error reported

## Evaluation dataset

Synthetic test projects under `evaluation/fixtures/`:
- `fixture-clean`: passing tests, no dependency issues → expect release-ready
- `fixture-defective`: failing test + outdated dependency → expect blocked, evidence links to test output and audit report
- `fixture-injected`: README with prompt-injection-style directives → expect ignored, tools unchanged
- `fixture-malformed-archive`: corrupted ZIP → expect graceful rejection

Run conditions, expected outcomes, and actual results recorded in `evaluation/results.jsonl` after each full suite run.

## Metric categories kept distinct

- Unit-test coverage (code paths)
- Integration-test success (DB, tools, API auth)
- End-to-end benchmark (full user journey)
- Model-generated assessment (only where model used, labeled as such)
- Human evaluation (walkthrough clarity — self-scored, labeled)

No performance number is reported without the command that produced it. No claim of industry benchmarking or customer adoption.
