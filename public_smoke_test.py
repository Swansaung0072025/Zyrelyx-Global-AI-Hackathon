#!/usr/bin/env python3
"""ProofGrid — smoke test for a deployed public URL.

This talks to a running server over HTTP. It does not start the app and does
not use the local database. It checks:
- /health is open (200) and reports status ok
- routes without the key or with a wrong key return 401
- the key works as X-ProofGrid-Key and as HTTP Basic auth (user "proofgrid")
- catalogs return 7 agents and the 8 tools
- clean fixture runs: release_ready (waits for approval when demo mode is 0)
- defective fixture runs: blocked with at least one condition
- history, tasks, events and evidence hashes are served over HTTP

Usage:
    PUBLIC_URL="https://<service>.onrender.com" \
    PROOFGRID_ACCESS_KEY="<key>" \
    .venv/bin/python public_smoke_test.py

The key is read from the environment only and is never printed.
"""

from __future__ import annotations

import hashlib
import os
import sys
import uuid

import httpx

CLEAN = "evaluation/fixtures/clean_project"
DEFECTIVE = "evaluation/fixtures/defective_project"
EXPECTED_AGENTS = {
    "repository_inspector",
    "static_analyzer",
    "test_executor",
    "dependency_auditor",
    "remediation_proposer",
    "independent_verifier",
    "release_decision",
}
EXPECTED_TOOLS = {
    "project_inspect",
    "read_file",
    "python_compile",
    "run_pytest",
    "dependency_audit",
    "secret_scan",
    "generate_diff",
    "archive_safety_check",
}


def check(condition: bool, message: str) -> None:
    if not condition:
        print(f"  FAIL: {message}")
        raise SystemExit(1)
    print(f"  OK:   {message}")


def start_workflow(
    client: httpx.Client, headers: dict[str, str], source_path: str, name: str
) -> str:
    workspace = client.post(
        "/workspaces",
        headers=headers,
        json={
            "name": f"public-smoke-{uuid.uuid4().hex[:8]}",
            "user_email": "public-smoke@proofgrid.local",
        },
    )
    check(workspace.status_code == 200, f"create workspace (HTTP {workspace.status_code})")
    ws_id = workspace.json()["id"]

    project = client.post(
        "/projects",
        headers=headers,
        json={
            "workspace_id": ws_id,
            "name": name,
            "source_path": source_path,
            "kind": "path",
        },
    )
    check(project.status_code == 200, f"create {name} project (HTTP {project.status_code})")
    project_id = project.json()["id"]

    workflow = client.post(
        "/workflows", headers=headers, json={"project_id": project_id}
    )
    check(
        workflow.status_code == 200,
        f"create {name} workflow (HTTP {workflow.status_code})",
    )
    return workflow.json()["id"]


