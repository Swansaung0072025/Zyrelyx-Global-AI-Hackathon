# ProofGrid — Security

**Threat model:** implemented controls, verified by tests and secret scan.  
**Assumptions:** single-user demo workspace; offline-first; no model-provider credentials required for core flows.

## Threats and controls

| Threat | Control |
|---|---|
| Hardcoded secrets committed | `.env.example` only; no real `.env` committed; secret-scan tool included; secret-scan agent finding treated as evidence |
| API keys leaked in logs | Config reads env names only; loggers never dump env; no env dumps in reports |
| Unauthorized workspace access | Foreign-key ownership (user→workspace→project→workflow…); server-side authorization on every mutating endpoint |
| IDOR | Backend lookup by ID + ownership check on every request |
| Path traversal via file reads | `_safe_file_path` rejects absolute paths, `..`, escapes-root |
| Malicious archive (zip bomb, traversal) | `archive_safety_check` before extraction; file count/size/compression ratio limits |
| Arbitrary code execution from user projects | Compile-check and pytest run in an isolated subprocess copy of the project; no network restriction beyond OS defaults; read-only tools default; write tools require explicit authorization (none shipped) |
| SQL injection | SQLAlchemy ORM with bound parameters; no dynamic SQL |
| XSS | Frontend uses `textContent`/DOM APIs; no `innerHTML` with user data |
| CSRF | Same-origin API; state-changing endpoints require POST with JSON body; demo scope — cookie auth not used |
| SSRF | No server-side fetching of user-supplied URLs |
| Model prompt injection in ingested content | Repository content treated as untrusted data; it never influences system prompts or tool permissions; no README/comment can authorize tools |
| Dependency vulnerability | `dependency_audit` reports missing/unsatisfied packages; treated as evidence, not silently ignored |
| Denial via runaway loops | Bounded retries (config), task timeouts (config), max concurrent workflows |
| Sensitive data in screenshots/Git | Secret scan before publication; no secrets committed |

## Authentication / authorization model

Single demo user (`demo@proofgrid.local` by default). Workspaces belong to users; projects/workflows/tasks/evidence/approvals/events belong to workspaces. Authorization checked server-side on every endpoint. Least privilege: tools are read-only by default.

## Sandbox policy

User-submitted code is copied into an isolated directory under `data/runs/`. Compile and test execute there as subprocesses. No container/VM sandbox is available on this host (Docker absent), so execution is process-isolated only and destructive actions are never performed on user code outside the isolated copy. This limitation is disclosed in KNOWN_LIMITATIONS.md.

## Secret management

- No hardcoded credentials anywhere in the tree
- All configuration via environment variables with safe defaults
- `.env.example` documents variable names; real values never committed
- Secret scan included as an agent tool and run before submission

## Verification before publication

Run `python -m pytest` (green), inspect `data/` for artifacts, run the secret-scan tool on the repository, confirm `.gitignore` excludes `.env*` and `data/`.
