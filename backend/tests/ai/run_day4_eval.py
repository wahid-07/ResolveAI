import asyncio
import json
import time

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.issue import Issue
from app.models.user import User
from app.services.ai.gemini_client import GeminiClient
from app.services.bug_resolution.fix_agent import FixAgent
from app.services.bug_resolution.investigation_orchestrator import (
    InvestigationOrchestrator,
)
from app.services.bug_resolution.test_runner import SandboxTestRunner


async def run_day4_eval():
    client = GeminiClient()
    if not client.is_configured:
        print("GEMINI_API_KEY not configured; skipping live Day 4 evaluation.")
        return

    db = SessionLocal()
    orchestrator = InvestigationOrchestrator(gemini_client=client)
    fix_agent = FixAgent(gemini_client=client)
    runner = SandboxTestRunner()

    try:
        user = User(
            name="Day4 Eval",
            email=f"eval_d4_{int(time.time())}@example.com",
            password_hash=hash_password("EvalPass123"),
            role="admin",
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        issue = Issue(
            title="Collection dashboard is showing incorrect numbers",
            description="Dashboard shows 12000 instead of 10000.",
            category="bug",
            priority="high",
            expected_behavior="10000.0",
            actual_behavior="12000.0",
            created_by=user.id,
        )
        db.add(issue)
        db.commit()
        db.refresh(issue)

        t0 = time.perf_counter()
        inv, evidence, rca = await orchestrator.run_investigation(db, issue=issue)
        rca_ms = int((time.perf_counter() - t0) * 1000)

        t1 = time.perf_counter()
        fix_call = await fix_agent.propose_fix(
            issue_title=issue.title,
            root_cause=inv.root_cause or rca.summary,
        )
        fix_ms = int((time.perf_counter() - t1) * 1000)
        fix_out = fix_call.parsed

        isolated_dir, _, _ = fix_agent.apply_patch_in_isolated_sandbox(
            target_file=fix_out.target_file,
            search_snippet=fix_out.search_snippet,
            replacement_snippet=fix_out.replacement_snippet,
        )
        test_res = runner.run_tests(work_dir=isolated_dir)

        report = {
            "evidence_count": len(evidence),
            "tools_executed": [e.tool_name for e in evidence],
            "root_cause_confirmed": inv.is_root_cause_confirmed,
            "rca_confidence": inv.confidence,
            "rca_latency_ms": rca_ms,
            "fix_latency_ms": fix_ms,
            "isolated_test_passed": test_res.passed,
            "isolated_test_exit_code": test_res.exit_code,
        }
        print(json.dumps(report, indent=2))
    finally:
        db.rollback()
        db.close()


if __name__ == "__main__":
    asyncio.run(run_day4_eval())
