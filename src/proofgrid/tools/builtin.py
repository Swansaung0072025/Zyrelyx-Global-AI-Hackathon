"""Built-in deterministic tools.

All tools are read-only by default and operate on an isolated project copy on
disk. Nothing here executes user-submitted code except compile/test under the
strict limits defined in config; no network, no shell string interpolation,
no eval.
"""

from __future__ import annotations

import difflib
import importlib.metadata
import py_compile
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any, ClassVar

from proofgrid.core.config import config
from proofgrid.tools.registry import Tool, ToolResult

SAFE_EXTENSIONS = {".py", ".txt", ".md", ".json", ".toml", ".yaml", ".yml", ".cfg", ".ini", ".csv", ".lock"}
SECRET_PATTERNS = [
    ("sk-", "OpenAI-style API key"),
    ("sk-or-", "OpenRouter-style API key"),
    ("AKIA", "AWS access key id"),
    ("github_pat_", "GitHub personal access token"),
    ("ghp_", "GitHub personal access token"),
    ("secret =", "possible hardcoded secret"),
    ("password =", "possible hardcoded password"),
    ("api_key =", "possible hardcoded api key"),
]


def _safe_project_root(project_path: str) -> Path:
    root = Path(project_path).resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"project path not found: {project_path}")
    return root


def _safe_file_path(project_path: str, rel_path: str) -> Path:
    root = _safe_project_root(project_path)
    p = Path(rel_path)
    if p.is_absolute():
        raise ValueError("absolute paths not allowed")
    parts = Path(rel_path).parts
    if ".." in parts or parts[:1] == ("..",):
        raise ValueError("path traversal not allowed")
    target = (root / rel_path).resolve()
    if root not in target.parents and target != root:
        raise ValueError("path escapes project root")
    return target


class ProjectInspectTool(Tool):
    name = "project_inspect"
    description = "List files in an isolated project copy with sizes and types (read-only)."
    input_schema: ClassVar[dict[str, Any]] = {"type": "object", "properties": {"project_path": {"type": "string"}}, "required": ["project_path"]}
    read_only = True

    def execute(self, project_path: str) -> ToolResult:
        root = _safe_project_root(project_path)
        files: list[dict[str, Any]] = []
        total_bytes = 0
        try:
            for entry in sorted(root.rglob("*")):
                if entry.is_dir():
                    continue
                rel = entry.relative_to(root).as_posix()
                if any(part.startswith(".") for part in Path(rel).parts):
                    continue
                stat = entry.stat()
                total_bytes += stat.st_size
                files.append(
                    {
                        "path": rel,
                        "size": stat.st_size,
                        "extension": entry.suffix.lower(),
                        "is_text": entry.suffix.lower() in SAFE_EXTENSIONS,
                    }
                )
                if len(files) > 5000:
                    break
        except OSError as exc:
            return ToolResult(ok=False, error=f"inspection failed: {exc}")
        return ToolResult(
            ok=True,
            data={
                "root": str(root),
                "file_count": len(files),
                "total_bytes": total_bytes,
                "files": files,
            },
        )


class ReadFileTool(Tool):
    name = "read_file"
    description = "Read a bounded slice of a project file (read-only)."
    input_schema: ClassVar[dict[str, Any]] = {
        "type": "object",
        "properties": {
            "project_path": {"type": "string"},
            "rel_path": {"type": "string"},
            "max_bytes": {"type": "integer", "minimum": 1, "maximum": 1048576},
        },
        "required": ["project_path", "rel_path"],
    }
    read_only = True

    def execute(self, project_path: str, rel_path: str, max_bytes: int = 65536) -> ToolResult:
        try:
            target = _safe_file_path(project_path, rel_path)
        except ValueError as exc:
            return ToolResult(ok=False, error=str(exc))
        if not target.is_file():
            return ToolResult(ok=False, error=f"not a file: {rel_path}")
        if target.stat().st_size > config.max_file_bytes:
            return ToolResult(ok=False, error="file exceeds size limit")
        data = target.read_bytes()[: max_bytes or 65536]
        truncated = target.stat().st_size > len(data)
        try:
            content = data.decode("utf-8")
        except UnicodeDecodeError:
            return ToolResult(ok=False, error="file is not valid UTF-8 text")
        return ToolResult(
            ok=True,
            data={"rel_path": rel_path, "content": content, "truncated": truncated, "size": target.stat().st_size},
        )


