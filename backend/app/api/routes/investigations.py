import shutil
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.bug_resolution import (
    BugInvestigation,
    FixProposal,
    InvestigationEvidence,
    TestExecution,
)
from app.models.issue import Issue
from app.models.user import User
from app.schemas.bug_resolution import (
    ApproveFixRequest,
    BugInvestigationResponse,
    EscalateRequest,
    FixProposalResponse,
    InvestigationDetailResponse,
    InvestigationEvidenceResponse,
    ProposeFixRequest,
    RunTestsRequest,
    TestExecutionResponse,
)
from app.services.ai.gemini_client import AIServiceError
from app.services.bug_resolution.fix_agent import FixAgent, FixPatchError
from app.services.bug_resolution.investigation_orchestrator import (
    InvestigationOrchestrator,
)
from app.services.bug_resolution.pull_request_manager import PullRequestManager
from app.services.bug_resolution.recovery_manager import (
    MAX_RECOVERY_ATTEMPTS,
    RecoveryManager,
)
from app.services.bug_resolution.test_runner import (
    SandboxTestRunner,
    TestExecutionSecurityError,
)
from app.services.bug_resolution.tools import DEFAULT_SANDBOX_ROOT, ToolSecurityError

router = APIRouter(prefix="/api/v1", tags=["Bug Investigations"])


def get_investigation_orchestrator() -> InvestigationOrchestrator:
    return InvestigationOrchestrator()


def get_fix_agent() -> FixAgent:
    return FixAgent()


def get_recovery_manager() -> RecoveryManager:
    return RecoveryManager()


def get_test_runner() -> SandboxTestRunner:
    return SandboxTestRunner()


def _check_issue_access(user: User, issue: Issue) -> None:
    role = (user.role or "").lower()
    if role == "admin":
        return
    if role == "developer" and (
        issue.assigned_to == user.id or issue.created_by == user.id
    ):
        return
    if issue.created_by == user.id:
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have permission to access this issue's investigations",
    )


def _load_investigation_for_user(
    db: Session, investigation_id: uuid.UUID, user: User
) -> tuple[BugInvestigation, Issue]:
    inv = db.get(BugInvestigation, investigation_id)
    if inv is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Investigation not found",
        )
    issue = db.get(Issue, inv.issue_id)
    if issue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Related issue not found",
        )
    _check_issue_access(user, issue)
    return inv, issue


def _build_detail_response(
    db: Session, inv: BugInvestigation
) -> InvestigationDetailResponse:
    evidence = db.scalars(
        select(InvestigationEvidence)
        .where(InvestigationEvidence.investigation_id == inv.id)
        .order_by(InvestigationEvidence.created_at.asc())
    ).all()
    proposals = db.scalars(
        select(FixProposal)
        .where(FixProposal.investigation_id == inv.id)
        .order_by(FixProposal.attempt_number.asc(), FixProposal.created_at.asc())
    ).all()
    tests = db.scalars(
        select(TestExecution)
        .where(TestExecution.investigation_id == inv.id)
        .order_by(TestExecution.created_at.asc())
    ).all()
    return InvestigationDetailResponse(
        investigation=BugInvestigationResponse.model_validate(inv),
        evidence=[InvestigationEvidenceResponse.model_validate(e) for e in evidence],
        fix_proposals=[FixProposalResponse.model_validate(p) for p in proposals],
        test_executions=[TestExecutionResponse.model_validate(t) for t in tests],
    )


@router.post(
    "/issues/{issue_id}/investigations",
    response_model=InvestigationDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
async def start_investigation(
    issue_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    orchestrator: InvestigationOrchestrator = Depends(get_investigation_orchestrator),
):
    issue = db.get(Issue, issue_id)
    if issue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Issue not found"
        )
    _check_issue_access(current_user, issue)

    try:
        inv, _, _ = await orchestrator.run_investigation(db, issue=issue)
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    return _build_detail_response(db, inv)


