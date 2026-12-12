import math
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge_ownership import KnowledgeChunk, KnowledgeSource
from app.models.user import User
from app.services.knowledge.schemas import RetrievedChunkItem


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class VectorStore:
    """PostgreSQL-backed vector store abstraction compatible with future pgvector migration."""

    def search(
        self,
        db: Session,
        *,
        query_embedding: list[float],
        embedding_model: str,
        current_user: User,
        top_k: int = 5,
        min_similarity: float = 0.35,
        source_types: list[str] | None = None,
        include_outdated: bool = False,
    ) -> list[RetrievedChunkItem]:
        stmt = (
            select(KnowledgeChunk, KnowledgeSource)
            .join(KnowledgeSource, KnowledgeChunk.source_id == KnowledgeSource.id)
            .where(KnowledgeChunk.embedding_model == embedding_model)
            .where(KnowledgeSource.ingestion_status == "indexed")
        )
        if source_types:
            stmt = stmt.where(KnowledgeSource.source_type.in_(source_types))
        if not include_outdated:
            stmt = stmt.where(
                KnowledgeSource.validity_status.in_(["active", "conflicting"])
            )

        rows = db.execute(stmt).all()
        role = (current_user.role or "").lower()
        scored: list[RetrievedChunkItem] = []

        for chunk, source in rows:
            if source.visibility == "restricted" and role != "admin" and source.owner_id != current_user.id:
                continue
            if len(chunk.embedding) != len(query_embedding):
                continue

            sim = cosine_similarity(query_embedding, chunk.embedding)
            if sim < min_similarity:
                continue

            scored.append(
                RetrievedChunkItem(
                    chunk_id=str(chunk.id),
                    source_id=str(source.id),
                    source_title=source.title,
                    source_type=source.source_type,
                    source_version=source.version,
                    validity_status=source.validity_status,
                    created_at=source.created_at.isoformat() if source.created_at else "",
                    section_title=chunk.section_title,
                    content=chunk.content,
                    similarity=round(sim, 4),
                )
            )

        scored.sort(key=lambda item: item.similarity, reverse=True)
        return scored[:top_k]
