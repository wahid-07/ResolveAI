import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.knowledge_ownership import (
    KnowledgeConflict,
    KnowledgeFeedback,
    KnowledgeSource,
)
from app.models.user import User
from app.schemas.knowledge_ownership import (
    KnowledgeConflictCreateRequest,
    KnowledgeConflictResponse,
    KnowledgeConflictReviewRequest,
    KnowledgeFeedbackRequest,
    KnowledgeFeedbackResponse,
    KnowledgeFeedbackReviewRequest,
    KnowledgeSearchRequest,
    KnowledgeSourceCreateRequest,
    KnowledgeSourceResponse,
)
from app.services.ai.gemini_client import AIServiceError
from app.services.knowledge.knowledge_service import KnowledgeService

router = APIRouter(prefix="/api/v1/knowledge", tags=["Knowledge & RAG"])


def get_knowledge_service() -> KnowledgeService:
    return KnowledgeService()


def _can_access_source(user: User, source: KnowledgeSource) -> bool:
    role = (user.role or "").lower()
    return (
        source.visibility != "restricted"
        or role == "admin"
        or source.owner_id == user.id
    )


@router.post(
    "/sources",
    response_model=KnowledgeSourceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_knowledge_source(
    payload: KnowledgeSourceCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    svc: KnowledgeService = Depends(get_knowledge_service),
):
    try:
        source, _ = svc.create_source(
            db,
            source_type=payload.source_type,
            title=payload.title,
            content=payload.content,
            owner=current_user,
            description=payload.description,
            source_ref=payload.source_ref,
            visibility=payload.visibility,
            validity_status=payload.validity_status,
        )
        return source
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc


@router.get("/sources", response_model=list[KnowledgeSourceResponse])
def list_knowledge_sources(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    role = (current_user.role or "").lower()
    stmt = select(KnowledgeSource).order_by(KnowledgeSource.created_at.desc())
    if role != "admin":
        stmt = stmt.where(
            (KnowledgeSource.visibility == "public")
            | (KnowledgeSource.owner_id == current_user.id)
        )
    return list(db.scalars(stmt).all())


@router.get("/sources/{source_id}", response_model=KnowledgeSourceResponse)
def get_knowledge_source(
    source_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    source = db.get(KnowledgeSource, source_id)
    if source is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge source not found"
        )
    role = (current_user.role or "").lower()
    if (
        source.visibility == "restricted"
        and role != "admin"
        and source.owner_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this knowledge source",
        )
    return source


@router.post("/sources/{source_id}/ingest", response_model=KnowledgeSourceResponse)
async def ingest_knowledge_source(
    source_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    svc: KnowledgeService = Depends(get_knowledge_service),
):
    source = db.get(KnowledgeSource, source_id)
    if source is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge source not found"
        )
    role = (current_user.role or "").lower()
    if role != "admin" and source.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only owner or admin can ingest this source",
        )
    try:
        return await svc.ingest_source(
            db, source=source, actor=f"user:{current_user.id}"
        )
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc


@router.post("/search")
async def search_knowledge(
    payload: KnowledgeSearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    svc: KnowledgeService = Depends(get_knowledge_service),
):
    try:
        results = await svc.search(
            db,
            query=payload.query,
            current_user=current_user,
            top_k=payload.top_k,
            min_similarity=payload.min_similarity,
            source_types=payload.source_types,
            include_outdated=payload.include_outdated,
        )
        return {"results": [r.model_dump() for r in results]}
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc


@router.post("/ask")
async def ask_knowledge_rag(
    payload: KnowledgeSearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    svc: KnowledgeService = Depends(get_knowledge_service),
):
    try:
        answer, chunks = await svc.ask_rag(
            db,
            query=payload.query,
            current_user=current_user,
            top_k=payload.top_k,
            include_outdated=payload.include_outdated,
        )
        return {
            "rag_answer": answer.model_dump(),
            "chunks": [c.model_dump() for c in chunks],
        }
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc


@router.post(
    "/feedback",
    response_model=KnowledgeFeedbackResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_knowledge_feedback(
    payload: KnowledgeFeedbackRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    svc: KnowledgeService = Depends(get_knowledge_service),
):
    return svc.record_feedback(
        db,
        user=current_user,
        feedback_type=payload.feedback_type,
        original_decision=payload.original_decision,
        human_correction=payload.human_correction,
        explanation=payload.explanation,
        source_id=payload.source_id,
        execution_log_id=payload.execution_log_id,
    )


@router.post(
    "/feedback/{feedback_id}/review",
    response_model=KnowledgeFeedbackResponse,
)
def review_knowledge_feedback(
    feedback_id: uuid.UUID,
    payload: KnowledgeFeedbackReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "developer")),
):
    fb = db.get(KnowledgeFeedback, feedback_id)
    if fb is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Feedback not found"
        )
    fb.review_status = payload.review_status
    fb.reviewed_by = current_user.id
    db.commit()
    db.refresh(fb)
    return fb


@router.get("/conflicts", response_model=list[KnowledgeConflictResponse])
def list_knowledge_conflicts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conflicts = list(
        db.scalars(
            select(KnowledgeConflict).order_by(KnowledgeConflict.created_at.desc())
        ).all()
    )
    if (current_user.role or "").lower() == "admin":
        return conflicts
    visible: list[KnowledgeConflict] = []
    for conflict in conflicts:
        sa = db.get(KnowledgeSource, conflict.source_a_id)
        sb = db.get(KnowledgeSource, conflict.source_b_id)
        if sa and sb and _can_access_source(current_user, sa) and _can_access_source(current_user, sb):
            visible.append(conflict)
    return visible


@router.post(
    "/conflicts",
    response_model=KnowledgeConflictResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_knowledge_conflict(
    payload: KnowledgeConflictCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    svc: KnowledgeService = Depends(get_knowledge_service),
):
    sa = db.get(KnowledgeSource, payload.source_a_id)
    sb = db.get(KnowledgeSource, payload.source_b_id)
    if sa is None or sb is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or both knowledge sources not found",
        )
    if not _can_access_source(current_user, sa) or not _can_access_source(current_user, sb):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to reference a restricted knowledge source",
        )
    return svc.record_conflict(
        db,
        source_a=sa,
        source_b=sb,
        description=payload.description,
        actor=f"user:{current_user.id}",
    )


@router.post(
    "/conflicts/{conflict_id}/review",
    response_model=KnowledgeConflictResponse,
)
def review_knowledge_conflict(
    conflict_id: uuid.UUID,
    payload: KnowledgeConflictReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "developer")),
    svc: KnowledgeService = Depends(get_knowledge_service),
):
    conflict = db.get(KnowledgeConflict, conflict_id)
    if conflict is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Conflict not found"
        )
    if payload.winning_source_id not in {conflict.source_a_id, conflict.source_b_id}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="winning_source_id must match one of the conflicting sources",
        )
    return svc.resolve_conflict(
        db,
        conflict=conflict,
        reviewer=current_user,
        winning_source_id=payload.winning_source_id,
        resolution_notes=payload.resolution_notes,
    )
