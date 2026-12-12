# ResolveAI – System Architecture

## 1. Project Overview
ResolveAI is an autonomous AI Product and Engineering Agent that understands business problems, gathers requirements, classifies requests, investigates bugs, and manages product requirements.

## 2. Layered Architecture
- **Frontend Layer (React + Vite + Tailwind CSS v4):**
  - Public routes: `/login`, `/register`
  - Protected routes (`ProtectedRoute`): Dashboard (`/`), AI Workspace (`/workspace`), Issues (`/issues`), PRD Workspace (`/prd`), Settings (`/settings`)
  - Reusable Axios client (`src/services/api.js`) attaching Bearer JWT and handling 401 token expiry.
- **Backend Layer (FastAPI + Python 3.13):**
  - Auth & RBAC (`app/core/security.py`, `app/api/deps.py`, `app/api/routes/auth.py`, `users.py`)
  - Issue Management (`app/api/routes/issues.py`)
  - Persistent Conversations & Messages (`app/api/routes/conversations.py`)
- **AI Intelligence Layer (`app/services/ai/`, `app/services/bug_resolution/`, `app/services/product_management/`):**
  - `GeminiClient`, `AIOrchestrator` (`RequirementAgent`, `ClassificationAgent`)
  - `InvestigationOrchestrator` (`SandboxTools`, `RootCauseAnalyzer`, `FixAgent`, `SandboxTestRunner`, `RecoveryManager`, `PullRequestManager`)
  - `ProductAgent` (Business Analysis, Solution Challenging, PRD Generation, Acceptance Criteria, Success Metrics, Dependencies, Conflict Analysis, Ticket Generation)
- **Data Layer (PostgreSQL 18 + SQLAlchemy 2 + Alembic):**
  - `users`, `conversations`, `messages`, `issues`
  - `conversation_workflow_states`, `classification_histories`, `ai_execution_logs`
  - `bug_investigations`, `investigation_evidence`, `fix_proposals`, `test_executions`
  - `product_requirements`, `prd_versions`, `prd_requirement_items`, `prd_stakeholders`, `prd_conflicts`, `product_decisions`, `engineering_ticket_links`

## 3. Authentication vs Authorization (RBAC)
- **Authentication (Who are you?):** Verifying identity via email/password (`POST /api/v1/auth/login`) and validating signed HS256 JWT tokens on protected endpoints (`get_current_user`). Invalid/missing/expired tokens return `401 Unauthorized`.
- **Authorization (What can you do?):** Enforcing role & ownership rules via `require_roles(...)` and resource checks. Unauthorized actions return `403 Forbidden`:
  - `user`: create/view own issues, update non-admin fields on own issues, create/view/post to own conversations.
  - `developer`: view & update status of assigned (or own) issues, view linked conversations; cannot assign issues or delete issues.
  - `admin`: manage user roles, view/assign/update/delete all issues, view all conversations.
