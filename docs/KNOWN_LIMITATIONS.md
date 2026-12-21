# ProofGrid — Known Limitations

Honest, time-boxed limitations of the competition build (Dec 21–31, 2026 window):

1. **No live model provider by default.** Core flows are fully deterministic and run offline. Model-assisted planning/summarization (Ollama, OpenRouter, NVIDIA NIM) is optional and configured via env vars; no API keys are bundled. Agent reasoning quality in complex cases depends on the provider the operator supplies.
2. **No container/VM sandbox.** Docker is unavailable on this host. User-submitted code is compiled and tested in an isolated subprocess copy under `data/runs/`; destructive actions are never performed on user code. A production deployment would add container isolation and resource limits.
3. **Single-user demo workspace.** Multi-tenancy, team collaboration, and organization-level access control are post-competition work. Ownership is enforced server-side within the single-user model.
4. **No live data connectors.** Project intake is a local path or ZIP upload; no GitHub/webhooks/CI integration in this window.
5. **Frontend is vanilla JS (no build toolchain).** Chosen for reliability and zero-build deployment; appropriate for the competition scope.
6. **No background job server.** Workflows run synchronously within request timeouts; long projects are bounded by `PROOFGRID_TASK_TIMEOUT_SECONDS`.
7. **Deployment target not yet confirmed.** Cloudflare (`wrangler` authenticated) is the most immediately available path for the static frontend; the Python backend needs a Python-capable host (Render/Railway/Fly) whose account authorization is pending human confirmation. See the deployment blocker in the final status report.
8. **Walkthrough video not yet recorded.** Screen-recording availability to be confirmed; a recording script is prepared as fallback per the competition playbook.

None of these limitations affect the core judging criteria (verifiable multi-agent execution, evidence-backed decisions, deterministic validation) which are implemented and tested.
