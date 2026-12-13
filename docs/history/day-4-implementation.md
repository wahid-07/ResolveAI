# ResolveAI – Day 4 Implementation Guide

## 1. Sandbox Application (`sandbox_app/`)
- Isolated FastAPI + SQLite collection management demo app.
- Deterministic seed data: expected `total_collected = 10000.0`, `pending_amount = 4000.0`, `recovery_percentage = 71.43`.
- Intentional bug in `sandbox_app/app/services/metrics_service.py`: filters `r.status != "pending"`, including `cancelled` records (`2000.0`) so `total_collected` returns `12000.0`.
- Baseline `pytest` in `sandbox_app/` fails on `test_dashboard_metrics_excludes_cancelled_payments` (`12000.0 != 10000.0`).

## 2. Controlled Investigation Tools (`app/services/bug_resolution/tools.py`)
- **LogAnalyzerTool (`inspect_logs`):** Reads `sandbox_app/logs/app.log` with severity filtering and line references.
- **APIInspectorTool (`inspect_api`):** Executes allowlisted read-only GETs (`/health`, `/api/dashboard/metrics`, `/api/collections`) in an isolated subprocess; rejects external URLs.
- **DatabaseInspectorTool (`inspect_database`):** Executes allowlisted read-only SQLite templates on `sandbox_app/sandbox.db` (`?mode=ro`); rejects arbitrary SQL.
- **CodeInspectorTool (`inspect_source_code`):** Reads files strictly inside `sandbox_app/`; rejects path traversal (`..`), absolute paths, and secret files (`.env`, `.pem`, `.key`).
- **TestDiscoveryTool (`discover_tests`):** AST-parses `sandbox_app/tests/test_*.py` to list test coverage.

## 3. Root Cause Analysis, Fix Approval, Test Runner & Recovery
- `InvestigationOrchestrator` selects tools dynamically, persists `InvestigationEvidence`, and runs `RootCauseAnalyzer` (Gemini structured output).
- `FixAgent` proposes a verbatim patch; `POST /investigations/{id}/approve-fix` enforces RBAC (`admin` or `developer` only).
- `SandboxTestRunner` applies approved patches in an isolated temporary copy (`tempfile.mkdtemp` + `shutil.copytree`) and runs allowlisted `pytest` (`shell=False`, timeout 30s).
- `RecoveryManager` analyzes failed tests with bounded retries (`MAX_RECOVERY_ATTEMPTS = 2`) and generates a structured Escalation Report when unresolved.
- `PullRequestManager` checks `git remote -v` and prepares a local branch + PR-ready Markdown summary without ever fabricating a remote PR URL or auto-merging.
