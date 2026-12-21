# Resource Inventory — Phase Zero

**Prepared:** 2026-12-21 | Zyrex Global AI Hackathon build window (Dec 1–31, 2026; deadline 2026-12-31 21:45 MMT)

## Compute & runtime (this machine)

- CPU: i5-11400H (12 threads), RAM 8 GB, GPU GTX 1650 Max-Q 4 GB, disk 25 GB free on C:
- Runtimes: Python 3.15.2 + uv, Node 24, Rust toolchain
- No Docker, no local model server running, no compilers

## AI/model resources (confirmed absent unless noted)

- Local LLM: Ollama installed, not running — optional, must be started manually by the human if desired
- Cloud LLMs: OpenRouter / NVIDIA NIM / OpenAI / Anthropic — no API keys present; no billing authorized; product must not depend on them
- Embeddings/retrieval: none — do not design around vector search

## Deployment resources

- Cloudflare: `wrangler` authenticated (OAuth, saungnyanswan@gmail.com) → Workers/Pages/D1 available without new auth
- Railway / Fly / Supabase: CLI dirs exist, auth **unverified** — treat as unavailable until human confirms
- Vercel/Netlify: no auth evidence; static-only fallback possible

## Data & persistence

- SQLite (Python stdlib + SQLAlchemy/Alembic) — production persistence choice
- No managed Postgres, Redis, object storage, or message queue available — architecture must not require them

## Reusable existing code (not competition-core)

- `CEIT-Agentic-Systems-Lab/shared/`: `Tool`/`FunctionTool` schema-validated tool primitives, `ExecutionLog` append-only JSONL record, `ExecutionRecord`, `model_providers.py` adapter skeleton, `event_system.py`, `tracing.py`, `telemetry.py`, `config.py`, `web.py` — 66/66 tests passing, deployed pattern on Cloudflare Pages
- `nexus-cf`: Hono + Zod + D1 + Durable Objects reference repo; wrangler.toml with D1 binding `eedc8017-...`
- Small Python labs (`security-tracker`, `workbench`, `coding-lab`, `code-asset-lab`, `bounty-dashboard`): pytest scaffolding, `.env.example` conventions — limited reuse

## Constraints that shape the build

1. **Offline-first:** no model keys, no billing → all core flows must work with deterministic code; model integration optional and replaceable
2. **No Docker:** single-process Python app + SQLite; deployment artifact = source + requirements, run with `uv`/python
3. **8 GB RAM / 25 GB disk:** small dependencies, one workflow at a time, no heavy local models by default
4. **No secret handling in code:** env-only config, `.gitignore`, secret scan before publish

## What still needs human confirmation

- Cloudflare Pages/Works deploy target (wrangler auth exists — deployable by agent)
- Railway/Fly/Supabase auth if Cloudflare proves unsuitable
- Optional: start Ollama and pull a small model (e.g. phi3:mini) for model-assisted agent reasoning
