import os

import json
import tempfile
import uuid

import sys
sys.path.insert(0, "src")

from fastapi.testclient import TestClient
from proofgrid.api.app import app


def test_api_health_endpoint():
    """Health endpoint returns ok with database and model provider info."""
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "database" in data
    assert "model_provider" in data


def test_api_agents_endpoint():
    """Agents endpoint returns all 7 specialist agents."""
    client = TestClient(app)
    resp = client.get("/agents")
    assert resp.status_code == 200
    agents = resp.json()
    assert len(agents) == 7
    names = {a["name"] for a in agents}
    expected = {
        "repository_inspector", "static_analyzer", "test_executor",
        "dependency_auditor", "remediation_proposer",
        "independent_verifier", "release_decision",
    }
    assert names == expected


def test_api_tools_endpoint():
    """Tools endpoint returns all deterministic tools."""
    client = TestClient(app)
    resp = client.get("/tools")
    assert resp.status_code == 200
    tools = resp.json()
    tool_names = {t["name"] for t in tools}
    expected = {
        "project_inspect", "read_file", "python_compile", "run_pytest",
        "dependency_audit", "secret_scan", "generate_diff", "archive_safety_check",
    }
    assert expected.issubset(tool_names)
    for t in tools:
        assert "read_only" in t
        assert "input_schema" in t
