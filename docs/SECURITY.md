# ProofGrid — Security

**Scope:** single-user demo build, offline-first. No authentication in this build. This file states what is implemented and what is not.

## Threat model and controls

| Threat | Control | Status |
|---|---|---|
| Upload filename path traversal | Upload accepts only `[A-Za-z0-9][A-Za-z0-9._-]*.zip`, checks zip magic, stores under a generated UUID name in `data/uploads/` | Implemented, tested |
| Reading arbitrary host folders via `source_path` | Intake resolves the path and rejects anything outside `PROOFGRID_ALLOWED_SOURCE_ROOTS` (default: `evaluation/fixtures`, `data/uploads`) | Implemented, tested, verified over HTTP (400) |
| Zip bomb / traversal archive / symlink archive | `archive_safety_check` before extraction; extraction is member-by-member with `..`, absolute path, backslash, symlink, count and 100 MB size limits; target must resolve inside the project directory | Implemented, tested |
| Path traversal in file tools | `_safe_file_path` rejects absolute paths, `..`, and escapes from the project root | Implemented, tested |
| Prompt injection in repository content | Repository text is only read and pattern-scanned; tools never treat it as instructions; no model is called for core checks | Implemented; fixture `evaluation/fixtures/injected_project` still yields `blocked` |
| Secret leakage in logs / source | Config reads env names only; `.env` and `data/` are gitignored; secret scan of the repo finds only intentional test fixtures | Verified by grep on 2026-12-23 |
| XSS in frontend | DOM built with `textContent` / `createElement`; no user data written through `innerHTML` | Implemented (reviewed) |
| SQL injection | SQLAlchemy ORM with bound parameters | Implemented (reviewed) |
| SSRF | No server-side fetch of user-supplied URLs | Implemented (reviewed) |
| CSRF | Same-origin API by default; CORS middleware is only enabled with an explicit `PROOFGRID_CORS_ORIGINS` list and no credentials | Implemented (reviewed) |
| Runaway retries / loops | Bounded retries (`PROOFGRID_MAX_RETRIES`), per-task timeout (`PROOFGRID_TASK_TIMEOUT_SECONDS`), sync single-process execution | Partially implemented (see limitations) |
| Malicious Python code in a submitted project | User code is never imported into the app process. Compile uses `py_compile`; tests run as a subprocess with a timeout. **No container/VM/network isolation** | Partial: process isolation only |
| Unauthorized access / IDOR / multi-tenant isolation | **Not implemented.** There is no login and no per-user authorization. All workspaces, projects and workflows are readable and runnable by any caller | Not implemented (disclosed) |
| Rate limiting / abuse | **Not implemented** | Not implemented (disclosed) |
| Dependency vulnerability scanning | No vulnerability scanner; the dependency audit only checks imports vs installed packages | Not implemented (disclosed) |

## Authentication and authorization

**This build has no authentication.** It is a single-user demo. Workspace and user IDs exist in the database for data modelling only, and no endpoint checks who is calling. The README, KNOWN_LIMITATIONS.md and JUDGE_REVIEW.md say so.

Before any public deployment, add an authenticating reverse proxy or session auth and ownership checks on every route. Do not expose this server directly to the internet.

## Sandbox policy

User-submitted projects are copied into `data/runs/project_<workspace>/proj_<name>_<id>/`. Compile checks read files only. `run_pytest` starts `sys.executable -m pytest` with `cwd` set to the project copy, a timeout, captured output, and no shell string. It inherits the server environment and the filesystem, so a malicious project can still run arbitrary code during pytest. Run on an isolated host or add container isolation before testing untrusted code.

## Secret handling

- No real credentials in the repository; `.env.example` lists variable names only.
- `data/`, `.env`, `.venv` are gitignored.
- Optional model provider keys (`OPENROUTER_API_KEY`, `NVIDIA_NIM_API_KEY`) are read from the environment only.

## Verify before publishing

```bash
.venv/bin/python -m pytest tests -q -p no:warnings
.venv/bin/python evaluation/run_eval.py
.venv/bin/python smoke_test.py
grep -rInE '(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16})' \
  --exclude-dir=.venv --exclude-dir=.git --exclude-dir=data .
```

Expected: only the intentional fixtures in `tests/` and `evaluation/fixtures/injected_project`.