@router.get(
    "/issues/{issue_id}/investigations",
    response_model=list[BugInvestigationResponse],
)
def list_issue_investigations(
    issue_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    issue = db.get(Issue, issue_id)
    if issue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Issue not found"
        )
    _check_issue_access(current_user, issue)
    items = db.scalars(
        select(BugInvestigation)
        .where(BugInvestigation.issue_id == issue_id)
        .order_by(BugInvestigation.created_at.desc())
    ).all()
    return list(items)


@router.get(
    "/investigations/{investigation_id}",
    response_model=InvestigationDetailResponse,
)
def get_investigation(
    investigation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    inv, _ = _load_investigation_for_user(db, investigation_id, current_user)
    return _build_detail_response(db, inv)


@router.get(
    "/investigations/{investigation_id}/evidence",
    response_model=list[InvestigationEvidenceResponse],
)
def get_investigation_evidence(
    investigation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    inv, _ = _load_investigation_for_user(db, investigation_id, current_user)
    items = db.scalars(
        select(InvestigationEvidence)
        .where(InvestigationEvidence.investigation_id == inv.id)
        .order_by(InvestigationEvidence.created_at.asc())
    ).all()
    return list(items)


@router.post(
    "/investigations/{investigation_id}/propose-fix",
    response_model=FixProposalResponse,
    status_code=status.HTTP_201_CREATED,
)
async def propose_fix(
    investigation_id: uuid.UUID,
    payload: ProposeFixRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    fix_agent: FixAgent = Depends(get_fix_agent),
):
    inv, issue = _load_investigation_for_user(db, investigation_id, current_user)
    try:
        fix_agent.validate_target_file(payload.target_file)
    except ToolSecurityError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc

    if not inv.root_cause:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot propose fix without a root cause analysis",
        )

    try:
        call_res = await fix_agent.propose_fix(
            issue_title=issue.title,
            root_cause=inv.root_cause,
            target_file=payload.target_file,
        )
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    out = call_res.parsed
    try:
        fix_agent.validate_target_file(out.target_file)
    except ToolSecurityError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc

    existing_count = len(
        db.scalars(
            select(FixProposal).where(FixProposal.investigation_id == inv.id)
        ).all()
    )
    proposal = FixProposal(
        investigation_id=inv.id,
        attempt_number=existing_count + 1,
        target_file=out.target_file,
        search_snippet=out.search_snippet,
        replacement_snippet=out.replacement_snippet,
        explanation=out.explanation,
        expected_result=out.expected_result,
        risks=out.risks,
        test_plan=out.test_plan,
        rollback_plan=out.rollback_plan,
        approval_status="pending",
    )
    inv.status = "fix_proposed"
    inv.current_stage = "awaiting_approval"
    db.add(proposal)
    db.commit()
    db.refresh(proposal)
    return proposal


@router.post(
    "/investigations/{investigation_id}/approve-fix",
    response_model=FixProposalResponse,
)
def approve_fix(
    investigation_id: uuid.UUID,
    payload: ApproveFixRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "developer")),
):
    inv, _ = _load_investigation_for_user(db, investigation_id, current_user)
    proposal = db.get(FixProposal, payload.fix_proposal_id)
    if proposal is None or proposal.investigation_id != inv.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Fix proposal not found"
        )
    if proposal.approval_status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Fix proposal is already {proposal.approval_status}",
        )

    proposal.approval_status = payload.decision
    proposal.approved_by = current_user.id
    proposal.approved_at = datetime.now(timezone.utc)
    if payload.decision == "approved":
        inv.status = "fix_approved"
        inv.current_stage = "ready_for_test_validation"
    else:
        inv.status = "fix_rejected"
        inv.current_stage = "fix_rejected"

    db.commit()
    db.refresh(proposal)
    return proposal


