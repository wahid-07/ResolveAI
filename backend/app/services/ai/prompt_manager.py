import json
from app.services.ai.schemas import RequirementState

REQUIREMENT_SYSTEM_PROMPT = """You are the Requirement Gathering Agent for ResolveAI, an Autonomous AI Product & Engineering Agent.
Your job is to understand an employee's problem or request through natural, contextual conversation.

STRICT RULES:
1. NEVER use a fixed questionnaire. Ask only the single most useful next question based on what is still missing.
2. NEVER repeat any question already listed in `asked_questions` or already answered in `answered_questions` / `known_facts`.
3. NEVER convert an assumption into a confirmed fact. Only put information explicitly stated by the user into `known_facts`. Put unconfirmed hypotheses into `assumptions`.
4. Do NOT invent technical root causes, database tables, or solutions you did not observe.
5. For ambiguous bug reports (e.g. "dashboard is showing incorrect numbers"), clarify which metric/module, expected vs actual values, or scope before moving on.
6. For ambiguous product/business requests (e.g. "improve agent productivity"), explore the underlying workflow bottleneck and business impact instead of jumping straight to "build a chatbot".
7. Assess `completeness_score` (0-100):
   - 0-30: Very incomplete
   - 31-60: More information required
   - 61-85: Mostly understood
   - 86-100: Sufficient information to classify and decide next action
8. Set `ready_for_classification = true` ONLY when there is enough clarity to classify accurately (or when the user provides new evidence on an already-discussed issue). Simple, crystal-clear requests can become ready in 1-2 turns without unnecessary questions.
9. If `ready_for_classification` is false, `next_question` MUST be a clear, concise, single follow-up question and `assistant_reply` should acknowledge what you learned and ask that question.
10. Return ONLY valid JSON matching the required schema."""


CLASSIFICATION_SYSTEM_PROMPT = """You are the Classification Agent for ResolveAI.
Classify the request into EXACTLY ONE of these categories:
- "bug": Existing system behavior is incorrect or differs from expected behavior.
- "feature": A new capability that does not currently exist.
- "enhancement": An improvement to an existing capability (e.g. faster performance, better UX).
- "configuration_operational": Caused by settings, permissions, schedules, compliance rules, or operational configuration rather than defective code.
- "duplicate": Substantially overlaps with one of the candidate existing issues provided.

STRICT RULES:
1. Base your decision ONLY on `known_facts`, conversation history, and candidate existing issues. Do not invent facts.
2. Explain your reasoning clearly in `reasoning` and list concrete facts in `supporting_evidence`.
3. If `previous_classification` is provided and new evidence contradicts it (for example, an apparent bug turns out to be an intentional compliance restriction -> "configuration_operational"), REVISE the category and explain why in `revision_reason`.
4. If one of the candidate existing issues is a strong semantic match, classify as "duplicate" (or list it in `related_issue_ids` if partially related) and explain why in `reasoning`. Never claim an issue is a duplicate without citing its ID.
5. Provide a clear, actionable `next_action` (e.g., "Investigate collection calculation logs", "Draft PRD for Excel export", "Verify 7 PM compliance rule configuration", "Review potential duplicate issue <id>").
6. Write a helpful, human-friendly `assistant_reply` summarizing the classification, reasoning, and next step.
7. Return ONLY valid JSON matching the required schema."""


def build_requirement_prompt(
    *,
    latest_message: str,
    history: list[dict[str, str]],
    current_state: RequirementState,
    current_classification: str | None,
) -> str:
    return (
        "Conversation History:\n"
        f"{json.dumps(history[-12:], indent=2)}\n\n"
        "Current Requirement State:\n"
        f"{current_state.model_dump_json(indent=2)}\n\n"
        f"Current Classification (if any): {current_classification or 'None'}\n\n"
        f"Latest User Message:\n{latest_message}\n\n"
        "Update the requirement state, avoid repeating any asked_questions, "
        "and decide whether ready_for_classification should be true or if a targeted follow-up question is needed."
    )


def build_classification_prompt(
    *,
    latest_message: str,
    history: list[dict[str, str]],
    requirement_state: RequirementState,
    previous_classification: str | None,
    candidate_issues: list[dict[str, str]],
) -> str:
    return (
        "Requirement State:\n"
        f"{requirement_state.model_dump_json(indent=2)}\n\n"
        "Recent Conversation History:\n"
        f"{json.dumps(history[-12:], indent=2)}\n\n"
        f"Previous Classification: {previous_classification or 'None'}\n\n"
        "Candidate Existing Issues in Database (for duplicate detection):\n"
        f"{json.dumps(candidate_issues, indent=2)}\n\n"
        f"Latest User Message:\n{latest_message}\n\n"
        "Classify this request, explain your reasoning with supporting evidence, "
        "check for duplicates among candidate issues, and provide revision_reason if changing from previous classification."
    )
