import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.issue import Issue
from app.models.product_management import (
    EngineeringTicketLink,
    PRDConflict,
    PRDRequirementItem,
    PRDStakeholder,
    PRDVersion,
    ProductDecision,
    ProductRequirement,
)
from app.models.user import User
from app.schemas.product_management import (
    ChallengeSolutionRequest,
    ConflictCreateRequest,
    ConflictResolveRequest,
    GeneratePRDRequest,
    PRDConflictResponse,
    PRDCreateRequest,
    PRDDetailResponse,
    PRDStakeholderResponse,
    PRDUpdateRequest,
    PRDVersionResponse,
    ProductRequirementResponse,
    StakeholderAssignRequest,
    StakeholderReviewRequest,
    TicketLinkResponse,
)
from app.services.ai.gemini_client import AIServiceError
from app.services.product_management.product_agent import ProductAgent

router = APIRouter(prefix="/api/v1", tags=["Product Management"])


def get_product_agent() -> ProductAgent:
    return ProductAgent()


def _check_prd_access(
    db: Session, prd: ProductRequirement, user: User, write: bool = False
) -> None:
    role = (user.role or "").lower()
    if role == "admin" or prd.owner_id == user.id:
        return
    if not write:
        stakeholder = db.scalar(
            select(PRDStakeholder).where(
                PRDStakeholder.prd_id == prd.id,
                PRDStakeholder.user_id == user.id,
            )
        )
        if stakeholder is not None:
            return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have permission to access or modify this PRD",
    )


def _get_prd_or_404(db: Session, prd_id: uuid.UUID) -> ProductRequirement:
    prd = db.get(ProductRequirement, prd_id)
    if prd is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="PRD not found"
        )
    return prd


def _get_latest_version(db: Session, prd_id: uuid.UUID) -> PRDVersion | None:
    return db.scalar(
        select(PRDVersion)
        .where(PRDVersion.prd_id == prd_id)
        .order_by(PRDVersion.version_number.desc())
    )


def _build_detail(db: Session, prd: ProductRequirement) -> PRDDetailResponse:
    versions = list(
        db.scalars(
            select(PRDVersion)
            .where(PRDVersion.prd_id == prd.id)
            .order_by(PRDVersion.version_number.desc())
        ).all()
    )
    reqs = list(
        db.scalars(
            select(PRDRequirementItem)
            .where(
                PRDRequirementItem.prd_id == prd.id,
                PRDRequirementItem.version_number == prd.current_version,
            )
            .order_by(PRDRequirementItem.created_at.asc())
        ).all()
    )
    stakeholders = list(
        db.scalars(
            select(PRDStakeholder)
            .where(PRDStakeholder.prd_id == prd.id)
            .order_by(PRDStakeholder.created_at.asc())
        ).all()
    )
    conflicts = list(
        db.scalars(
            select(PRDConflict)
            .where(PRDConflict.prd_id == prd.id)
            .order_by(PRDConflict.created_at.desc())
        ).all()
    )
    decisions = list(
        db.scalars(
            select(ProductDecision)
            .where(ProductDecision.prd_id == prd.id)
            .order_by(ProductDecision.created_at.desc())
        ).all()
    )
    tickets = list(
        db.scalars(
            select(EngineeringTicketLink)
            .where(EngineeringTicketLink.prd_id == prd.id)
            .order_by(EngineeringTicketLink.created_at.asc())
        ).all()
    )
    return PRDDetailResponse(
        prd=ProductRequirementResponse.model_validate(prd),
        latest_version=PRDVersionResponse.model_validate(versions[0]) if versions else None,
        versions=[PRDVersionResponse.model_validate(v) for v in versions],
        requirements=reqs,
        stakeholders=stakeholders,
        conflicts=conflicts,
        decisions=decisions,
        tickets=tickets,
    )


