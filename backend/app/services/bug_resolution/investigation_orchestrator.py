from sqlalchemy.orm import Session

from app.models.bug_resolution import BugInvestigation, InvestigationEvidence
from app.models.issue import Issue
from app.services.ai.gemini_client import GeminiClient
from app.services.bug_resolution.root_cause_analyzer import RootCauseAnalyzer
from app.services.bug_resolution.schemas import (
    RootCauseAnalysisOutput,
    ToolEvidenceItem,
)
from app.services.bug_resolution.tools import SandboxTools


class InvestigationOrchestrator:
    """Selects and runs controlled sandbox tools, persists evidence, and runs RCA."""

    def __init__(
        self,
        gemini_client: GeminiClient | None = None,
        tools: SandboxTools | None = None,
    ):
        self.gemini_client = gemini_client or GeminiClient()
        self.tools = tools or SandboxTools()
        self.rca_agent = RootCauseAnalyzer(self.gemini_client)

    def select_tools(self, issue: Issue) -> list[str]:
        text = f"{issue.title} {issue.description}".lower()
        selected = ["inspect_logs"]
        if any(k in text for k in ("number", "total", "amount", "dashboard", "collection", "mismatch", "metric")):
            selected.extend(["inspect_api", "inspect_database", "inspect_source_code", "discover_tests"])
        elif any(k in text for k in ("api", "endpoint", "response", "status")):
            selected.extend(["inspect_api", "inspect_source_code", "discover_tests"])
        else:
            selected.extend(["inspect_source_code", "discover_tests"])
        return selected

    def collect_evidence(self, tool_names: list[str]) -> list[ToolEvidenceItem]:
        evidence: list[ToolEvidenceItem] = []
        for name in tool_names:
            if name == "inspect_logs":
                evidence.append(self.tools.inspect_logs())
            elif name == "inspect_api":
                evidence.append(self.tools.inspect_api("/api/dashboard/metrics"))
            elif name == "inspect_database":
                evidence.append(self.tools.inspect_database("status_breakdown"))
            elif name == "inspect_source_code":
                evidence.append(self.tools.inspect_source_code("app/services/metrics_service.py"))
            elif name == "discover_tests":
                evidence.append(self.tools.discover_tests())
        return evidence

    async def run_investigation(
        self,
        db: Session,
        *,
        issue: Issue,
    ) -> tuple[BugInvestigation, list[InvestigationEvidence], RootCauseAnalysisOutput]:
        investigation = BugInvestigation(
            issue_id=issue.id,
            conversation_id=issue.conversation_id,
            status="investigating",
            current_stage="collecting_evidence",
        )
        db.add(investigation)
        db.commit()
        db.refresh(investigation)

        selected_tools = self.select_tools(issue)
        collected = self.collect_evidence(selected_tools)

        db_evidence: list[InvestigationEvidence] = []
        for item in collected:
            ev = InvestigationEvidence(
                investigation_id=investigation.id,
                tool_name=item.tool_name,
                evidence_type=item.evidence_type,
                summary=item.summary,
                content=item.content,
                file_path=item.file_path,
                execution_status=item.status,
            )
            db.add(ev)
            db_evidence.append(ev)

        investigation.current_stage = "analyzing_root_cause"
        db.commit()

        rca_call = await self.rca_agent.analyze(
            issue_title=issue.title,
            issue_description=issue.description,
            expected_behavior=issue.expected_behavior,
            actual_behavior=issue.actual_behavior,
            evidence=collected,
        )
        rca: RootCauseAnalysisOutput = rca_call.parsed

        investigation.summary = rca.summary
        investigation.root_cause = rca.confirmed_root_cause or (
            rca.potential_root_causes[0] if rca.potential_root_causes else "Insufficient evidence"
        )
        investigation.is_root_cause_confirmed = bool(rca.confirmed_root_cause)
        investigation.confidence = rca.confidence
        investigation.rca_details = rca.model_dump()
        investigation.status = (
            "root_cause_identified" if rca.confirmed_root_cause else "insufficient_evidence"
        )
        investigation.current_stage = investigation.status
        db.commit()
        db.refresh(investigation)

        return investigation, db_evidence, rca
