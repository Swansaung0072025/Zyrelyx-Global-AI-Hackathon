# ProofGrid — Security

**Scope:** single-user demo build, offline-first. Access is protected by one shared key (`PROOFGRID_ACCESS_KEY`). This file states what is implemented and what is not. Last verified: 2026-12-24.

## Shared-key access gate

- Set `PROOFGRID_ACCESS_KEY` to a long random value to turn the gate on. Leave it empty for local development only.
- Every route except `GET /health` then requires one of:
  - HTTP Basic auth: username `proofgrid`, password = the key (browsers prompt for it, so the UI and downloads work), or
  - header `X-ProofGrid-Key: <key>` (for scripts and API clients).
- Missing, wrong, malformed, or wrong-username credentials get `401` with `WWW-Authenticate: Basic realm="ProofGrid"`.
- Key comparison uses `hmac.compare_digest` (constant time). The key is never logged.
- With `APP_ENV=production` and no key, the app raises an error at startup and does not serve. This is tested by a subprocess test.
- `GET /health` stays public for hosting health checks. It reports `database` (the configured URL) and `model_provider`; it does not report the key.

Limits of the gate:

- One shared key for all callers. No user accounts, sessions, roles, or per-workspace ownership checks.
- The rate limit is per IP and in memory. It does not identify users, and clients behind one network address share one bucket.
- Rotating the key means changing the environment variable and restarting.

## Per-IP rate limit

- `PROOFGRID_RATE_LIMIT_PER_MINUTE` (default `120`; `0` turns the limit off) caps each client IP to 120 requests in a sliding 60-second window. Every route except `GET /health` counts, so health checks always work.
- The check runs before the access-key check. Requests with a missing or wrong key use a slot, so key guessing is limited too.
- Over the limit the API returns HTTP `429` with `detail: "rate limit exceeded; try again later"` and a `Retry-After` header in seconds. A blocked request does not use a slot and does not extend the wait.
- The client IP is `request.client.host`. When `PROOFGRID_TRUST_PROXY_HEADERS=1` (set in `render.yaml`), the last `X-Forwarded-For` entry is used instead. Turn this flag on only behind a proxy that adds the real client IP. With the flag off, a forwarded header cannot bypass the limit.
- Counters live in process memory. They reset on restart and are not shared between processes. Use one instance only.

## Active workflow limit

`PROOFGRID_MAX_WORKFLOWS` (default 5) caps the number of workflows in state `pending`, `running`, or `blocked`. Creating a workflow over the cap raises `WorkflowLimitError` and the API returns HTTP `429`. Cancelling or completing a workflow frees a slot. A workflow stuck in `blocked` (awaiting approval) still holds a slot until it is approved, rejected, or cancelled.

## Threat model and controls