@router.post(
    "/product-requirements",
    response_model=PRDDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_prd(
    payload: PRDCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    prd = ProductRequirement(
        title=payload.title.strip(),
        business_problem=payload.business_problem.strip(),
        conversation_id=payload.conversation_id,
        status="draft",
        current_version=1,
        owner_id=current_user.id,
    )
    db.add(prd)
    db.flush()

    v1 = PRDVersion(
        prd_id=prd.id,
        version_number=1,
        document={
            "title": prd.title,
            "business_problem": prd.business_problem,
        },
        change_summary="Initial draft created",
        changed_sections=["title", "business_problem"],
        created_by=current_user.id,
    )
    db.add(v1)
    db.commit()
    db.refresh(prd)
    return _build_detail(db, prd)


@router.get("/product-requirements", response_model=list[ProductRequirementResponse])
def list_prds(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    role = (current_user.role or "").lower()
    if role == "admin":
        stmt = select(ProductRequirement).order_by(ProductRequirement.updated_at.desc())
        return list(db.scalars(stmt).all())

    stakeholder_prd_ids = db.scalars(
        select(PRDStakeholder.prd_id).where(PRDStakeholder.user_id == current_user.id)
    ).all()
    stmt = (
        select(ProductRequirement)
        .where(
            (ProductRequirement.owner_id == current_user.id)
            | (ProductRequirement.id.in_(stakeholder_prd_ids))
        )
        .order_by(ProductRequirement.updated_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.get("/product-requirements/{prd_id}", response_model=PRDDetailResponse)
def get_prd(
    prd_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    prd = _get_prd_or_404(db, prd_id)
    _check_prd_access(db, prd, current_user, write=False)
    return _build_detail(db, prd)


@router.patch("/product-requirements/{prd_id}", response_model=PRDDetailResponse)
def update_prd(
    prd_id: uuid.UUID,
    payload: PRDUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    prd = _get_prd_or_404(db, prd_id)
    _check_prd_access(db, prd, current_user, write=True)

    latest = _get_latest_version(db, prd.id)
    new_doc = dict(latest.document) if latest else {}
    if payload.title:
        prd.title = payload.title.strip()
        new_doc["title"] = prd.title
    if payload.business_problem:
        prd.business_problem = payload.business_problem.strip()
        new_doc["business_problem"] = prd.business_problem
    if payload.document is not None:
        new_doc.update(payload.document)

    next_ver = prd.current_version + 1
    prd.current_version = next_ver
    if prd.status == "approved":
        prd.status = "changes_requested"
        # Reset stakeholder approvals so modified approved PRD requires re-review
        for st in db.scalars(
            select(PRDStakeholder).where(PRDStakeholder.prd_id == prd.id)
        ).all():
            st.approval_status = "pending"

    db.add(
        PRDVersion(
            prd_id=prd.id,
            version_number=next_ver,
            document=new_doc,
            change_summary=payload.change_summary,
            changed_sections=payload.changed_sections,
            created_by=current_user.id,
        )
    )
    db.commit()
    db.refresh(prd)
    return _build_detail(db, prd)


@router.get(
    "/product-requirements/{prd_id}/versions",
    response_model=list[PRDVersionResponse],
)
def list_prd_versions(
    prd_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    prd = _get_prd_or_404(db, prd_id)
    _check_prd_access(db, prd, current_user, write=False)
    return list(
        db.scalars(
            select(PRDVersion)
            .where(PRDVersion.prd_id == prd.id)
            .order_by(PRDVersion.version_number.desc())
        ).all()
    )


@router.post("/product-requirements/{prd_id}/analyze", response_model=PRDDetailResponse)
async def analyze_business_problem(
    prd_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    agent: ProductAgent = Depends(get_product_agent),
):
    prd = _get_prd_or_404(db, prd_id)
    _check_prd_access(db, prd, current_user, write=True)
    latest = _get_latest_version(db, prd.id)
    doc = dict(latest.document) if latest else {}

    try:
        res = await agent.analyze_business_problem(
            title=prd.title,
            business_problem=prd.business_problem,
            existing_facts=doc.get("business_analysis", {}).get("confirmed_facts", []),
        )
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    doc["business_analysis"] = res.parsed.model_dump()
    next_ver = prd.current_version + 1
    prd.current_version = next_ver
    prd.status = "gathering_information"
    db.add(
        PRDVersion(
            prd_id=prd.id,
            version_number=next_ver,
            document=doc,
            change_summary="Business problem analysis completed",
            changed_sections=["business_analysis"],
            created_by=current_user.id,
        )
    )
    db.commit()
    db.refresh(prd)
    return _build_detail(db, prd)


@router.post(
    "/product-requirements/{prd_id}/challenge-solution",
    response_model=PRDDetailResponse,
)
async def challenge_solution(
    prd_id: uuid.UUID,
    payload: ChallengeSolutionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    agent: ProductAgent = Depends(get_product_agent),
):
    prd = _get_prd_or_404(db, prd_id)
    _check_prd_access(db, prd, current_user, write=True)
    latest = _get_latest_version(db, prd.id)
    doc = dict(latest.document) if latest else {}

    try:
        res = await agent.challenge_solution(
            business_problem=prd.business_problem,
            proposed_solution=payload.proposed_solution,
        )
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    doc["solution_challenge"] = res.parsed.model_dump()
    next_ver = prd.current_version + 1
    prd.current_version = next_ver
    db.add(
        PRDVersion(
            prd_id=prd.id,
            version_number=next_ver,
            document=doc,
            change_summary="Solution challenged and alternatives explored",
            changed_sections=["solution_challenge"],
            created_by=current_user.id,
        )
    )
    db.commit()
    db.refresh(prd)
    return _build_detail(db, prd)


@router.post(
    "/product-requirements/{prd_id}/generate-prd",
    response_model=PRDDetailResponse,
)
async def generate_prd_document(
    prd_id: uuid.UUID,
    payload: GeneratePRDRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    agent: ProductAgent = Depends(get_product_agent),
):
    prd = _get_prd_or_404(db, prd_id)
    _check_prd_access(db, prd, current_user, write=True)
    latest = _get_latest_version(db, prd.id)
    prev_doc = dict(latest.document) if latest else {}

    try:
        res = await agent.generate_prd(
            title=prd.title,
            business_problem=prd.business_problem,
            existing_document=prev_doc,
            extra_context=payload.extra_context,
        )
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    generated = res.parsed.model_dump()
    merged_doc = {**prev_doc, **generated}
    next_ver = prd.current_version + 1
    prd.current_version = next_ver
    prd.title = res.parsed.title
    # Never auto-approve a generated PRD
    has_reqs = bool(res.parsed.functional_requirements)
    has_ac = bool(res.parsed.acceptance_criteria)
    prd.status = "ready_for_review" if (has_reqs and has_ac) else "gathering_information"

    db.add(
        PRDVersion(
            prd_id=prd.id,
            version_number=next_ver,
            document=merged_doc,
            change_summary="Generated structured PRD version",
            changed_sections=list(generated.keys()),
            created_by=current_user.id,
        )
    )
    for req in res.parsed.functional_requirements:
        db.add(
            PRDRequirementItem(
                prd_id=prd.id,
                version_number=next_ver,
                req_key=req.req_key,
                req_type="functional",
                description=req.description,
                priority=req.priority,
                status="proposed",
                is_approved=False,
            )
        )
    db.commit()
    db.refresh(prd)
    return _build_detail(db, prd)


@router.post(
    "/product-requirements/{prd_id}/generate-acceptance-criteria",
    response_model=PRDDetailResponse,
)
async def generate_acceptance_criteria(
    prd_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    agent: ProductAgent = Depends(get_product_agent),
):
    prd = _get_prd_or_404(db, prd_id)
    _check_prd_access(db, prd, current_user, write=True)
    latest = _get_latest_version(db, prd.id)
    doc = dict(latest.document) if latest else {}
    reqs = doc.get("functional_requirements") or [
        {"req_key": "REQ-1", "description": prd.business_problem, "priority": "high"}
    ]
    try:
        res = await agent.generate_acceptance_criteria(functional_requirements=reqs)
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    doc["acceptance_criteria"] = [c.model_dump() for c in res.parsed.criteria]
    next_ver = prd.current_version + 1
    prd.current_version = next_ver
    db.add(
        PRDVersion(
            prd_id=prd.id,
            version_number=next_ver,
            document=doc,
            change_summary="Generated Given/When/Then acceptance criteria",
            changed_sections=["acceptance_criteria"],
            created_by=current_user.id,
        )
    )
    db.commit()
    db.refresh(prd)
    return _build_detail(db, prd)


@router.post(
    "/product-requirements/{prd_id}/generate-metrics",
    response_model=PRDDetailResponse,
)
async def generate_metrics(
    prd_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    agent: ProductAgent = Depends(get_product_agent),
):
    prd = _get_prd_or_404(db, prd_id)
    _check_prd_access(db, prd, current_user, write=True)
    latest = _get_latest_version(db, prd.id)
    doc = dict(latest.document) if latest else {}
    try:
        res = await agent.generate_success_metrics(
            business_problem=prd.business_problem,
            goals=doc.get("goals", []),
        )
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    doc["success_metrics"] = [m.model_dump() for m in res.parsed.metrics]
    next_ver = prd.current_version + 1
    prd.current_version = next_ver
    db.add(
        PRDVersion(
            prd_id=prd.id,
            version_number=next_ver,
            document=doc,
            change_summary="Generated measurable success metrics",
            changed_sections=["success_metrics"],
            created_by=current_user.id,
        )
    )
    db.commit()
    db.refresh(prd)
    return _build_detail(db, prd)


@router.post(
    "/product-requirements/{prd_id}/analyze-dependencies",
    response_model=PRDDetailResponse,
)
async def analyze_dependencies(
    prd_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    agent: ProductAgent = Depends(get_product_agent),
):
    prd = _get_prd_or_404(db, prd_id)
    _check_prd_access(db, prd, current_user, write=True)
    latest = _get_latest_version(db, prd.id)
    doc = dict(latest.document) if latest else {}
    reqs = doc.get("functional_requirements") or [
        {"req_key": "REQ-1", "description": prd.business_problem, "priority": "high"}
    ]
    try:
        res = await agent.analyze_dependencies_and_edge_cases(
            title=prd.title, functional_requirements=reqs
        )
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    doc["dependencies"] = [d.model_dump() for d in res.parsed.dependencies]
    doc["edge_cases"] = [e.model_dump() for e in res.parsed.edge_cases]
    next_ver = prd.current_version + 1
    prd.current_version = next_ver
    db.add(
        PRDVersion(
            prd_id=prd.id,
            version_number=next_ver,
            document=doc,
            change_summary="Analyzed dependencies and edge cases",
            changed_sections=["dependencies", "edge_cases"],
            created_by=current_user.id,
        )
    )
    db.commit()
    db.refresh(prd)
    return _build_detail(db, prd)


@router.post(
    "/product-requirements/{prd_id}/stakeholders",
    response_model=PRDStakeholderResponse,
    status_code=status.HTTP_201_CREATED,
)
def assign_stakeholder(
    prd_id: uuid.UUID,
    payload: StakeholderAssignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    prd = _get_prd_or_404(db, prd_id)
    _check_prd_access(db, prd, current_user, write=True)

    target_user = db.get(User, payload.user_id)
    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Stakeholder user not found"
        )

    stakeholder = PRDStakeholder(
        prd_id=prd.id,
        user_id=payload.user_id,
        stakeholder_role=payload.stakeholder_role,
        required_for_approval=payload.required_for_approval,
        approval_status="pending",
    )
    if prd.status in {"draft", "ready_for_review"}:
        prd.status = "in_review"
    db.add(stakeholder)
    db.commit()
    db.refresh(stakeholder)
    return stakeholder


@router.post(
    "/product-requirements/{prd_id}/reviews",
    response_model=PRDDetailResponse,
)
def submit_stakeholder_review(
    prd_id: uuid.UUID,
    payload: StakeholderReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    prd = _get_prd_or_404(db, prd_id)
    stakeholder = db.scalar(
        select(PRDStakeholder).where(
            PRDStakeholder.prd_id == prd.id,
            PRDStakeholder.user_id == current_user.id,
        )
    )
    if stakeholder is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only assigned stakeholders can submit a review for this PRD",
        )

    unresolved_conflicts = db.scalars(
        select(PRDConflict).where(
            PRDConflict.prd_id == prd.id,
            PRDConflict.status != "resolved",
        )
    ).all()
    if payload.approval_status == "approved" and unresolved_conflicts:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot approve PRD while unresolved stakeholder conflicts exist",
        )

    stakeholder.approval_status = payload.approval_status
    stakeholder.feedback = payload.feedback
    stakeholder.reviewed_at = datetime.now(timezone.utc)

    all_required = db.scalars(
        select(PRDStakeholder).where(
            PRDStakeholder.prd_id == prd.id,
            PRDStakeholder.required_for_approval.is_(True),
        )
    ).all()

    if payload.approval_status == "rejected":
        prd.status = "rejected"
    elif payload.approval_status == "changes_requested":
        prd.status = "changes_requested"
    elif all_required and all(s.approval_status == "approved" for s in all_required):
        prd.status = "approved"
        for req in db.scalars(
            select(PRDRequirementItem).where(
                PRDRequirementItem.prd_id == prd.id,
                PRDRequirementItem.version_number == prd.current_version,
            )
        ).all():
            req.is_approved = True
            req.status = "approved"
        db.add(
            ProductDecision(
                prd_id=prd.id,
                decision=f"PRD v{prd.current_version} approved by all required stakeholders",
                context="Stakeholder approval gate",
                alternatives_considered=[],
                rationale=payload.feedback or "All required reviewers approved",
                decision_owner=current_user.name,
                approval_status="approved",
            )
        )
    else:
        prd.status = "in_review"

    db.commit()
    db.refresh(prd)
    return _build_detail(db, prd)


@router.post(
    "/product-requirements/{prd_id}/conflicts",
    response_model=PRDConflictResponse,
    status_code=status.HTTP_201_CREATED,
)
async def detect_and_record_conflict(
    prd_id: uuid.UUID,
    payload: ConflictCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    agent: ProductAgent = Depends(get_product_agent),
):
    prd = _get_prd_or_404(db, prd_id)
    _check_prd_access(db, prd, current_user, write=True)

    try:
        res = await agent.analyze_conflict(
            requirement_a=payload.requirement_a,
            stakeholder_a=payload.stakeholder_a,
            requirement_b=payload.requirement_b,
            stakeholder_b=payload.stakeholder_b,
        )
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    analysis = res.parsed
    conflict = PRDConflict(
        prd_id=prd.id,
        requirement_a=payload.requirement_a,
        requirement_b=payload.requirement_b,
        stakeholder_a=payload.stakeholder_a,
        stakeholder_b=payload.stakeholder_b,
        conflict_type=analysis.conflict_type,
        description=analysis.description,
        impact=analysis.impact,
        severity=analysis.severity,
        status="awaiting_decision",
        resolution_options=[o.model_dump() for o in analysis.resolution_options],
        decision_owner_id=payload.decision_owner_id,
    )
    if prd.status == "approved":
        prd.status = "changes_requested"
    db.add(conflict)
    db.commit()
    db.refresh(conflict)
    return conflict


@router.post(
    "/conflicts/{conflict_id}/resolve",
    response_model=PRDDetailResponse,
)
def resolve_conflict(
    conflict_id: uuid.UUID,
    payload: ConflictResolveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conflict = db.get(PRDConflict, conflict_id)
    if conflict is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Conflict not found"
        )
    prd = _get_prd_or_404(db, conflict.prd_id)

    role = (current_user.role or "").lower()
    if (
        role != "admin"
        and prd.owner_id != current_user.id
        and conflict.decision_owner_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only an admin, PRD owner, or assigned decision owner can resolve conflicts",
        )

    conflict.selected_resolution = payload.selected_resolution
    conflict.status = "resolved"
    conflict.resolved_by = current_user.id
    conflict.resolved_at = datetime.now(timezone.utc)

    db.add(
        ProductDecision(
            prd_id=prd.id,
            decision=payload.selected_resolution,
            context=f"Conflict resolution between {conflict.stakeholder_a} and {conflict.stakeholder_b}",
            alternatives_considered=conflict.resolution_options,
            rationale=payload.rationale,
            decision_owner=current_user.name,
            approval_status="resolved",
        )
    )

    latest = _get_latest_version(db, prd.id)
    new_doc = dict(latest.document) if latest else {}
    if payload.updated_requirement_text:
        reqs = list(new_doc.get("functional_requirements") or [])
        reqs.append(
            {
                "req_key": f"REQ-RES-{prd.current_version + 1}",
                "description": payload.updated_requirement_text,
                "priority": "high",
            }
        )
        new_doc["functional_requirements"] = reqs

    next_ver = prd.current_version + 1
    prd.current_version = next_ver
    db.add(
        PRDVersion(
            prd_id=prd.id,
            version_number=next_ver,
            document=new_doc,
            change_summary=f"Conflict resolved: {payload.selected_resolution}",
            changed_sections=["functional_requirements", "decisions"],
            created_by=current_user.id,
        )
    )
    db.commit()
    db.refresh(prd)
    return _build_detail(db, prd)


@router.post(
    "/product-requirements/{prd_id}/generate-tickets",
    response_model=list[TicketLinkResponse],
    status_code=status.HTTP_201_CREATED,
)
async def generate_engineering_tickets(
    prd_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    agent: ProductAgent = Depends(get_product_agent),
):
    prd = _get_prd_or_404(db, prd_id)
    _check_prd_access(db, prd, current_user, write=True)

    if prd.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="PRD must be approved by required stakeholders before generating engineering tickets",
        )

    latest = _get_latest_version(db, prd.id)
    doc = dict(latest.document) if latest else {}
    reqs = doc.get("functional_requirements") or []
    if not reqs:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="PRD has no functional requirements to convert into tickets",
        )

    existing_links = db.scalars(
        select(EngineeringTicketLink).where(
            EngineeringTicketLink.prd_id == prd.id,
            EngineeringTicketLink.prd_version == prd.current_version,
        )
    ).all()
    if existing_links:
        return list(existing_links)

    try:
        res = await agent.generate_engineering_tickets(
            title=prd.title, prd_version=prd.current_version, requirements=reqs
        )
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    created_links: list[EngineeringTicketLink] = []
    for spec in res.parsed.tickets:
        issue = Issue(
            title=spec.title,
            description=f"{spec.description}\n\nPRD: {prd.title} (v{prd.current_version}) | Req: {spec.related_req_key}",
            category="feature",
            priority=spec.priority,
            status="open",
            created_by=current_user.id,
        )
        db.add(issue)
        db.flush()
        link = EngineeringTicketLink(
            prd_id=prd.id,
            prd_version=prd.current_version,
            requirement_key=spec.related_req_key,
            issue_id=issue.id,
            ticket_type=spec.ticket_type,
            labels=spec.labels,
        )
        db.add(link)
        created_links.append(link)

    prd.status = "in_implementation"
    db.commit()
    for link in created_links:
        db.refresh(link)
    return created_links