class PythonCompileTool(Tool):
    name = "python_compile"
    description = "Compile-check Python files without executing them (read-only, deterministic)."
    input_schema: ClassVar[dict[str, Any]] = {
        "type": "object",
        "properties": {"project_path": {"type": "string"}, "rel_path": {"type": "string"}},
        "required": ["project_path", "rel_path"],
    }
    read_only = True

    def execute(self, project_path: str, rel_path: str) -> ToolResult:
        try:
            target = _safe_file_path(project_path, rel_path)
        except ValueError as exc:
            return ToolResult(ok=False, error=str(exc))
        if target.suffix.lower() != ".py":
            return ToolResult(ok=False, error="only .py files can be compiled")
        with tempfile.TemporaryDirectory() as tmp:
            try:
                py_compile.compile(str(target), cfile=tmp + "/__out__.pyc", doraise=True)
            except py_compile.PyCompileError as exc:
                return ToolResult(ok=False, data={"compile_ok": False, "error": str(exc)})
            except Exception as exc:  # noqa: BLE001
                return ToolResult(ok=False, data={"compile_ok": False, "error": str(exc)})
        return ToolResult(ok=True, data={"compile_ok": True, "rel_path": rel_path})


class PytestTool(Tool):
    name = "run_pytest"
    description = "Run pytest against the isolated project copy and return real results (read-only)."
    input_schema: ClassVar[dict[str, Any]] = {
        "type": "object",
        "properties": {
            "project_path": {"type": "string"},
            "timeout_seconds": {"type": "integer", "minimum": 1, "maximum": 600},
        },
        "required": ["project_path"],
    }
    read_only = True

    def execute(self, project_path: str, timeout_seconds: int = 120) -> ToolResult:
        root = _safe_project_root(project_path)
        cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short"]
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            return ToolResult(
                ok=False,
                error="test execution timed out",
                data={"timeout_seconds": timeout_seconds, "stdout": exc.stdout or "", "stderr": exc.stderr or ""},
            )
        except FileNotFoundError:
            return ToolResult(ok=False, error="pytest not available in environment")
        combined = proc.stdout + "\n" + proc.stderr
        passed = failed = collected = 0
        import re as _re

        for line in combined.splitlines():
            line = line.strip()
            m = _re.search(r"(\d+) passed", line)
            if m:
                passed = int(m.group(1))
            m = _re.search(r"(\d+) failed", line)
            if m:
                failed = int(m.group(1))
            m = _re.search(r"(\d+) error", line)
            if m:
                failed += int(m.group(1))
            m = _re.search(r"collected (\d+) items", line)
            if m:
                collected = int(m.group(1))
        tests_ok = failed == 0
        return ToolResult(
            ok=True,
            data={
                "returncode": proc.returncode,
                "stdout": proc.stdout,
                "stderr": proc.stderr,
                "passed": passed,
                "failed": failed,
                "collected": collected,
                "tests_ok": tests_ok,
            },
        )


class DependencyAuditTool(Tool):
    name = "dependency_audit"
    description = "Audit project dependencies deterministically: imports vs. installed packages, requirements.txt consistency (read-only)."
    input_schema: ClassVar[dict[str, Any]] = {"type": "object", "properties": {"project_path": {"type": "string"}}, "required": ["project_path"]}
    read_only = True

    def execute(self, project_path: str) -> ToolResult:
        root = _safe_project_root(project_path)
        imports: set[str] = set()
        for py in root.rglob("*.py"):
            if any(part.startswith(".") for part in py.relative_to(root).parts):
                continue
            try:
                text = py.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for line in text.splitlines():
                stripped = line.strip()
                if stripped.startswith(("import ", "from ")):
                    parts = stripped.split()
                    if parts[0] == "import":
                        for item in parts[1].split(","):
                            imports.add(item.split(".")[0])
                    elif parts[0] == "from" and len(parts) > 1:
                        imports.add(parts[1].split(".")[0])
        stdlib = {
            "sys", "os", "json", "re", "math", "datetime", "pathlib", "collections",
            "itertools", "functools", "typing", "subprocess", "tempfile", "uuid",
            "hashlib", "base64", "struct", "io", "csv", "xml", "html", "urllib",
        }
        installed = {dist.metadata["Name"].lower() for dist in importlib.metadata.distributions()}
        # project-local modules are satisfied by the project itself
        local_modules: set[str] = set()
        for entry in root.iterdir():
            if entry.is_file() and entry.suffix.lower() == ".py":
                local_modules.add(entry.stem)
            elif entry.is_dir() and (entry / "__init__.py").is_file():
                local_modules.add(entry.name)
        requirements: list[str] = []
        req_file = root / "requirements.txt"
        if req_file.is_file():
            requirements = [ln.strip() for ln in req_file.read_text().splitlines() if ln.strip() and not ln.startswith("#")]
        missing: list[str] = []
        for name in sorted(imports):
            if name in stdlib:
                continue
            if name.lower() in installed:
                continue
            if name in local_modules:
                continue
            missing.append(name)
        unsatisfied: list[str] = []
        for req in requirements:
            pkg = req.split("==")[0].split(">=")[0].split("~=")[0].strip().lower()
            if pkg and pkg not in installed:
                unsatisfied.append(req)
        return ToolResult(
            ok=True,
            data={
                "imports": sorted(imports),
                "missing_packages": missing,
                "unsatisfied_requirements": unsatisfied,
                "requirements_count": len(requirements),
                "audit_deterministic": True,
            },
        )


