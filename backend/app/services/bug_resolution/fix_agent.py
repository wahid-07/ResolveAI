import difflib
import shutil
import tempfile
from pathlib import Path

from app.services.ai.gemini_client import GeminiCallResult, GeminiClient
from app.services.bug_resolution.schemas import FixProposalOutput
from app.services.bug_resolution.tools import (
    DEFAULT_SANDBOX_ROOT,
    SandboxTools,
    ToolSecurityError,
    resolve_sandbox_path,
)

FIX_SYSTEM_PROMPT = """You are the Fix Proposal Agent for ResolveAI.
Generate a minimal, safe, targeted code patch for the sandbox application based on the confirmed root cause.

STRICT RULES:
1. Only target files inside the sandbox (e.g. "app/services/metrics_service.py").
2. `search_snippet` MUST match existing code in the file verbatim so it can be replaced safely.
3. Keep the change minimal and include a clear test_plan and rollback_plan.
4. Return ONLY valid JSON matching the required schema."""


class FixPatchError(Exception):
    """Raised when a proposed patch cannot be safely applied."""


class FixAgent:
    def __init__(
        self,
        gemini_client: GeminiClient | None = None,
        sandbox_root: Path = DEFAULT_SANDBOX_ROOT,
    ):
        self.gemini_client = gemini_client or GeminiClient()
        self.sandbox_root = sandbox_root.resolve()
        self.tools = SandboxTools(self.sandbox_root)

    async def propose_fix(
        self,
        *,
        issue_title: str,
        root_cause: str,
        target_file: str = "app/services/metrics_service.py",
    ) -> GeminiCallResult:
        code_evidence = self.tools.inspect_source_code(target_file)
        prompt = (
            f"Issue: {issue_title}\n"
            f"Confirmed Root Cause: {root_cause}\n"
            f"Target File: {target_file}\n\n"
            f"Current File Content:\n{code_evidence.content}\n\n"
            "Propose a minimal verbatim search_snippet and replacement_snippet to fix the bug."
        )
        return await self.gemini_client.generate_structured(
            system_instruction=FIX_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_schema=FixProposalOutput,
            temperature=0.1,
        )

    def validate_target_file(self, target_file: str) -> Path:
        return resolve_sandbox_path(target_file, self.sandbox_root)

    def apply_patch_in_isolated_sandbox(
        self,
        *,
        target_file: str,
        search_snippet: str,
        replacement_snippet: str,
    ) -> tuple[Path, str, str]:
        """Copy sandbox_app to an isolated temp directory, apply patch, and return (isolated_dir, diff, original_content)."""
        source_file = self.validate_target_file(target_file)
        if not source_file.exists():
            raise FixPatchError(f"Target file does not exist: {target_file}")

        original_text = source_file.read_text(encoding="utf-8")
        if search_snippet not in original_text:
            raise FixPatchError(
                f"search_snippet not found verbatim in {target_file}; refusing unsafe patch."
            )

        isolated_dir = Path(tempfile.mkdtemp(prefix="resolveai_sandbox_"))
        shutil.copytree(
            self.sandbox_root,
            isolated_dir,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", "sandbox.db"),
        )

        isolated_target = resolve_sandbox_path(target_file, isolated_dir)
        patched_text = original_text.replace(search_snippet, replacement_snippet, 1)
        isolated_target.write_text(patched_text, encoding="utf-8")

        diff = "".join(
            difflib.unified_diff(
                original_text.splitlines(keepends=True),
                patched_text.splitlines(keepends=True),
                fromfile=f"a/{target_file}",
                tofile=f"b/{target_file}",
            )
        )
        return isolated_dir, diff, original_text
