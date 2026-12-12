import asyncio
import json
import time

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.user import User
from app.services.knowledge.knowledge_service import KnowledgeService


async def run_day6_eval():
    svc = KnowledgeService()
    if not svc.embedding_service.is_configured:
        print("GEMINI_API_KEY not configured; skipping live Day 6 evaluation.")
        return

    db = SessionLocal()
    try:
        user = User(
            name="Day6 Eval",
            email=f"eval_d6_{int(time.time())}@example.com",
            password_hash=hash_password("EvalPass123"),
            role="admin",
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        t0 = time.perf_counter()
        s1, _ = svc.create_source(
            db,
            source_type="resolved_bug",
            title="Collection Dashboard Cancelled Bug",
            content="Total collected returned 12000 instead of 10000 because cancelled payments were summed.",
            owner=user,
        )
        await svc.ingest_source(db, source=s1, actor="eval_runner")
        rag_ans, chunks = await svc.ask_rag(
            db,
            query="Why did collection dashboard return 12000 instead of 10000?",
            current_user=user,
        )
        elapsed_ms = int((time.perf_counter() - t0) * 1000)

        report = {
            "embedding_model": svc.embedding_service.model_name,
            "chunks_retrieved": len(chunks),
            "top_similarity": chunks[0].similarity if chunks else 0.0,
            "sources_cited": rag_ans.retrieved_sources,
            "rag_confidence": rag_ans.confidence,
            "total_latency_ms": elapsed_ms,
        }
        print(json.dumps(report, indent=2))
    finally:
        db.rollback()
        db.close()


if __name__ == "__main__":
    asyncio.run(run_day6_eval())
