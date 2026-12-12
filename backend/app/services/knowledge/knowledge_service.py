import hashlib
import json
import uuid
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge_ownership import (
    AuditEvent,
    KnowledgeChunk,
    KnowledgeConflict,
    KnowledgeFeedback,
    KnowledgeSource,
)
from app.models.user import User
from app.services.ai.gemini_client import GeminiClient
from app.services.knowledge.chunker import chunk_text
from app.services.knowledge.embedding_service import EmbeddingService
from app.services.knowledge.schemas import RAGAnswerOutput, RetrievedChunkItem
from app.services.knowledge.vector_store import VectorStore

RAG_SYSTEM_PROMPT = """You are the Knowledge & RAG Agent for ResolveAI.
Answer the user's question using ONLY the retrieved historical knowledge chunks.

STRICT RULES:
1. Cite exact source titles, versions, and timestamps in `retrieved_sources`, `source_versions`, and `source_timestamps`.
2. Never invent historical incidents, root causes, or sources not present in the retrieved chunks.
3. If two retrieved sources contradict each other or one is marked `conflicting`/`outdated`, explicitly describe the contradiction in `conflicting_information` and set `requires_human_review = true`.
4. If retrieved chunks do not answer the question, state clearly that evidence is insufficient and list what is missing in `unsupported_claims`.
5. Return ONLY valid JSON matching the required schema."""


