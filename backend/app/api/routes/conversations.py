import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.ai_workflow import (
    ClassificationHistory,
    ConversationWorkflowState,
)
from app.models.conversation import Conversation
from app.models.issue import Issue
from app.models.message import Message
from app.models.user import User
from app.schemas.conversation import (
    ClassificationHistoryResponse,
    ConversationCreateRequest,
    ConversationResponse,
    MessageCreateRequest,
    MessageExchangeResponse,
    MessageResponse,
    ReclassifyRequest,
    WorkflowStateResponse,
)
from app.services.ai.gemini_client import (
    AIConfigurationError,
    AIRateLimitError,
    AIServiceError,
    AITimeoutError,
)
from app.services.ai.orchestrator import AIOrchestrator

router = APIRouter(prefix="/api/v1/conversations", tags=["Conversations"])


def get_orchestrator() -> AIOrchestrator:
    return AIOrchestrator()


def _can_access_conversation(
    db: Session, user: User, conversation: Conversation
) -> bool:
    role = (user.role or "").lower()
    if role == "admin" or conversation.user_id == user.id:
        return True
    if role == "developer":
        linked_issue = db.scalar(
            select(Issue).where(
                Issue.conversation_id == conversation.id,
                Issue.assigned_to == user.id,
            )
        )
        return linked_issue is not None
    return False


def _get_authorized_conversation(
    db: Session, conversation_id: uuid.UUID, current_user: User, write: bool = False
) -> Conversation:
    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    if write:
        if (
            conversation.user_id != current_user.id
            and (current_user.role or "").lower() != "admin"
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to modify this conversation",
            )
    elif not _can_access_conversation(db, current_user, conversation):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this conversation",
        )
    return conversation


def _raise_http_for_ai_error(exc: AIServiceError) -> None:
    if isinstance(exc, AIConfigurationError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    if isinstance(exc, AIRateLimitError):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
        ) from exc
    if isinstance(exc, AITimeoutError):
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=str(exc),
        ) from exc
    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=f"AI processing failed: {exc}",
    ) from exc


@router.post(
    "",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_conversation(
    payload: ConversationCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation = Conversation(
        user_id=current_user.id,
        title=payload.title.strip(),
        status="active",
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


@router.get("", response_model=list[ConversationResponse])
def list_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    role = (current_user.role or "").lower()
    if role == "admin":
        stmt = select(Conversation).order_by(Conversation.created_at.desc())
    else:
        stmt = (
            select(Conversation)
            .where(Conversation.user_id == current_user.id)
            .order_by(Conversation.created_at.desc())
        )
    return list(db.scalars(stmt).all())


@router.get("/{conversation_id}", response_model=ConversationResponse)
def get_conversation(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return _get_authorized_conversation(db, conversation_id, current_user)


@router.get(
    "/{conversation_id}/messages",
    response_model=list[MessageResponse],
)
def get_conversation_messages(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_authorized_conversation(db, conversation_id, current_user)
    messages = db.scalars(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
    ).all()
    return list(messages)


@router.post(
    "/{conversation_id}/messages",
    response_model=MessageExchangeResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_message(
    conversation_id: uuid.UUID,
    payload: MessageCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    orchestrator: AIOrchestrator = Depends(get_orchestrator),
):
    conversation = _get_authorized_conversation(
        db, conversation_id, current_user, write=True
    )

    try:
        result = await orchestrator.process_user_message(
            db,
            conversation=conversation,
            user_content=payload.content,
            actor_label=f"user:{current_user.id}",
        )
    except AIServiceError as exc:
        _raise_http_for_ai_error(exc)

    req_state = result.workflow_state.requirement_state or {}
    asked = req_state.get("asked_questions") or []
    follow_up = asked[-1] if asked and result.classification is None else None

    return MessageExchangeResponse(
        user_message=MessageResponse.model_validate(result.user_message),
        assistant_message=MessageResponse.model_validate(result.assistant_message),
        workflow_stage=result.workflow_state.workflow_stage,
        current_intent=result.workflow_state.current_intent,
        completeness_score=result.workflow_state.completeness_score,
        follow_up_question=follow_up,
        classification=result.workflow_state.current_classification,
        classification_confidence=result.workflow_state.classification_confidence,
        classification_reasoning=result.workflow_state.classification_reasoning,
        classification_revised=result.classification_revised,
        next_action=result.workflow_state.next_action,
        requirement_state=req_state,
        related_issue_ids=(
            result.classification.related_issue_ids if result.classification else []
        ),
    )


@router.get("/{conversation_id}/workflow", response_model=WorkflowStateResponse | None)
def get_conversation_workflow(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_authorized_conversation(db, conversation_id, current_user)
    state = db.scalar(
        select(ConversationWorkflowState).where(
            ConversationWorkflowState.conversation_id == conversation_id
        )
    )
    return state


@router.get(
    "/{conversation_id}/classification-history",
    response_model=list[ClassificationHistoryResponse],
)
def get_classification_history(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_authorized_conversation(db, conversation_id, current_user)
    entries = db.scalars(
        select(ClassificationHistory)
        .where(ClassificationHistory.conversation_id == conversation_id)
        .order_by(ClassificationHistory.created_at.asc())
    ).all()
    return list(entries)


@router.post(
    "/{conversation_id}/reclassify",
    response_model=WorkflowStateResponse,
)
async def reclassify_conversation(
    conversation_id: uuid.UUID,
    payload: ReclassifyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    orchestrator: AIOrchestrator = Depends(get_orchestrator),
):
    conversation = _get_authorized_conversation(
        db, conversation_id, current_user, write=True
    )
    try:
        state, _, _ = await orchestrator.reclassify_conversation(
            db,
            conversation=conversation,
            reason_hint=payload.reason_hint,
            actor_label=f"user:{current_user.id}",
        )
        return state
    except AIServiceError as exc:
        _raise_http_for_ai_error(exc)
