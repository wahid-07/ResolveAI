import os
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from app.services.bug_resolution.tools import DEFAULT_SANDBOX_ROOT

ALLOWLISTED_TEST_COMMANDS = {
    "pytest_sandbox": [sys.executable, "-m", "pytest", "-v"],
}


class TestExecutionSecurityError(Exception):
    """Raised when an unapproved test command is requested."""


@dataclass
class TestRunResult:
    command_id: str
    exit_code: int
    passed: bool
    output: str
    duration_ms: int


class SandboxTestRunner:
    """Runs allowlisted pytest suites strictly inside the sandbox directory."""

    def __init__(self, timeout_seconds: int = 30):
        self.timeout_seconds = timeout_seconds

    def run_tests(
        self,
        *,
        work_dir: Path = DEFAULT_SANDBOX_ROOT,
        command_id: str = "pytest_sandbox",
    ) -> TestRunResult:
        if command_id not in ALLOWLISTED_TEST_COMMANDS:
            raise TestExecutionSecurityError(
                f"Command '{command_id}' is not allowlisted for sandbox test execution."
            )

        cmd = ALLOWLISTED_TEST_COMMANDS[command_id]
        env = os.environ.copy()
        env["PYTHONPATH"] = "."

        start = time.perf_counter()
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(work_dir),
                env=env,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                shell=False,
            )
            duration_ms = int((time.perf_counter() - start) * 1000)
            combined = (proc.stdout + "\n" + proc.stderr).strip()
            return TestRunResult(
                command_id=command_id,
                exit_code=proc.returncode,
                passed=proc.returncode == 0,
                output=combined[-8000:],
                duration_ms=duration_ms,
            )
        except subprocess.TimeoutExpired as exc:
            duration_ms = int((time.perf_counter() - start) * 1000)
            partial = ((exc.stdout or "") + "\n" + (exc.stderr or "")).strip()
            return TestRunResult(
                command_id=command_id,
                exit_code=-1,
                passed=False,
                output=f"Test execution timed out after {self.timeout_seconds}s.\n{partial[-4000:]}",
                duration_ms=duration_ms,
            )