@router.post(
    "/investigations/{investigation_id}/run-tests",
    response_model=TestExecutionResponse,
)
def run_investigation_tests(
    investigation_id: uuid.UUID,
    payload: RunTestsRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    fix_agent: FixAgent = Depends(get_fix_agent),
    test_runner: SandboxTestRunner = Depends(get_test_runner),
):
    inv, issue = _load_investigation_for_user(db, investigation_id, current_user)

    isolated_dir = None
    proposal = None
    try:
        if payload.fix_proposal_id is not None:
            proposal = db.get(FixProposal, payload.fix_proposal_id)
            if proposal is None or proposal.investigation_id != inv.id:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Fix proposal not found",
                )
            if proposal.approval_status != "approved":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Fix proposal must be approved by an authorized user before execution",
                )
            isolated_dir, diff, _ = fix_agent.apply_patch_in_isolated_sandbox(
                target_file=proposal.target_file,
                search_snippet=proposal.search_snippet,
                replacement_snippet=proposal.replacement_snippet,
            )
            proposal.diff_preview = diff
            proposal.applied = True
            work_dir = isolated_dir
            attempt_no = proposal.attempt_number
        else:
            work_dir = DEFAULT_SANDBOX_ROOT
            attempt_no = 0

        res = test_runner.run_tests(work_dir=work_dir, command_id="pytest_sandbox")
    except (ToolSecurityError, FixPatchError, TestExecutionSecurityError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    finally:
        if isolated_dir is not None:
            shutil.rmtree(isolated_dir, ignore_errors=True)

    test_exec = TestExecution(
        investigation_id=inv.id,
        fix_proposal_id=proposal.id if proposal else None,
        attempt_number=attempt_no,
        command_id=res.command_id,
        exit_code=res.exit_code,
        passed=res.passed,
        output=res.output,
        duration_ms=res.duration_ms,
    )
    db.add(test_exec)

    if proposal is not None:
        if res.passed:
            inv.status = "fix_validated"
            inv.current_stage = "pr_prepared"
            pr_mgr = PullRequestManager()
            inv.pr_details = pr_mgr.prepare_pull_request(
                issue_id=str(issue.id),
                issue_title=issue.title,
                root_cause=inv.root_cause or "",
                fix_explanation=proposal.explanation,
                target_file=proposal.target_file,
                diff_text=proposal.diff_preview or "",
                test_summary=res.output[-1500:],
            )
        else:
            inv.status = "fix_failed"
            inv.current_stage = "recovery_needed"

    db.commit()
    db.refresh(test_exec)
    return test_exec


@router.post(
    "/investigations/{investigation_id}/retry",
    response_model=InvestigationDetailResponse,
)
async def retry_after_failure(
    investigation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    recovery_mgr: RecoveryManager = Depends(get_recovery_manager),
):
    inv, issue = _load_investigation_for_user(db, investigation_id, current_user)
    last_test = db.scalar(
        select(TestExecution)
        .where(TestExecution.investigation_id == inv.id)
        .order_by(TestExecution.created_at.desc())
    )
    if last_test is None or last_test.passed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No failed test execution found to recover from",
        )

    last_proposal = db.scalar(
        select(FixProposal)
        .where(FixProposal.investigation_id == inv.id)
        .order_by(FixProposal.attempt_number.desc(), FixProposal.created_at.desc())
    )
    next_attempt = inv.retry_count + 1
    inv.retry_count = next_attempt

    if next_attempt > MAX_RECOVERY_ATTEMPTS:
        evidence = db.scalars(
            select(InvestigationEvidence).where(
                InvestigationEvidence.investigation_id == inv.id
            )
        ).all()
        all_proposals = db.scalars(
            select(FixProposal).where(FixProposal.investigation_id == inv.id)
        ).all()
        all_failed_tests = db.scalars(
            select(TestExecution).where(
                TestExecution.investigation_id == inv.id, TestExecution.passed.is_(False)
            )
        ).all()
        inv.status = "escalated"
        inv.current_stage = "escalated"
        inv.escalation_report = recovery_mgr.build_escalation_report(
            issue_title=issue.title,
            issue_description=issue.description,
            expected_behavior=issue.expected_behavior,
            actual_behavior=issue.actual_behavior,
            root_cause=inv.root_cause,
            evidence_summaries=[e.summary for e in evidence],
            fixes_attempted=[
                {"attempt": p.attempt_number, "explanation": p.explanation}
                for p in all_proposals
            ],
            test_failures=[t.output[-600:] for t in all_failed_tests],
            escalation_reason=f"Exceeded max recovery attempts ({MAX_RECOVERY_ATTEMPTS}).",
            recommended_action="Human engineer review required for failed sandbox tests.",
        )
        db.commit()
        return _build_detail_response(db, inv)

    try:
        rec_call = await recovery_mgr.analyze_failure(
            issue_title=issue.title,
            root_cause=inv.root_cause or "",
            previous_fix=(
                {
                    "target_file": last_proposal.target_file,
                    "explanation": last_proposal.explanation,
                    "search_snippet": last_proposal.search_snippet,
                    "replacement_snippet": last_proposal.replacement_snippet,
                }
                if last_proposal
                else {}
            ),
            test_output=last_test.output,
            attempt_number=next_attempt,
        )
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    rec = rec_call.parsed
    if rec.should_retry and rec.revised_fix is not None:
        new_prop = FixProposal(
            investigation_id=inv.id,
            attempt_number=(last_proposal.attempt_number + 1) if last_proposal else 1,
            target_file=rec.revised_fix.target_file,
            search_snippet=rec.revised_fix.search_snippet,
            replacement_snippet=rec.revised_fix.replacement_snippet,
            explanation=rec.revised_fix.explanation,
            expected_result=rec.revised_fix.expected_result,
            risks=rec.revised_fix.risks,
            test_plan=rec.revised_fix.test_plan,
            rollback_plan=rec.revised_fix.rollback_plan,
            approval_status="pending",
        )
        db.add(new_prop)
        inv.status = "fix_proposed"
        inv.current_stage = "awaiting_approval"
    else:
        evidence = db.scalars(
            select(InvestigationEvidence).where(
                InvestigationEvidence.investigation_id == inv.id
            )
        ).all()
        inv.status = "escalated"
        inv.current_stage = "escalated"
        inv.escalation_report = recovery_mgr.build_escalation_report(
            issue_title=issue.title,
            issue_description=issue.description,
            expected_behavior=issue.expected_behavior,
            actual_behavior=issue.actual_behavior,
            root_cause=inv.root_cause,
            evidence_summaries=[e.summary for e in evidence],
            fixes_attempted=[
                {"attempt": last_proposal.attempt_number, "explanation": last_proposal.explanation}
            ]
            if last_proposal
            else [],
            test_failures=[last_test.output[-600:]],
            escalation_reason=rec.escalation_reason or rec.failure_reason,
            recommended_action=rec.recommended_engineer_action,
        )

    db.commit()
    return _build_detail_response(db, inv)


