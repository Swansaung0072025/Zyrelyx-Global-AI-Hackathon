import os
import tempfile
from pathlib import Path
from proofgrid.tools.builtin import (
    ProjectInspectTool,
    ReadFileTool,
    PythonCompileTool,
    SecretScanTool,
    DiffTool,
    ArchiveSafetyTool,
)


def _fixture(name):
    return str(Path(__file__).parent / "fixtures" / name)


def test_compile_ok_and_fail(tmp_path):
    good = tmp_path / "good.py"
    good.write_text("x = 1\n")
    assert PythonCompileTool().execute(project_path=str(tmp_path), rel_path="good.py").ok is True
    bad = tmp_path / "bad.py"
    bad.write_text("def f(\n")
    res = PythonCompileTool().execute(project_path=str(tmp_path), rel_path="bad.py")
    assert res.ok is False
    assert res.data and res.data.get("compile_ok") is False


def test_secret_scan_detects(tmp_path):
    (tmp_path / "cfg.py").write_text('API_KEY = "sk-1234567890abcdef"\n')
    res = SecretScanTool().execute(project_path=str(tmp_path))
    assert res.ok
    assert res.data["finding_count"] > 0
    assert any(f["pattern"] == "sk-" for f in res.data["findings"])


def test_diff_tool(tmp_path):
    res = DiffTool().execute(
        project_path=str(tmp_path),
        rel_path="a.py",
        original="x = 1\n",
        modified="x = 2\n",
    )
    assert res.ok
    assert res.data["changed"] is True
    assert "-x = 1" in res.data["diff"] or "+x = 2" in res.data["diff"]


def test_archive_safety_rejects_traversal(tmp_path):
    import zipfile
    bad = tmp_path / "evil.zip"
    with zipfile.ZipFile(bad, "w") as zf:
        zf.writestr("../escape.txt", "x")
    res = ArchiveSafetyTool().execute(archive_path=str(bad))
    assert res.ok
    assert res.data["safe"] is False
    assert res.data["traversal_risk"] is True
