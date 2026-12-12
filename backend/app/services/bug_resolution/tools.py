import ast
import sqlite3
import sys
from pathlib import Path
from urllib.parse import urlparse

from app.services.bug_resolution.schemas import ToolEvidenceItem

PROJECT_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_SANDBOX_ROOT = PROJECT_ROOT / "sandbox_app"

FORBIDDEN_PATH_PARTS = {".env", ".git", "secrets", "credentials", "id_rsa"}
ALLOWLISTED_API_PATHS = {"/health", "/api/dashboard/metrics", "/api/collections"}
ALLOWLISTED_DB_TEMPLATES = {
    "schema": "SELECT name, sql FROM sqlite_master WHERE type='table';",
    "status_breakdown": (
        "SELECT status, COUNT(*) AS count, ROUND(SUM(amount), 2) AS total_amount "
        "FROM collection_records GROUP BY status ORDER BY status;"
    ),
    "sample_records": (
        "SELECT id, agent_name, customer_name, amount, status, collection_date "
        "FROM collection_records ORDER BY id ASC LIMIT 20;"
    ),
}


class ToolSecurityError(Exception):
    """Raised when a tool call violates sandbox security boundaries."""


def resolve_sandbox_path(relative_path: str, sandbox_root: Path = DEFAULT_SANDBOX_ROOT) -> Path:
    """Resolve a path strictly inside sandbox_root, blocking traversal and secret files."""
    if not relative_path or Path(relative_path).is_absolute():
        raise ToolSecurityError(f"Absolute or empty path rejected: {relative_path}")

    lowered = relative_path.lower()
    if any(part in lowered for part in FORBIDDEN_PATH_PARTS) or lowered.endswith((".pem", ".key")):
        raise ToolSecurityError(f"Access to sensitive file rejected: {relative_path}")

    root_resolved = sandbox_root.resolve()
    target = (root_resolved / relative_path).resolve()
    try:
        target.relative_to(root_resolved)
    except ValueError as exc:
        raise ToolSecurityError(f"Path traversal outside sandbox rejected: {relative_path}") from exc
    return target


