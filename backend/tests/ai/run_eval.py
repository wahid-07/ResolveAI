import asyncio
import json
import time
from pathlib import Path

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.conversation import Conversation
from app.models.user import User
from app.core.security import hash_password
from app.services.ai.gemini_client import GeminiClient
from app.services.ai.orchestrator import AIOrchestrator


async def run_evaluation():
    cases_path = Path(__file__).parent / "evaluation_cases.json"
    cases = json.loads(cases_path.read_text(encoding="utf-8"))

    client = GeminiClient()
    if not client.is_configured:
        print("GEMINI_API_KEY is not configured. Skipping live AI evaluation.")
        return

    db = SessionLocal()
    orchestrator = AIOrchestrator(client)
    results = []

    try:
        user = User(
            name="Eval Runner",
            email=f"eval_{int(time.time())}@example.com",
            password_hash=hash_password("EvalPass123"),
            role="user",
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        for case in cases:
            conv = Conversation(user_id=user.id, title=case["id"], status="active")
            db.add(conv)
            db.commit()
            db.refresh(conv)

            last_res = None
            t0 = time.perf_counter()
            for msg in case["turns"]:
                last_res = await orchestrator.process_user_message(
                    db, conversation=conv, user_content=msg, actor_label="eval_runner"
                )
            elapsed_ms = int((time.perf_counter() - t0) * 1000)

            actual_stage = last_res.workflow_state.workflow_stage
            actual_cat = last_res.workflow_state.current_classification
            passed = (
                actual_cat == case["expected_category"]
                if case["expected_category"] is not None
                else actual_stage == case["expected_stage"]
            )
            results.append(
                {
                    "id": case["id"],
                    "passed": passed,
                    "expected_category": case["expected_category"],
                    "actual_category": actual_cat,
                    "actual_stage": actual_stage,
                    "completeness": last_res.workflow_state.completeness_score,
                    "latency_ms": elapsed_ms,
                }
            )
    finally:
        db.rollback()
        db.close()

    passed_count = sum(1 for r in results if r["passed"])
    print(f"Evaluation complete: {passed_count}/{len(results)} cases matched expectations")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    asyncio.run(run_evaluation())