@router.post(
    "/investigations/{investigation_id}/escalate",
    response_model=BugInvestigationResponse,
)
def escalate_investigation(
    investigation_id: uuid.UUID,
    payload: EscalateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    recovery_mgr: RecoveryManager = Depends(get_recovery_manager),
):
    inv, issue = _load_investigation_for_user(db, investigation_id, current_user)
    evidence = db.scalars(
        select(InvestigationEvidence).where(
            InvestigationEvidence.investigation_id == inv.id
        )
    ).all()
    proposals = db.scalars(
        select(FixProposal).where(FixProposal.investigation_id == inv.id)
    ).all()
    failed_tests = db.scalars(
        select(TestExecution).where(
            TestExecution.investigation_id == inv.id, TestExecution.passed.is_(False)
        )
    ).all()

    inv.status = "escalated"
    inv.current_stage = "escalated"
    inv.escalation_report = recovery_mgr.build_escalation_report(
        issue_title=issue.title,
        issue_description=issue.description,
        expected_behavior=issue.expected_behavior,
        actual_behavior=issue.actual_behavior,
        root_cause=inv.root_cause,
        evidence_summaries=[e.summary for e in evidence],
        fixes_attempted=[
            {"attempt": p.attempt_number, "explanation": p.explanation}
            for p in proposals
        ],
        test_failures=[t.output[-600:] for t in failed_tests],
        escalation_reason=payload.reason,
        recommended_action=payload.recommended_action,
    )
    db.commit()
    db.refresh(inv)
    return inv
