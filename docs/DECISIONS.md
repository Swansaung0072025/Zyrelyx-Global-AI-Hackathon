# ProofGrid — Key Decisions

| Decision | Rationale |
|---|---|
| Proof-carrying release-readiness platform | Won the weighted selection matrix (82.5%): strongest fit to the 35% architecture and 25% innovation rubric weights, feasible offline in this environment |
| Python + FastAPI + SQLite | fastapi/uvicorn/sqlalchemy/pytest already installed; zero-Docker, zero-external-service deployment; Alembic migrations versioned |
| Single-process, no queues/microservices | Playbook guidance: avoid unfinished distributed architecture; one workflow at a time fits the 8GB RAM / single-developer constraint |
| Deterministic tools first, models optional | Core checks (compile, test, dependency audit, secret scan) never call a model; model use is advisory and replaceable — matches the absence of API keys |
| Vanilla JS frontend | No Node build step needed; served by the same FastAPI process; reliable under constraints |
| Evidence stored as files + SHA-256 hashes in SQLite | Every claim links to an immutable artifact; replays do not repeat side effects |
| Independent verifier separate from generator | Directly implements proof-carrying execution: generator ≠ validator |
| Human approval gate on release publish | Autonomy without removing control; demonstrated as block → approve → resume |
| Single-user workspace | Scope control for the 10-day window; multi-tenancy is post-competition |