class SandboxTools:
    """Controlled, read-only investigation tools scoped strictly to sandbox_app."""

    def __init__(self, sandbox_root: Path = DEFAULT_SANDBOX_ROOT):
        self.sandbox_root = sandbox_root.resolve()

    def inspect_logs(
        self,
        *,
        relative_log_path: str = "logs/app.log",
        severity: str | None = None,
        limit: int = 50,
    ) -> ToolEvidenceItem:
        log_path = resolve_sandbox_path(relative_log_path, self.sandbox_root)
        if not log_path.exists():
            return ToolEvidenceItem(
                tool_name="log_analyzer",
                evidence_type="logs",
                summary="Sandbox log file not found yet.",
                content="No log entries recorded.",
                file_path=relative_log_path,
                status="empty",
            )

        lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
        matched = []
        for idx, line in enumerate(lines, start=1):
            if severity and f"[{severity.upper()}]" not in line:
                continue
            matched.append(f"L{idx}: {line}")

        snippet = "\n".join(matched[-limit:]) if matched else "No matching log lines."
        return ToolEvidenceItem(
            tool_name="log_analyzer",
            evidence_type="logs",
            summary=f"Collected {len(matched)} log line(s) from {relative_log_path}",
            content=snippet,
            file_path=relative_log_path,
            status="success",
        )

    def inspect_api(self, endpoint: str = "/api/dashboard/metrics") -> ToolEvidenceItem:
        parsed = urlparse(endpoint)
        if parsed.scheme or parsed.netloc:
            raise ToolSecurityError(f"External URL rejected: {endpoint}")
        if endpoint not in ALLOWLISTED_API_PATHS:
            raise ToolSecurityError(f"Non-allowlisted sandbox endpoint rejected: {endpoint}")

        import json
        import os
        import subprocess

        script = (
            "import json; from fastapi.testclient import TestClient; "
            "from app.main import app; "
            f"c = TestClient(app); r = c.get({endpoint!r}); "
            "print(json.dumps({'status': r.status_code, 'text': r.text}))"
        )
        env = os.environ.copy()
        env["PYTHONPATH"] = str(self.sandbox_root)
        proc = subprocess.run(
            [sys.executable, "-c", script],
            cwd=str(self.sandbox_root),
            env=env,
            capture_output=True,
            text=True,
            timeout=15,
            shell=False,
        )
        if proc.returncode != 0:
            return ToolEvidenceItem(
                tool_name="api_inspector",
                evidence_type="api_response",
                summary=f"GET {endpoint} failed",
                content=(proc.stderr or proc.stdout)[-1000:],
                file_path=endpoint,
                status="error",
            )
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        status_code = payload["status"]
        return ToolEvidenceItem(
            tool_name="api_inspector",
            evidence_type="api_response",
            summary=f"GET {endpoint} -> HTTP {status_code}",
            content=payload["text"],
            file_path=endpoint,
            status="success" if status_code < 400 else "error",
        )

    def inspect_database(
        self, template_name: str = "status_breakdown", raw_sql: str | None = None
    ) -> ToolEvidenceItem:
        if raw_sql is not None:
            raise ToolSecurityError("Arbitrary SQL execution is forbidden; use allowlisted templates.")
        if template_name not in ALLOWLISTED_DB_TEMPLATES:
            raise ToolSecurityError(f"Unknown DB query template: {template_name}")

        db_path = resolve_sandbox_path("sandbox.db", self.sandbox_root)
        if not db_path.exists():
            return ToolEvidenceItem(
                tool_name="database_inspector",
                evidence_type="database",
                summary="Sandbox SQLite database not initialized yet.",
                content="sandbox.db does not exist.",
                file_path="sandbox.db",
                status="empty",
            )

        conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
        try:
            cur = conn.cursor()
            cur.execute(ALLOWLISTED_DB_TEMPLATES[template_name])
            cols = [d[0] for d in cur.description] if cur.description else []
            rows = cur.fetchall()
            formatted = [dict(zip(cols, row)) for row in rows]
            return ToolEvidenceItem(
                tool_name="database_inspector",
                evidence_type="database",
                summary=f"Executed allowlisted query '{template_name}' ({len(rows)} rows)",
                content=str(formatted),
                file_path="sandbox.db",
                status="success",
            )
        finally:
            conn.close()

    def inspect_source_code(
        self, relative_path: str = "app/services/metrics_service.py"
    ) -> ToolEvidenceItem:
        target = resolve_sandbox_path(relative_path, self.sandbox_root)
        if not target.exists() or not target.is_file():
            return ToolEvidenceItem(
                tool_name="code_inspector",
                evidence_type="source_code",
                summary=f"File not found: {relative_path}",
                content="",
                file_path=relative_path,
                status="empty",
            )
        lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
        numbered = "\n".join(f"L{i}: {line}" for i, line in enumerate(lines[:150], start=1))
        return ToolEvidenceItem(
            tool_name="code_inspector",
            evidence_type="source_code",
            summary=f"Read {len(lines)} lines from {relative_path}",
            content=numbered,
            file_path=relative_path,
            status="success",
        )

    def discover_tests(self) -> ToolEvidenceItem:
        tests_dir = resolve_sandbox_path("tests", self.sandbox_root)
        if not tests_dir.exists():
            return ToolEvidenceItem(
                tool_name="test_discovery",
                evidence_type="tests",
                summary="No tests directory found.",
                content="",
                file_path="tests",
                status="empty",
            )

        discovered = []
        for py_file in sorted(tests_dir.glob("test_*.py")):
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
            funcs = [
                node.name
                for node in ast.walk(tree)
                if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
            ]
            rel = py_file.relative_to(self.sandbox_root).as_posix()
            discovered.append(f"{rel}: {', '.join(funcs)}")

        return ToolEvidenceItem(
            tool_name="test_discovery",
            evidence_type="tests",
            summary=f"Discovered {len(discovered)} test file(s)",
            content="\n".join(discovered),
            file_path="tests",
            status="success",
        )
