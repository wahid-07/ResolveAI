import subprocess
from pathlib import Path

from app.services.bug_resolution.tools import PROJECT_ROOT


class PullRequestManager:
    """Prepares PR-ready Markdown descriptions and checks Git remote availability."""

    def __init__(self, repo_root: Path = PROJECT_ROOT):
        self.repo_root = repo_root

    def has_remote_configured(self) -> bool:
        try:
            proc = subprocess.run(
                ["git", "remote", "-v"],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                timeout=5,
                shell=False,
            )
            return bool(proc.stdout.strip())
        except Exception:
            return False

    def prepare_pull_request(
        self,
        *,
        issue_id: str,
        issue_title: str,
        root_cause: str,
        fix_explanation: str,
        target_file: str,
        diff_text: str,
        test_summary: str,
    ) -> dict:
        branch_name = f"fix/issue-{issue_id[:8]}"
        remote_available = self.has_remote_configured()

        pr_markdown = (
            f"## Fix: {issue_title}\n\n"
            f"**Issue ID:** `{issue_id}`\n"
            f"**Target Branch:** `{branch_name}`\n\n"
            f"### Root Cause\n{root_cause}\n\n"
            f"### Fix Summary\n{fix_explanation}\n\n"
            f"**Modified File:** `{target_file}`\n\n"
            f"```diff\n{diff_text.strip()}\n```\n\n"
            f"### Test Validation\n```\n{test_summary}\n```\n\n"
            f"> Human review and approval required before merge.\n"
        )

        return {
            "branch_name": branch_name,
            "remote_configured": remote_available,
            "pr_status": "ready_for_remote_push" if remote_available else "local_pr_prepared",
            "pr_url": None,
            "note": (
                "Remote GitHub PR creation is not configured (no git remote). "
                "Local PR summary prepared for human review."
                if not remote_available
                else "Remote configured; ready to push branch for human review."
            ),
            "pr_markdown": pr_markdown,
        }