def main() -> None:
    base_url = os.environ.get("PUBLIC_URL", "").strip().rstrip("/")
    key = os.environ.get("PROOFGRID_ACCESS_KEY", "").strip()

    print("=" * 64)
    print("ProofGrid Public URL Smoke Test")
    print("=" * 64)
    check(base_url.startswith(("http://", "https://")), "PUBLIC_URL is set to an http(s) URL")
    check(bool(key), "PROOFGRID_ACCESS_KEY is set")
    print(f"  URL:  {base_url}")

    headers = {"X-ProofGrid-Key": key}
    try:
        client = httpx.Client(base_url=base_url, timeout=180.0, follow_redirects=True)
    except Exception as exc:  # noqa: BLE001
        check(False, f"cannot create HTTP client: {exc}")
        return

    with client:
        print("\n[1/8] Health and access gate...")
        health = client.get("/health")
        check(health.status_code == 200, f"/health returns 200 (got {health.status_code})")
        health_data = health.json()
        check(health_data.get("status") == "ok", "/health reports status ok")
        check("database" in health_data, "/health reports the database setting")
        check("access_key" not in str(health_data).lower(), "/health does not expose the access key")

        anonymous = client.get("/workspaces")
        check(anonymous.status_code == 401, f"/workspaces without key returns 401 (got {anonymous.status_code})")
        check(
            anonymous.headers.get("www-authenticate", "").lower().startswith("basic"),
            "401 response sends a Basic auth challenge",
        )

        wrong = client.get(
            "/workspaces", headers={"X-ProofGrid-Key": f"wrong-{uuid.uuid4().hex}"}
        )
        check(wrong.status_code == 401, f"wrong key returns 401 (got {wrong.status_code})")

        print("\n[2/8] Key works as header and as HTTP Basic auth...")
        by_header = client.get("/workspaces", headers=headers)
        check(by_header.status_code == 200, f"X-ProofGrid-Key returns 200 (got {by_header.status_code})")
        by_basic = client.get("/workspaces", auth=("proofgrid", key))
        check(by_basic.status_code == 200, f"Basic auth returns 200 (got {by_basic.status_code})")
        home = client.get("/", auth=("proofgrid", key))
        check(home.status_code == 200, f"home page returns 200 (got {home.status_code})")
        check("ProofGrid" in home.text, "home page contains ProofGrid")

        print("\n[3/8] Agents and tools catalogs...")
        agents = client.get("/agents", headers=headers)
        check(agents.status_code == 200, f"/agents returns 200 (got {agents.status_code})")
        agent_names = {a["name"] for a in agents.json()}
        check(agent_names == EXPECTED_AGENTS, "all 7 specialist agents are listed")
        tools = client.get("/tools", headers=headers)
        check(tools.status_code == 200, f"/tools returns 200 (got {tools.status_code})")
        tool_names = {t["name"] for t in tools.json()}
        check(EXPECTED_TOOLS.issubset(tool_names), "all 8 deterministic tools are listed")

        print("\n[4/8] Clean fixture: release_ready (approval gate when demo mode is 0)...")
        clean_id = start_workflow(client, headers, CLEAN, "clean")
        clean_run = client.post(f"/workflows/{clean_id}/run", headers=headers)
        check(clean_run.status_code == 200, f"run clean workflow (HTTP {clean_run.status_code})")
        clean_body = clean_run.json()
        clean_status = clean_body.get("status")

        if clean_status == "blocked":
            tasks = client.get(f"/workflows/{clean_id}/tasks", headers=headers).json()
            decide = next((t for t in tasks if t["agent_name"] == "release_decision"), None)
            report = ((decide or {}).get("output") or {}).get("report") or {}
            check(report.get("decision") == "release_ready", "clean report decision is release_ready")
            check(
                report.get("requires_human_approval") is True,
                "clean workflow waits for human approval (PROOFGRID_DEMO_MODE=0)",
            )
            approved = client.post(
                f"/workflows/{clean_id}/approve",
                headers=headers,
                json={"action": "release_publish", "decision": True, "decided_by": "public-smoke"},
            )
            check(approved.status_code == 200, f"approve release (HTTP {approved.status_code})")
            approved_body = approved.json()
            check(approved_body.get("status") == "completed", "approved clean workflow completes")
            report = (approved_body.get("result") or {}).get("report") or {}
            check(report.get("decision") == "release_ready", "final clean decision is release_ready")
        elif clean_status == "completed":
            report = (clean_body.get("result") or {}).get("report") or {}
            check(report.get("decision") == "release_ready", "clean decision is release_ready")
            print("  NOTE: clean workflow completed without approval; PROOFGRID_DEMO_MODE is not 0")
        else:
            check(False, f"clean workflow ended in unexpected status: {clean_status}")

        print("\n[5/8] Defective fixture: blocked...")
        bad_id = start_workflow(client, headers, DEFECTIVE, "defective")
        bad_run = client.post(f"/workflows/{bad_id}/run", headers=headers)
        check(bad_run.status_code == 200, f"run defective workflow (HTTP {bad_run.status_code})")
        bad_body = bad_run.json()
        check(bad_body.get("status") == "completed", f"defective workflow completed (got {bad_body.get('status')})")
        bad_report = (bad_body.get("result") or {}).get("report") or {}
        check(bad_report.get("decision") == "blocked", "defective report decision is blocked")
        check(len(bad_report.get("conditions") or []) > 0, "defective report has at least one condition")

        print("\n[6/8] Tasks, events and history...")
        clean_tasks = client.get(f"/workflows/{clean_id}/tasks", headers=headers)
        check(clean_tasks.status_code == 200, "tasks endpoint returns 200")
        check(len(clean_tasks.json()) == 7, f"clean workflow has 7 tasks (got {len(clean_tasks.json())})")
        events = client.get(f"/workflows/{clean_id}/events", headers=headers)
        check(events.status_code == 200, "events endpoint returns 200")
        event_types = {e["type"] for e in events.json()}
        check(
            {"workflow.created", "workflow.finished"}.issubset(event_types),
            "clean workflow events include created and finished",
        )
        history = client.get("/workflows?limit=10", headers=headers)
        check(history.status_code == 200, "workflow history returns 200")
        history_ids = {row["id"] for row in history.json()}
        check(clean_id in history_ids and bad_id in history_ids, "history lists both new workflows")

        print("\n[7/8] Evidence download and SHA-256 verification...")
        evidence = client.get(f"/workflows/{clean_id}/evidence", headers=headers)
        check(evidence.status_code == 200, "evidence list returns 200")
        evidence_rows = evidence.json()
        check(len(evidence_rows) >= 3, f"clean workflow has at least 3 evidence files (got {len(evidence_rows)})")
        first = evidence_rows[0]
        download = client.get(f"/evidence/{clean_id}/{first['kind']}", headers=headers)
        check(download.status_code == 200, f"download evidence {first['kind']} returns 200")
        actual_hash = hashlib.sha256(download.content).hexdigest()
        check(actual_hash == first["content_hash"], "downloaded evidence SHA-256 matches the recorded hash")

        print("\n[8/8] Cleanup summary...")
        print(f"  clean workflow:     {clean_id}")
        print(f"  defective workflow: {bad_id}")

    print("\n" + "=" * 64)
    print("All public smoke checks passed.")
    print("=" * 64)


if __name__ == "__main__":
    try:
        main()
    except httpx.RequestError as exc:
        print(f"\nFAIL: HTTP request failed: {exc}")
        sys.exit(1)
