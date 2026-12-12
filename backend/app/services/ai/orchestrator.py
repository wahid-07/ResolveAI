import uuid
from dataclasses import dataclass
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ai_workflow import (
    AIExecutionLog,
    ClassificationHistory,
    ConversationWorkflowState,
)
from app.models.conversation import Conversation
from app.models.message import Message
from app.services.ai.classification_agent import ClassificationAgent
from app.services.ai.gemini_client import AIServiceError, GeminiClient
from app.services.ai.requirement_agent import RequirementAgent
from app.services.ai.schemas import (
    ClassificationAgentOutput,
    RequirementAgentOutput,
    RequirementState,
    WorkflowStage,
)


@dataclass
class OrchestratorResult:
    user_message: Message
    assistant_message: Message
    workflow_state: ConversationWorkflowState
    classification: ClassificationAgentOutput | None
    classification_revised: bool


class AIOrchestrator:
    """Central brain coordinating RequirementAgent, ClassificationAgent, and persistent state."""

    def __init__(self, gemini_client: GeminiClient | None = None):
        self.gemini_client = gemini_client or GeminiClient()
        self.requirement_agent = RequirementAgent(self.gemini_client)
        self.classification_agent = ClassificationAgent(self.gemini_client)

    def _get_or_create_workflow_state(
        self, db: Session, conversation_id: uuid.UUID
    ) -> ConversationWorkflowState:
        state = db.scalar(
            select(ConversationWorkflowState).where(
                ConversationWorkflowState.conversation_id == conversation_id
            )
        )
        if state is None:
            state = ConversationWorkflowState(
                conversation_id=conversation_id,
                workflow_stage=WorkflowStage.GATHERING_REQUIREMENTS.value,
                requirement_state=RequirementState().model_dump(),
                completeness_score=0,
            )
            db.add(state)
            db.flush()
        return state

    def _load_history(
        self, db: Session, conversation_id: uuid.UUID
    ) -> list[dict[str, str]]:
        messages = db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
        ).all()
        return [{"sender": m.sender, "content": m.content} for m in messages]

    def _log_execution(
        self,
        db: Session,
        *,
        conversation_id: uuid.UUID,
        agent_name: str,
        operation: str,
        model_name: str,
        status: str,
        latency_ms: int = 0,
        token_usage: dict[str, int] | None = None,
        error_message: str | None = None,
    ) -> None:
        log = AIExecutionLog(
            conversation_id=conversation_id,
            agent_name=agent_name,
            operation=operation,
            model_name=model_name,
            status=status,
            latency_ms=latency_ms,
            token_usage=token_usage or {},
            error_message=error_message,
        )
        db.add(log)

    async def process_user_message(
        self,
        db: Session,
        *,
        conversation: Conversation,
        user_content: str,
        actor_label: str = "ai_orchestrator",
    ) -> OrchestratorResult:
        cleaned_content = user_content.strip()

        # Persist user message first so it is never lost if Gemini fails
        user_msg = Message(
            conversation_id=conversation.id,
            sender="user",
            content=cleaned_content,
        )
        if conversation.title == "New Conversation":
            conversation.title = cleaned_content[:60]

        db.add(user_msg)
        workflow_state = self._get_or_create_workflow_state(db, conversation.id)
        db.commit()
        db.refresh(user_msg)
        db.refresh(workflow_state)

        history = self._load_history(db, conversation.id)
        current_req_state = RequirementState.model_validate(
            workflow_state.requirement_state or {}
        )

        # Step 1: Requirement Gathering Agent
        try:
            req_call = await self.requirement_agent.analyze(
                latest_message=cleaned_content,
                history=history,
                current_state=current_req_state,
                current_classification=workflow_state.current_classification,
            )
        except AIServiceError as exc:
            self._log_execution(
                db,
                conversation_id=conversation.id,
                agent_name="requirement_agent",
                operation="analyze_requirements",
                model_name=self.gemini_client.model_name,
                status="failed",
                error_message=str(exc),
            )
            db.commit()
            raise

        req_output: RequirementAgentOutput = req_call.parsed
        self._log_execution(
            db,
            conversation_id=conversation.id,
            agent_name="requirement_agent",
            operation="analyze_requirements",
            model_name=req_call.model_name,
            status="success",
            latency_ms=req_call.latency_ms,
            token_usage=req_call.token_usage,
        )

        updated_req_state = req_output.requirement_state
        if (
            req_output.next_question
            and req_output.next_question not in updated_req_state.asked_questions
        ):
            updated_req_state.asked_questions.append(req_output.next_question)

        workflow_state.requirement_state = updated_req_state.model_dump()
        workflow_state.current_intent = updated_req_state.intent or None
        workflow_state.completeness_score = updated_req_state.completeness_score

        classification_output: ClassificationAgentOutput | None = None
        classification_revised = False
        assistant_text = req_output.assistant_reply

        # Step 2: Classification Agent (when ready OR when revising existing classification)
        should_classify = (
            updated_req_state.ready_for_classification
            or workflow_state.current_classification is not None
        )

        if should_classify:
            try:
                cls_call = await self.classification_agent.classify(
                    db,
                    latest_message=cleaned_content,
                    history=history,
                    requirement_state=updated_req_state,
                    previous_classification=workflow_state.current_classification,
                )
            except AIServiceError as exc:
                self._log_execution(
                    db,
                    conversation_id=conversation.id,
                    agent_name="classification_agent",
                    operation="classify_request",
                    model_name=self.gemini_client.model_name,
                    status="failed",
                    error_message=str(exc),
                )
                db.commit()
                raise

            classification_output = cls_call.parsed
            self._log_execution(
                db,
                conversation_id=conversation.id,
                agent_name="classification_agent",
                operation="classify_request",
                model_name=cls_call.model_name,
                status="success",
                latency_ms=cls_call.latency_ms,
                token_usage=cls_call.token_usage,
            )

            prev_cat = workflow_state.current_classification
            new_cat = classification_output.category.value

            if prev_cat != new_cat:
                if prev_cat is not None:
                    classification_revised = True
                history_entry = ClassificationHistory(
                    conversation_id=conversation.id,
                    previous_category=prev_cat,
                    new_category=new_cat,
                    reason=(
                        classification_output.revision_reason
                        or classification_output.reasoning
                    ),
                    supporting_evidence=classification_output.supporting_evidence,
                    confidence=classification_output.confidence,
                    actor=actor_label,
                )
                db.add(history_entry)

            workflow_state.current_classification = new_cat
            workflow_state.classification_confidence = classification_output.confidence
            workflow_state.classification_reasoning = classification_output.reasoning
            workflow_state.next_action = classification_output.next_action
            workflow_state.workflow_stage = (
                WorkflowStage.NEEDS_CLARIFICATION.value
                if classification_output.requires_more_information
                else WorkflowStage.CLASSIFIED.value
            )
            assistant_text = classification_output.assistant_reply
        else:
            workflow_state.workflow_stage = WorkflowStage.GATHERING_REQUIREMENTS.value
            workflow_state.next_action = "Answer the follow-up question to continue."

        assistant_msg = Message(
            conversation_id=conversation.id,
            sender="assistant",
            content=assistant_text,
        )
        db.add(assistant_msg)
        db.commit()
        db.refresh(assistant_msg)
        db.refresh(workflow_state)

        return OrchestratorResult(
            user_message=user_msg,
            assistant_message=assistant_msg,
            workflow_state=workflow_state,
            classification=classification_output,
            classification_revised=classification_revised,
        )

    async def reclassify_conversation(
        self,
        db: Session,
        *,
        conversation: Conversation,
        reason_hint: str,
        actor_label: str,
    ) -> tuple[ConversationWorkflowState, ClassificationAgentOutput, bool]:
        workflow_state = self._get_or_create_workflow_state(db, conversation.id)
        history = self._load_history(db, conversation.id)
        req_state = RequirementState.model_validate(
            workflow_state.requirement_state or {}
        )

        cls_call = await self.classification_agent.classify(
            db,
            latest_message=reason_hint,
            history=history,
            requirement_state=req_state,
            previous_classification=workflow_state.current_classification,
        )
        cls_output: ClassificationAgentOutput = cls_call.parsed
        self._log_execution(
            db,
            conversation_id=conversation.id,
            agent_name="classification_agent",
            operation="reclassify_request",
            model_name=cls_call.model_name,
            status="success",
            latency_ms=cls_call.latency_ms,
            token_usage=cls_call.token_usage,
        )

        prev_cat = workflow_state.current_classification
        new_cat = cls_output.category.value
        revised = prev_cat is not None and prev_cat != new_cat

        if prev_cat != new_cat or reason_hint:
            db.add(
                ClassificationHistory(
                    conversation_id=conversation.id,
                    previous_category=prev_cat,
                    new_category=new_cat,
                    reason=cls_output.revision_reason or reason_hint or cls_output.reasoning,
                    supporting_evidence=cls_output.supporting_evidence,
                    confidence=cls_output.confidence,
                    actor=actor_label,
                )
            )

        workflow_state.current_classification = new_cat
        workflow_state.classification_confidence = cls_output.confidence
        workflow_state.classification_reasoning = cls_output.reasoning
        workflow_state.next_action = cls_output.next_action
        workflow_state.workflow_stage = WorkflowStage.CLASSIFIED.value
        db.commit()
        db.refresh(workflow_state)

        return workflow_state, cls_output, revised