class KnowledgeService:
    def __init__(
        self,
        gemini_client: GeminiClient | None = None,
        embedding_service: EmbeddingService | None = None,
        vector_store: VectorStore | None = None,
    ):
        self.gemini_client = gemini_client or GeminiClient()
        self.embedding_service = embedding_service or EmbeddingService()
        self.vector_store = vector_store or VectorStore()

    @staticmethod
    def compute_hash(content: str) -> str:
        return hashlib.sha256(content.strip().encode("utf-8")).hexdigest()

    def create_source(
        self,
        db: Session,
        *,
        source_type: str,
        title: str,
        content: str,
        owner: User,
        description: str = "",
        source_ref: str | None = None,
        visibility: str = "public",
        validity_status: str = "active",
    ) -> tuple[KnowledgeSource, bool]:
        cleaned = (content or "").strip()
        if not cleaned:
            raise ValueError("Knowledge source content cannot be empty")

        content_hash = self.compute_hash(cleaned)
        existing = db.scalar(
            select(KnowledgeSource).where(
                KnowledgeSource.content_hash == content_hash,
                KnowledgeSource.title == title.strip(),
            )
        )
        if existing is not None:
            return existing, True

        source = KnowledgeSource(
            source_type=source_type,
            title=title.strip(),
            description=description,
            source_ref=source_ref,
            content=cleaned,
            version=1,
            owner_id=owner.id,
            visibility=visibility,
            validity_status=validity_status,
            approval_status="approved",
            content_hash=content_hash,
            ingestion_status="pending",
        )
        db.add(source)
        db.flush()
        db.add(
            AuditEvent(
                actor=f"user:{owner.id}",
                action="knowledge_source_created",
                entity_type="knowledge_source",
                entity_id=str(source.id),
                new_state=source.title,
                reason=f"type={source.source_type}",
            )
        )
        db.commit()
        db.refresh(source)
        return source, False

    async def ingest_source(
        self, db: Session, *, source: KnowledgeSource, actor: str
    ) -> KnowledgeSource:
        try:
            chunks = chunk_text(source.content)
            vectors = await self.embedding_service.embed_texts(
                [c.content for c in chunks]
            )
            # Remove old chunks if re-ingesting
            old_chunks = db.scalars(
                select(KnowledgeChunk).where(KnowledgeChunk.source_id == source.id)
            ).all()
            for oc in old_chunks:
                db.delete(oc)

            for chunk, vec in zip(chunks, vectors):
                db.add(
                    KnowledgeChunk(
                        source_id=source.id,
                        chunk_index=chunk.chunk_index,
                        section_title=chunk.section_title,
                        content=chunk.content,
                        embedding=vec,
                        embedding_model=self.embedding_service.model_name,
                        embedding_dim=len(vec),
                    )
                )

            source.ingestion_status = "indexed"
            source.ingestion_error = None
            db.add(
                AuditEvent(
                    actor=actor,
                    action="knowledge_ingested",
                    entity_type="knowledge_source",
                    entity_id=str(source.id),
                    new_state=f"indexed ({len(chunks)} chunks)",
                )
            )
            db.commit()
            db.refresh(source)
            return source
        except Exception as exc:
            source.ingestion_status = "failed"
            source.ingestion_error = str(exc)
            db.commit()
            raise

    async def search(
        self,
        db: Session,
        *,
        query: str,
        current_user: User,
        top_k: int = 5,
        min_similarity: float = 0.35,
        source_types: list[str] | None = None,
        include_outdated: bool = False,
    ) -> list[RetrievedChunkItem]:
        q_vec = await self.embedding_service.embed_query(query)
        return self.vector_store.search(
            db,
            query_embedding=q_vec,
            embedding_model=self.embedding_service.model_name,
            current_user=current_user,
            top_k=top_k,
            min_similarity=min_similarity,
            source_types=source_types,
            include_outdated=include_outdated,
        )

    async def ask_rag(
        self,
        db: Session,
        *,
        query: str,
        current_user: User,
        top_k: int = 5,
        include_outdated: bool = True,
    ) -> tuple[RAGAnswerOutput, list[RetrievedChunkItem]]:
        chunks = await self.search(
            db,
            query=query,
            current_user=current_user,
            top_k=top_k,
            min_similarity=0.35,
            include_outdated=include_outdated,
        )
        if not chunks:
            return (
                RAGAnswerOutput(
                    answer="No sufficiently relevant historical knowledge was found for this query.",
                    confidence=0.0,
                    requires_human_review=True,
                ),
                [],
            )

        prompt = (
            f"User Question: {query}\n\n"
            f"Retrieved Knowledge Chunks:\n"
            f"{json.dumps([c.model_dump() for c in chunks], indent=2)}\n\n"
            "Synthesize a grounded answer citing the retrieved sources, versions, and timestamps, "
            "and flag any outdated or conflicting information."
        )
        res = await self.gemini_client.generate_structured(
            system_instruction=RAG_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_schema=RAGAnswerOutput,
            temperature=0.1,
        )
        return res.parsed, chunks

    def record_feedback(
        self,
        db: Session,
        *,
        user: User,
        feedback_type: str,
        original_decision: str,
        human_correction: str,
        explanation: str = "",
        source_id: uuid.UUID | None = None,
        execution_log_id: uuid.UUID | None = None,
    ) -> KnowledgeFeedback:
        fb = KnowledgeFeedback(
            user_id=user.id,
            source_id=source_id,
            execution_log_id=execution_log_id,
            feedback_type=feedback_type,
            original_decision=original_decision,
            human_correction=human_correction,
            explanation=explanation,
            review_status="pending",
        )
        db.add(fb)
        db.add(
            AuditEvent(
                actor=f"user:{user.id}",
                action="knowledge_feedback_submitted",
                entity_type="knowledge_feedback",
                entity_id=str(fb.id),
                previous_state=original_decision,
                new_state=human_correction,
                reason=explanation,
            )
        )
        db.commit()
        db.refresh(fb)
        return fb

    def record_conflict(
        self,
        db: Session,
        *,
        source_a: KnowledgeSource,
        source_b: KnowledgeSource,
        description: str,
        actor: str,
    ) -> KnowledgeConflict:
        newer = (
            source_b
            if (source_b.created_at and source_a.created_at and source_b.created_at >= source_a.created_at)
            else source_a
        )
        source_a.validity_status = "conflicting"
        source_b.validity_status = "conflicting"
        conflict = KnowledgeConflict(
            source_a_id=source_a.id,
            source_b_id=source_b.id,
            description=description,
            newer_source_id=newer.id,
            status="detected",
        )
        db.add(conflict)
        db.add(
            AuditEvent(
                actor=actor,
                action="knowledge_conflict_detected",
                entity_type="knowledge_conflict",
                entity_id=str(conflict.id),
                reason=description,
            )
        )
        db.commit()
        db.refresh(conflict)
        return conflict

    def resolve_conflict(
        self,
        db: Session,
        *,
        conflict: KnowledgeConflict,
        reviewer: User,
        winning_source_id: uuid.UUID,
        resolution_notes: str,
    ) -> KnowledgeConflict:
        sa = db.get(KnowledgeSource, conflict.source_a_id)
        sb = db.get(KnowledgeSource, conflict.source_b_id)
        if sa and sb:
            if sa.id == winning_source_id:
                sa.validity_status = "active"
                sb.validity_status = "superseded"
            else:
                sb.validity_status = "active"
                sa.validity_status = "superseded"

        conflict.status = "resolved"
        conflict.resolution_notes = resolution_notes
        conflict.reviewed_by = reviewer.id
        conflict.resolved_at = datetime.now(timezone.utc)
        db.add(
            AuditEvent(
                actor=f"user:{reviewer.id}",
                action="knowledge_conflict_resolved",
                entity_type="knowledge_conflict",
                entity_id=str(conflict.id),
                new_state=f"winning_source={winning_source_id}",
                reason=resolution_notes,
            )
        )
        db.commit()
        db.refresh(conflict)
        return conflict
