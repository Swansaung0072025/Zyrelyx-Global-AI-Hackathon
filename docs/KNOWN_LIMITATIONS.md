# ProofGrid — Known Limitations

Honest limits of the current build (verified 2026-12-23 on Linux, Python 3.12.3):

1. **No authentication or authorization.** Single-user demo. No login, no per-user ownership checks, no rate limits. Must sit behind an authenticating proxy before public use.
2. **No live model provider by default.** Core checks are deterministic and run offline. Provider settings exist in config (Ollama, OpenRouter, NVIDIA NIM) but no agent currently calls a model, so model-backed reasoning is not part of this build.
3. **No container/VM sandbox.** Docker is unavailable on the build host. Submitted projects run pytest as a subprocess with a timeout, with the server's own filesystem and environment. Do not run untrusted projects.
4. **Tests were run with Python 3.12.3.** `pyproject.toml` declares `>=3.10`; CI lists 3.10–3.14. Only 3.12 was verified here.
5. **Single-process, synchronous execution.** `POST /workflows/{id}/run` blocks until done; there is no queue, no background worker, no concurrent workflow limit enforcement. `PROOFGRID_MAX_WORKFLOWS` is configured but not enforced.
6. **Intake is limited.** Local paths must be under allowed roots (`evaluation/fixtures`, `data/uploads` by default) or uploaded `.zip` files. No GitHub app, webhook, or CI integration.
7. **Frontend is vanilla JS.** No build toolchain. The page refreshes workflow state by polling. It does not list prior workflow history; a new workflow is created on each run.
8. **No public deployment.** The app was verified on the build VM (`127.0.0.1:3000`) and is visible to the signed-in owner in the Freebuff Browser preview panel. A stable public URL requires a hosting account (manual step). The old `trycloudflare.com` URL in earlier docs is an expired tunnel and is not valid.
9. **Walkthrough video file is present but not re-verified.** `proofgrid-walkthrough.mp4` (8.5 MB) exists in the repository from earlier work. It was not re-recorded or watched in this session, and it is not uploaded to YouTube.
10. **Adversarial testing is partial.** Covered by tests/eval: clean and defective projects, prompt-injection text, invalid path, outside-root path, traversal archive, corrupt archive, missing tool input, approval approve and reject, upload filename handling. Not covered end-to-end: model-provider outage, rate-limit responses, duplicate concurrent runs, mid-run crash recovery beyond the approval gate.
11. **Human approval gate is a workflow state, not an external side effect.** No code is published, merged, or deployed by this build. Approval records the decision and resumes or fails the workflow.

These limits are also reflected in `SECURITY.md` and `JUDGE_REVIEW.md`.
