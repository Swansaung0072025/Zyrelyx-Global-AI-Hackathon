# ProofGrid — Security

**Threat model:** implemented controls, verified by tests and secret scan.  
**Assumptions:** single-user demo workspace; offline-first; no model-provider credentials required for core flows.

## Threat Model

| Threat | Asset | Impact | Likelihood | Control | Status |
|---|---|---|---|---|---|
| Hardcoded secrets committed | Repository integrity | High | Medium | `.env.example` only; no real `.env` committed; secret-scan tool | ✅ Implemented |
| API keys leaked in logs | Credential confidentiality | High | Low | Config reads env names only; loggers never dump env | ✅ Implemented |
| Unauthorized workspace access | Data isolation | High | Low | Foreign-key ownership (user→workspace→project→workflow…); server-side authorization | ✅ Implemented |
| IDOR (Insecure Direct Object Reference) | Data confidentiality | High | Low | Backend lookup by ID + ownership check on every mutating request | ✅ Implemented |
| Path traversal via file reads | File system integrity | High | Low | `_safe_file_path` rejects absolute paths, `..`, escapes-root | ✅ Implemented |
| Malicious archive (zip bomb, traversal) | System availability | High | Low | `archive_safety_check` before extraction; file count/size/compression limits | ✅ Implemented |
| Arbitrary code execution from user projects | System integrity | Critical | Low | Compile-check and pytest in isolated subprocess; read-only tools default; write tools require authorization | ✅ Implemented (process isolation) |
| SQL injection | Data integrity | High | Low | SQLAlchemy ORM with bound parameters; no dynamic SQL | ✅ Implemented |
| XSS (Cross-Site Scripting) | User integrity | Medium | Low | Frontend uses `textContent`/DOM APIs; no `innerHTML` with user data | ✅ Implemented |
| CSRF (Cross-Site Request Forgery) | Action integrity | Medium | Low | Same-origin API; state-changing endpoints require POST with JSON body | ✅ Implemented |
| SSRF (Server-Side Request Forgery) | Network integrity | Medium | Low | No server-side fetching of user-supplied URLs | ✅ Implemented |
| Model prompt injection in ingested content | System integrity | High | Low | Repository content treated as untrusted data; never influences system prompts or tool permissions | ✅ Implemented |
| Dependency vulnerability | Supply chain | Medium | Medium | `dependency_audit` reports missing/unsatisfied packages as evidence | ✅ Implemented |
| Denial via runaway loops | System availability | Medium | Low | Bounded retries, task timeouts, max concurrent workflows | ✅ Implemented |
| Sensitive data in screenshots/Git | Credential confidentiality | High | Low | Secret scan before publication; no secrets committed | ✅ Implemented |

## Authentication / Authorization Model

Single demo user (`demo@proofgrid.local` by default). Workspaces belong to users; projects/workflows/tasks/evidence/approvals/events belong to workspaces. Authorization checked server-side on every endpoint. Least privilege: tools are read-only by default.

## Sandbox Policy

User-submitted code is copied into an isolated directory under `data/runs/`. Compile and test execute there as subprocesses. No container/VM sandbox is available on this host (Docker absent), so execution is process-isolated only and destructive actions are never performed on user code outside the isolated copy. This limitation is disclosed in KNOWN_LIMITATIONS.md.

## Secret Management

- No hardcoded credentials anywhere in the tree
- All configuration via environment variables with safe defaults
- `.env.example` documents variable names; real values never committed
- Secret scan included as an agent tool and run before submission

## Security Verification Checklist

Before any release, verify:

- [ ] `pytest` suite passes (19 tests)
- [ ] `smoke_test.py` passes (6/6 checks)
- [ ] Secret scan clean (run `SecretScanTool` on repository root)
- [ ] `.gitignore` excludes `.env*` and `data/`
- [ ] No hardcoded API keys in source code
- [ ] All tools have `read_only=True` by default
- [ ] All API endpoints enforce workspace ownership
- [ ] Evidence artifacts have SHA-256 content hashes
- [ ] Human approval gate blocks release publish until decided

## Verification Before Publication

Run `python -m pytest` (green), inspect `data/` for artifacts, run the secret-scan tool on the repository, confirm `.gitignore` excludes `.env*` and `data/`.