| Threat | Control | Status |
|---|---|---|
| Unauthenticated access on a public URL | Shared access key (Basic auth or `X-ProofGrid-Key`) on all routes except `/health`; required in production | Implemented, tested |
| Workflow flooding / database growth from active runs | Active workflow cap `PROOFGRID_MAX_WORKFLOWS` enforced in the engine; HTTP 429 over the API | Implemented, tested |
| Upload filename path traversal | Upload accepts only `[A-Za-z0-9][A-Za-z0-9._-]*.zip`, checks zip magic, stores under a generated UUID name in `data/uploads/` | Implemented, tested |
| Reading arbitrary host folders via `source_path` | Intake resolves the path and rejects anything outside `PROOFGRID_ALLOWED_SOURCE_ROOTS` (default: `evaluation/fixtures`, `data/uploads`) | Implemented, tested, verified over HTTP (400) |
| Zip bomb / traversal archive / symlink archive | `archive_safety_check` before extraction; extraction is member-by-member with `..`, absolute path, backslash, symlink, count and 100 MB size limits; target must resolve inside the project directory | Implemented, tested |
| Path traversal in file tools | `_safe_file_path` rejects absolute paths, `..`, and escapes from the project root | Implemented, tested |
| Prompt injection in repository content | Repository text is only read and pattern-scanned; tools never treat it as instructions; no model is called for core checks | Implemented; fixture `evaluation/fixtures/injected_project` still yields `blocked` |
| Secret leakage in logs / source | Config reads env names only; `.env` and `data/` are gitignored; the access key is read from env and never written to the database or logs; secret scan finds only intentional test fixtures | Verified by grep on 2026-12-24 |
| XSS in frontend | DOM built with `textContent` / `createElement`; no user data written through `innerHTML` | Implemented (reviewed) |
| SQL injection | SQLAlchemy ORM with bound parameters | Implemented (reviewed) |
| SSRF | No server-side fetch of user-supplied URLs | Implemented (reviewed) |
| CSRF | Same-origin API by default; CORS middleware is only enabled with an explicit `PROOFGRID_CORS_ORIGINS` list and no credentials; allowed headers include `Authorization` and `X-ProofGrid-Key` | Implemented (reviewed) |
| Runaway retries / loops | Bounded retries (`PROOFGRID_MAX_RETRIES`), per-task timeout (`PROOFGRID_TASK_TIMEOUT_SECONDS`), sync single-process execution, active workflow cap | Partially implemented (see limitations) |
| Malicious Python code in a submitted project | User code is never imported into the app process. Compile uses `py_compile`; tests run as a subprocess with a timeout. **No container/VM/network isolation** | Partial: process isolation only |
| Unauthorized access / IDOR / multi-tenant isolation | Shared key only. There are no per-user accounts and no per-route ownership checks. All workspaces, projects and workflows are visible to any caller who has the key | Partial (disclosed) |
| Rate limiting / abuse | Per-IP limit `PROOFGRID_RATE_LIMIT_PER_MINUTE` (default 120 per minute, sliding window, before the key check; `/health` exempt); HTTP 429 with `Retry-After` | Implemented, tested |
| Dependency vulnerability scanning | No vulnerability scanner; the dependency audit only checks imports vs installed packages | Not implemented (disclosed) |

## Before public exposure

1. Set `APP_ENV=production` and `PROOFGRID_ACCESS_KEY` to a long random value, for example with `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`. Save it as a hosting secret, not in a file in the repo.
2. Set `PROOFGRID_DEMO_MODE=0` if a human must approve release publish. In demo mode the approval is logged as auto-approved.
3. Use a persistent disk for `PROOFGRID_DATA_DIR` (SQLite file, uploads, evidence, runs) and one instance/worker process. The engine is single-process and synchronous. `render.yaml` sets this up with `/var/data`.
4. Give the key only to judges and keep the repository free of it. Share the URL and key through the Devpost page or a private channel.
5. Run `PROOFGRID_ACCESS_KEY=<key> .venv/bin/python smoke_test.py` locally (it sends the header), then run `PUBLIC_URL=https://<host> PROOFGRID_ACCESS_KEY=<key> .venv/bin/python public_smoke_test.py` against the public URL. See `docs/DEPLOYMENT.md` for the full public smoke-test steps.
6. Keep the default per-IP rate limit (`PROOFGRID_RATE_LIMIT_PER_MINUTE=120`) and set `PROOFGRID_TRUST_PROXY_HEADERS=1` only behind a proxy that adds the real client IP, as `render.yaml` does.

The Freebuff preview is private to the signed-in owner and is not a public deployment.

## Sandbox policy

User-submitted projects are copied into `data/runs/project_<workspace>/proj_<name>_<id>/`. Compile checks read files only. `run_pytest` starts `sys.executable -m pytest` with `cwd` set to the project copy, a timeout, captured output, and no shell string. It inherits the server environment and the filesystem, so a malicious project can still run arbitrary code during pytest. Run on an isolated host or add container isolation before testing untrusted code.

## Secret handling

- No real credentials in the repository; `.env.example` lists variable names only.
- `data/`, `.env`, `.venv` are gitignored.
- `PROOFGRID_ACCESS_KEY`, `OPENROUTER_API_KEY`, and `NVIDIA_NIM_API_KEY` are read from the environment only.
- Test keys are placeholders such as `test-access-key`, used only in tests.

## Verify before publishing

```bash
.venv/bin/python -m pytest tests -q -p no:warnings
.venv/bin/python evaluation/run_eval.py
.venv/bin/python smoke_test.py
grep -rInE '(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16})' \
  --exclude-dir=.venv --exclude-dir=.git --exclude-dir=data .
```

Expected: only the intentional fixtures in `tests/` and `evaluation/fixtures/injected_project`.
