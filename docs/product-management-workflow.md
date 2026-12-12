# ResolveAI – Product Management Workflow

1. **Create Draft PRD** (`POST /api/v1/product-requirements`) -> Creates `PRDVersion` v1.
2. **Analyze Business Problem** (`POST .../analyze`) -> Identifies affected users, confirmed facts, assumptions, and missing info.
3. **Challenge Proposed Solution** (`POST .../challenge-solution`) -> Explores alternatives and trade-offs.
4. **Generate Structured PRD** (`POST .../generate-prd`) -> Creates `ready_for_review` version with requirements, acceptance criteria, metrics, dependencies, and edge cases.
5. **Stakeholder Assignment & Conflict Resolution:**
   - Assign required reviewers (`POST .../stakeholders`).
   - Record contradictory requirements (`POST .../conflicts`) preserving both sides; unresolved conflicts block approval (`409 Conflict`).
   - Authorized owner/admin resolves conflict (`POST /conflicts/{id}/resolve`), creating a new PRD version and `ProductDecision`.
6. **Stakeholder Approval & Linked Tickets:**
   - Required stakeholders submit reviews (`POST .../reviews`); PRD becomes `approved` only when all required reviewers approve and 0 unresolved conflicts remain.
   - Generate linked `Issue` tickets (`POST .../generate-tickets`) via `engineering_ticket_links`.
