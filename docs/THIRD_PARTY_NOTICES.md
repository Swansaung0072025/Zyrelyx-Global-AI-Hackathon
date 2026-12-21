# ProofGrid — Third-Party Notices

## Competition disclosures (original-build rule)

Core application code, agent orchestration logic, prompts, and creative assets were built during the Dec 1–31, 2026 build window. The following external and prior components are reused and disclosed:

### External dependencies (installed via uv from PyPI)

| Package | Role | License (as distributed) |
|---|---|---|
| FastAPI | Web framework/API | MIT |
| Starlette | ASPI toolkit (FastAPI dependency) | BSD |
| Uvicorn | ASGI server | BSD |
| Pydantic | Data validation | MIT |
| SQLAlchemy | ORM / database | MIT |
| Alembic | Database migrations | MIT |
| httpx | HTTP client | BSD |
| python-multipart | Form parsing | MIT |
| pytest | Test framework | MIT |

## Prior own work reused (generic development infrastructure)

`CEIT-Agentic-Systems-Lab` (github.com/Swansaung0072025/CEIT-Agentic-Systems-Lab), developed by the participant before the competition window, is reused only as generic development infrastructure, not as competition-core logic:

- `shared/agent_runtime.py` — tool schema base, `ToolResult`, `ExecutionRecord`, append-only `ExecutionLog` pattern (adapted into `src/proofgrid/tools/registry.py` and `src/proofgrid/core/events.py`)
- `shared/model_providers.py` — model-provider adapter skeleton (adapted into `src/proofgrid/core/config.py` provider selection)
- `shared/event_system.py`, `shared/tracing.py`, `shared/telemetry.py`, `shared/config.py`, `shared/web.py` — event/telemetry/config patterns

All agent orchestration, proof-carrying records, the independent verifier, the release-decision agent, the FastAPI API, the frontend, and the test suite are new competition-specific implementation.

## Models / APIs

No foundation model API is required for core flows (offline-first, deterministic). Optional model providers (Ollama local, OpenRouter, NVIDIA NIM) are configurable via environment variables only; no credentials are bundled.