class SecretScanTool(Tool):
    name = "secret_scan"
    description = "Scan project text files for hardcoded secret-like patterns (read-only, deterministic)."
    input_schema: ClassVar[dict[str, Any]] = {"type": "object", "properties": {"project_path": {"type": "string"}}, "required": ["project_path"]}
    read_only = True

    def execute(self, project_path: str) -> ToolResult:
        root = _safe_project_root(project_path)
        findings: list[dict[str, Any]] = []
        try:
            for entry in sorted(root.rglob("*")):
                if entry.is_dir() or not entry.is_file():
                    continue
                if entry.suffix.lower() not in SAFE_EXTENSIONS:
                    continue
                if any(part.startswith(".") for part in entry.relative_to(root).parts):
                    continue
                try:
                    text = entry.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                for lineno, line in enumerate(text.splitlines(), start=1):
                    for pattern, label in SECRET_PATTERNS:
                        if pattern.lower() in line.lower():
                            findings.append(
                                {
                                    "file": entry.relative_to(root).as_posix(),
                                    "line": lineno,
                                    "pattern": pattern,
                                    "label": label,
                                    "snippet": line[:120],
                                }
                            )
                            if len(findings) >= 200:
                                break
                    if len(findings) >= 200:
                        break
                if len(findings) >= 200:
                    break
        except OSError as exc:
            return ToolResult(ok=False, error=f"scan failed: {exc}")
        return ToolResult(
            ok=True,
            data={"findings": findings, "finding_count": len(findings), "passed": len(findings) == 0},
        )


class DiffTool(Tool):
    name = "generate_diff"
    description = "Produce a unified diff between original and proposed file contents (deterministic)."
    input_schema: ClassVar[dict[str, Any]] = {
        "type": "object",
        "properties": {
            "project_path": {"type": "string"},
            "rel_path": {"type": "string"},
            "original": {"type": "string"},
            "modified": {"type": "string"},
        },
        "required": ["project_path", "rel_path", "original", "modified"],
    }
    read_only = True

    def execute(self, project_path: str, rel_path: str, original: str, modified: str) -> ToolResult:
        try:
            _safe_file_path(project_path, rel_path)
        except ValueError as exc:
            return ToolResult(ok=False, error=str(exc))
        diff = list(
            difflib.unified_diff(
                original.splitlines(keepends=True),
                modified.splitlines(keepends=True),
                fromfile=f"a/{rel_path}",
                tofile=f"b/{rel_path}",
            )
        )
        return ToolResult(
            ok=True,
            data={"rel_path": rel_path, "diff": "".join(diff), "changed": len(diff) > 0},
        )


class ArchiveSafetyTool(Tool):
    name = "archive_safety_check"
    description = "Inspect an uploaded archive for zip bombs and path traversal before extraction (read-only)."
    input_schema: ClassVar[dict[str, Any]] = {"type": "object", "properties": {"archive_path": {"type": "string"}}, "required": ["archive_path"]}
    read_only = True

    def execute(self, archive_path: str) -> ToolResult:
        path = Path(archive_path)
        if not path.is_file():
            return ToolResult(ok=False, error="archive not found")
        try:
            with zipfile.ZipFile(path) as zf:
                infos = zf.infolist()
                total_compressed = sum(i.compress_size for i in infos)
                total_uncompressed = sum(i.file_size for i in infos)
                traversal = any(".." in i.filename or i.filename.startswith("/") for i in infos)
                bomb = total_uncompressed > 100 * 1024 * 1024 or (total_compressed > 0 and total_uncompressed / max(total_compressed, 1) > 1000)
                return ToolResult(
                    ok=True,
                    data={
                        "file_count": len(infos),
                        "total_compressed_bytes": total_compressed,
                        "total_uncompressed_bytes": total_uncompressed,
                        "traversal_risk": traversal,
                        "bomb_risk": bomb,
                        "safe": not traversal and not bomb and len(infos) < 10000,
                    },
                )
        except zipfile.BadZipFile as exc:
            return ToolResult(ok=False, error=f"not a valid zip archive: {exc}")


__all__ = [
    "SAFE_EXTENSIONS",
    "SECRET_PATTERNS",
    "ArchiveSafetyTool",
    "DependencyAuditTool",
    "DiffTool",
    "ProjectInspectTool",
    "PytestTool",
    "PythonCompileTool",
    "ReadFileTool",
    "SecretScanTool",
    "_safe_file_path",
]
