import pytest

from app.services.bug_resolution.fix_agent import FixAgent
from app.services.bug_resolution.test_runner import (
    SandboxTestRunner,
    TestExecutionSecurityError,
)
from app.services.bug_resolution.tools import SandboxTools, ToolSecurityError


def test_sandbox_tools_collect_real_evidence():
    tools = SandboxTools()

    api_ev = tools.inspect_api("/api/dashboard/metrics")
    assert api_ev.status == "success"
    assert "12000.0" in api_ev.content

    db_ev = tools.inspect_database("status_breakdown")
    assert db_ev.status == "success"
    assert "cancelled" in db_ev.content

    code_ev = tools.inspect_source_code("app/services/metrics_service.py")
    assert code_ev.status == "success"
    assert 'r.status != "pending"' in code_ev.content

    test_ev = tools.discover_tests()
    assert test_ev.status == "success"
    assert "test_dashboard_metrics_excludes_cancelled_payments" in test_ev.content

    log_ev = tools.inspect_logs()
    assert log_ev.tool_name == "log_analyzer"


@pytest.mark.parametrize(
    "bad_path",
    [
        "../.env",
        "../../backend/app/core/config.py",
        ".env",
        "secrets/key.pem",
        "C:/Windows/System32/drivers/etc/hosts",
    ],
)
def test_path_traversal_and_secret_access_rejected(bad_path):
    tools = SandboxTools()
    with pytest.raises(ToolSecurityError):
        tools.inspect_source_code(bad_path)

    fix_agent = FixAgent()
    with pytest.raises(ToolSecurityError):
        fix_agent.validate_target_file(bad_path)


def test_arbitrary_sql_and_external_url_rejected():
    tools = SandboxTools()
    with pytest.raises(ToolSecurityError):
        tools.inspect_database(raw_sql="DROP TABLE collection_records;")
    with pytest.raises(ToolSecurityError):
        tools.inspect_api("https://example.com/api")


def test_arbitrary_test_command_rejected():
    runner = SandboxTestRunner()
    with pytest.raises(TestExecutionSecurityError):
        runner.run_tests(command_id="rm_rf_everything")
