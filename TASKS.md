# ProofGrid — Tasks

State after the 2026-12-23 session (verified on Linux VM, Python 3.12.3).

## Done and verified
- [x] Phase Zero docs: ENVIRONMENT_AUDIT, RESOURCE_INVENTORY, EXISTING_PROJECT_ASSESSMENT
- [x] Product decision: PRODUCT_SELECTION, COMPETITOR_AND_DIFFERENTIATION, PRODUCT_REQUIREMENTS, SUCCESS_METRICS
- [x] Architecture: DAG engine, checkpoints, retries, timeouts, cancellation, approval gate with resume
- [x] 7 specialist agents, 8 deterministic tools, tool registry with authorization
- [x] Independent verifier (generator ≠ validator) and release decision agent
- [x] Evidence files with SHA-256 hashes; append-only JSONL log
- [x] Events table + `GET /workflows/{id}/events`; frontend timeline shows real events
- [x] Frontend intake form visible; errors shown; approval buttons wired
- [x] Approval gate: blocks, persists `blocked`, resumes on approve without re-running decided tasks; reject fails the workflow
- [x] Security: upload filename handling, allowed source roots, safe zip extraction, CORS same-origin default
- [x] Schema created on startup and by `cli db init`
- [x] Test DB isolation fixed (separate temp DB per test)
- [x] 27 pytest tests pass; 10/10 evaluation scenarios pass; smoke test passes
- [x] HTTP end-to-end verified; browser run verified with screenshot
- [x] Docs corrected to match the code

## Not done (manual or external)
- [ ] Public deployment (needs hosting account). Preview is private to the signed-in owner.
- [ ] Walkthrough video: file exists, not re-recorded on a deployed URL, not uploaded
- [ ] Devpost submission
- [ ] Eligibility and team confirmation
- [ ] Commit and push this session's changes
- [ ] Optional: authentication layer, container sandbox, GitHub/CI integration, model provider integration
