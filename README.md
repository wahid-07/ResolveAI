# ResolveAI


## 🎥 ResolveAI Demo Video

[▶ Watch ResolveAI Demo](https://youtu.be/xwd_PjFDAqU)

### Autonomous AI Product & Engineering Agent

> **Turn ambiguous employee problem reports into clarified requirements, root-cause-backed bug fixes, versioned PRDs, and verified resolutions—with strict human-in-the-loop guardrails.**

[![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React 19](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![Tailwind CSS v4](https://img.shields.io/badge/Tailwind_CSS-v4-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![PostgreSQL 18](https://img.shields.io/badge/PostgreSQL-18-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Google Gemini](https://img.shields.io/badge/Google_Gemini-google--genai-8E75B2?logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![Playwright](https://img.shields.io/badge/Playwright-E2E-2EAD33?logo=playwright&logoColor=white)](https://playwright.dev/)

ResolveAI is a full-stack AI Product & Engineering platform built with **FastAPI**, **React**, **PostgreSQL**, and the **Google Gemini API**. Rather than acting as a passive chatbot or static ticket form, ResolveAI orchestrates specialized AI agents to gather missing context, classify requests with revision history, investigate bugs in an isolated sandbox, author versioned Product Requirement Documents (PRDs) with stakeholder conflict detection, retrieve organizational knowledge via RAG, and track ownership and follow-ups through verified closure.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Problem Statement](#problem-statement)
- [Solution: What ResolveAI Does](#solution-what-resolveai-does)
- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [AI Agent Architecture](#ai-agent-architecture)
- [Important Workflows](#important-workflows)
- [Human-in-the-Loop and Security](#human-in-the-loop-and-security)
- [Screenshots](#screenshots)
- [Installation & Setup Guide](#installation--setup-guide)
- [Environment Variables](#environment-variables)
- [API Overview](#api-overview)
- [Database Design](#database-design)
- [Testing & Evaluation](#testing--evaluation)
- [Demo Scenarios](#demo-scenarios)
- [Project Structure](#project-structure)
- [Deployment](#deployment)
- [Known Limitations](#known-limitations)
- [Future Enhancements](#future-enhancements)
- [What I Learned](#what-i-learned)
- [Author / Contact](#author--contact)

---

## Project Overview

**ResolveAI** acts as an integrated **AI Requirement Analyst, Bug Investigator, Product Manager, and Ownership Coordinator** for internal product and engineering teams.

In traditional issue trackers, employees submit vague messages like *"Collection dashboard is showing incorrect numbers"* or *"We need AI to improve agent productivity."* Product managers, support leads, and engineers then spend days chasing missing details, checking logs, debating conflicting requirements, and losing track of follow-ups.

ResolveAI automates the repetitive investigation and structuring work while **never bypassing human authority**:
- **Employees / End Users** report problems in natural language and answer contextual follow-up questions.
- **Developers** review AI-collected evidence, approve or reject fix proposals, run isolated sandbox tests, and inspect prepared local pull-request artifacts.
- **Product Managers / Admins** review business problem analyses, resolve stakeholder requirement conflicts, approve versioned PRDs, generate engineering tickets, and manage user roles and ownership.

---

## Problem Statement

Engineering and product teams routinely lose velocity due to eight connected bottlenecks:

1. **Incomplete & Ambiguous Reports:** Users submit one-line complaints without expected behavior, affected module, or reproduction context.
2. **Misclassification:** Operational configurations or policy blocks are mistakenly filed as software bugs (or vice versa), wasting triage time.
3. **Slow Manual Bug Investigation:** Engineers must manually correlate application logs, API responses, database rows, source code, and test suites.
4. **Unclear Root Causes:** Fixes are often guessed without concrete evidence linking the symptom to the exact line of code.
5. **Weak Product Requirements:** Feature requests jump straight to solutions without separating verified facts from assumptions, challenging premises, or defining measurable success metrics.
6. **Conflicting Stakeholder Expectations:** Competing business and compliance requirements get overwritten or lost in chat threads.
7. **Broken Ownership & Follow-ups:** Issues stall when blockers, pending approvals, or requester verification are not tracked persistently.
8. **Scattered Organizational Knowledge:** Past bug root causes and PRD decisions are rarely reused when similar problems recur.

---

## Solution: What ResolveAI Does

ResolveAI connects the entire problem-to-resolution lifecycle in a single audited workflow:

```mermaid
flowchart LR
    A[User Submits Problem] --> B[AI Gathers Missing Info]
    B --> C{Enough Context?}
    C -- No --> B
    C -- Yes --> D[Classify & Explain]
    D -->|Bug| E[Investigate Sandbox<br/>Logs, API, DB, Code, Tests]
    E --> F[Root Cause & Fix Proposal]
    F --> G[Human Approval<br/>Developer / Admin]
    G --> H[Isolated Sandbox Execution<br/>& Test Validation]
    H -->|Pass| I[Local PR Prepared &<br/>Resolution Verification]
    H -->|Fail| J[Bounded Retry / Escalation]
    D -->|Feature / Enhancement| K[Analyze Business Problem<br/>& Challenge Assumptions]
    K --> L[Generate PRD, Criteria & Metrics]
    L --> M[Stakeholder Review &<br/>Conflict Resolution]
    M --> N[Immutable PRD Version &<br/>Engineering Tickets]
    I --> O[Knowledge Ingestion &<br/>Persistent Follow-ups]
    N --> O
```

---

## Key Features

### 1. Intelligent Requirement Gathering
- Dynamically generates contextual follow-up questions instead of using a static questionnaire.
- Tracks **confirmed facts**, **assumptions**, **missing information**, and a **completeness score (0–100%)** across conversation turns.
- Persists conversation workflow state in PostgreSQL so context survives reloads and restarts.

### 2. Intelligent Issue Classification
- Classifies requests into `bug`, `feature`, `enhancement`, `configuration`, or `duplicate` (with initial `unclassified` state).
- Stores classification reasoning, confidence scores, and a full **classification revision history** when new evidence changes the category (e.g., `bug` → `configuration`).

### 3. Autonomous Bug Investigation
- Runs 5 bounded, read-only investigation tools against the included `sandbox_app/`:
  - `log_analyzer` — inspects application logs (`logs/app.log`).
  - `api_inspector` — probes allowlisted sandbox endpoints.
  - `database_inspector` — runs allowlisted read-only queries against `sandbox.db`.
  - `code_inspector` — reads source files within the sandbox directory.
  - `test_discovery` — discovers sandbox test files.
- Synthesizes collected evidence into a structured **Root Cause Analysis** and **Fix Proposal** using Gemini structured outputs.

### 4. Human-in-the-Loop Bug Resolution
- Requires explicit **Developer or Admin approval** before any code fix is executed.
- Applies approved patches **only inside an isolated temporary copy** of `sandbox_app/`, leaving original source files untouched.
- Executes allowlisted `pytest_sandbox` tests, supports bounded recovery retries via `RecoveryManager`, escalates on repeated failure, and prepares local branch/PR Markdown metadata via `PullRequestManager`.

### 5. Product Requirement Management
- Analyzes business problems (`facts` vs. `assumptions`, affected users, problem statement).
- Challenges unsupported proposed solutions and generates **alternative solutions**.
- Generates structured **PRDs**, **Given/When/Then acceptance criteria**, **success metrics** (explicitly marking missing baselines as `pending_input`), and **dependencies/edge cases**.
- Converts approved PRDs into linked **engineering tickets**.

### 6. Stakeholder Collaboration & Conflict Resolution
- Assigns stakeholders and tracks review decisions (`pending`, `approved`, `changes_requested`, `rejected`).
- Detects conflicting stakeholder requirements, preserves all conflicting viewpoints side-by-side, blocks premature PRD approval while open conflicts exist, and creates **immutable PRD versions** upon authorized resolution.

### 7. Knowledge Management & RAG
- Ingests Markdown/text knowledge sources with section-aware chunking and SHA-256 deduplication.
- Generates embeddings with `gemini-embedding-001` and performs semantic retrieval with source attribution.
- Supports human feedback on answers (`helpful` / `incorrect` / `outdated`) and flags/reviews **knowledge conflicts** without silently overwriting historical records.

### 8. Ownership, Follow-ups & Audit Trail
- Tracks issue ownership (`assigned_to`), **issue blockers**, **persistent follow-ups**, and **in-app notifications**.
- Supports **resolution verification** and **issue reopening** when a user confirms the problem persists.
- Records security, role, password reset, investigation, PRD, and ownership actions in `audit_events`.

### 9. Security & Access Control
- Role-Based Access Control (RBAC) across `user`, `developer`, and `admin` roles.
- `bcrypt` password hashing, HS256 JWT Bearer authentication, `token_version`-based session invalidation on password reset and role changes, and single-use SHA-256-hashed password reset tokens.
- Isolated dev-only reset-link fallback when SMTP is unconfigured (never exposed when `APP_ENV != "development"` or `DEBUG=false`).

---

## Technology Stack

| Layer | Technology | Details |
| :--- | :--- | :--- |
| **Frontend** | React 19, Vite 8, Tailwind CSS v4 | `react-router-dom` v7, `axios`, `lucide-react`, `oxlint` |
| **Backend** | Python 3.13, FastAPI, Uvicorn | Pydantic v2, `pydantic-settings`, `python-dotenv` |
| **Database** | PostgreSQL 18 | Configured on port `5433` locally (`5432` inside Docker) |
| **ORM & Migrations** | SQLAlchemy 2, Alembic, Psycopg 3 | 28 relational tables across 9 Alembic migrations |
| **AI / LLM** | Google Gemini API (`google-genai`) | Default `gemini-3.5-flash-lite` with Pydantic structured JSON outputs |
| **Embeddings** | `gemini-embedding-001` | Integrated via `EmbeddingService` |
| **Vector Retrieval** | PostgreSQL `JSON` + Python cosine similarity | Fallback used because `pgvector` is not installed in local PostgreSQL 18.4 |
| **Authentication** | JWT (`python-jose`), `passlib[bcrypt]` | RBAC (`user`, `developer`, `admin`), `token_version` revocation |
| **Testing** | Pytest, `httpx`, Playwright (`@playwright/test`) | Backend unit/integration, live Gemini eval scripts, browser E2E |
| **Containers** | Docker & Docker Compose | `docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile` *(unverified locally)* |

---

## System Architecture

```mermaid
flowchart TB
    subgraph Client["Frontend (React 19 + Vite + Tailwind v4)"]
        UI[Pages: Dashboard, AI Workspace, Issues,<br/>PRD Workspace, Knowledge, Ownership]
        AX[Axios Client + JWT AuthContext]
    end

    subgraph API["Backend API & Security (FastAPI)"]
        AUTH[Auth, Password Reset & RBAC Dependencies]
        ROUTERS[Routers: auth, users, issues, conversations,<br/>investigations, product_requirements, knowledge, ownership]
    end

    subgraph Agents["AI Orchestration & Domain Services"]
        ORCH[AIOrchestrator]
        REQ[RequirementAgent & ClassificationAgent]
        BUG[InvestigationOrchestrator, RootCauseAnalyzer,<br/>FixAgent, RecoveryManager, TestRunner, PRManager]
        PM[ProductAgent & Conflict/Approval Workflows]
        RAG[KnowledgeService, DocumentChunker,<br/>EmbeddingService, VectorStore]
        OWN[OwnershipService]
    end

    subgraph Data["Data & Sandbox"]
        PG[(PostgreSQL 18<br/>28 Tables + Audit Events)]
        SB[sandbox_app/<br/>Isolated Copy for Test Execution]
        GEM[Google Gemini API<br/>LLM + gemini-embedding-001]
    end

    UI --> AX --> AUTH --> ROUTERS
    ROUTERS --> ORCH
    ROUTERS --> BUG
    ROUTERS --> PM
    ROUTERS --> RAG
    ROUTERS --> OWN
    ORCH --> REQ
    REQ --> GEM
    BUG --> GEM
    BUG --> SB
    PM --> GEM
    RAG --> GEM
    ROUTERS --> PG
    Agents --> PG
```

**Communication & State Persistence:**
- The React frontend communicates with FastAPI over REST/JSON with Bearer JWT tokens attached by an Axios interceptor.
- Every AI turn updates `conversation_workflow_states`, appends messages to `messages`, logs model latency/tokens in `ai_execution_logs`, and records category changes in `classification_histories`.
- Bug investigations, PRD versions, knowledge chunks, follow-ups, and security events are all persisted in PostgreSQL rather than kept in memory.

---

## AI Agent Architecture

| Component | File | Responsibility | Input | Output | Tools / Services Used | Human Approval Required? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`AIOrchestrator`** | `backend/app/services/ai/orchestrator.py` | Coordinates conversation turns, workflow state transitions, and agent routing | Conversation history, latest user message, workflow state | Structured reply, updated facts/assumptions, classification, next action | `RequirementAgent`, `ClassificationAgent`, `GeminiClient` | No (auto-gathers & classifies) |
| **`RequirementAgent`** | `backend/app/services/ai/requirement_agent.py` | Detects missing info, extracts facts vs. assumptions, asks contextual follow-ups | Message history & current workflow state | `RequirementAnalysisOutput` (completeness score, missing fields, next question) | `GeminiClient`, `PromptManager` | No |
| **`ClassificationAgent`** | `backend/app/services/ai/classification_agent.py` | Classifies issue category/priority and revises classification when evidence changes | Clarified summary & conversation context | `ClassificationOutput` (category, confidence, reasoning, revision flag) | `GeminiClient`, `PromptManager` | No (audits revisions) |
| **`InvestigationOrchestrator`** | `backend/app/services/bug_resolution/investigation_orchestrator.py` | Runs read-only investigation tools and coordinates RCA & fix lifecycle | `Issue` + `BugInvestigation` | Persisted `InvestigationEvidence` items & updated investigation state | `InvestigationTools`, `RootCauseAnalyzer`, `FixAgent`, `TestRunner`, `RecoveryManager`, `PullRequestManager` | Yes, before fix execution |
| **`RootCauseAnalyzer`** | `backend/app/services/bug_resolution/root_cause_analyzer.py` | Synthesizes evidence into a root-cause hypothesis | Collected logs, API, DB, code & test evidence | `RootCauseAnalysisOutput` (confirmed flag, root cause, affected file, confidence) | `GeminiClient` | No |
| **`FixAgent`** | `backend/app/services/bug_resolution/fix_agent.py` | Generates a targeted search/replace patch proposal | Confirmed root cause & target file source | `FixProposal` (`search_snippet`, `replacement_snippet`, explanation) | `GeminiClient` | **Yes** (`developer` or `admin` approval required) |
| **`RecoveryManager`** | `backend/app/services/bug_resolution/recovery_manager.py` | Analyzes failed test runs and proposes bounded retries or escalation | Failed `TestExecution` output & prior proposal | Revised `FixProposal` or escalation summary | `GeminiClient`, `FixAgent` | **Yes** (revised fixes require approval) |
| **`ProductAgent`** | `backend/app/services/product_management/product_agent.py` | Analyzes business problems, challenges solutions, generates PRDs, criteria & metrics | Business problem, conversation/PRD state, stakeholder inputs | Structured business analysis, alternatives, PRD sections, criteria, metrics, dependencies | `GeminiClient` | **Yes** (stakeholder & conflict resolution required for approval) |
| **`KnowledgeService`** | `backend/app/services/knowledge/knowledge_service.py` | Ingests documents, embeds chunks, retrieves top-k context, generates grounded RAG answers | Source text or natural-language query | `KnowledgeChunk` records, cited RAG answer, confidence | `DocumentChunker`, `EmbeddingService`, `VectorStore`, `GeminiClient` | Yes, for reviewing feedback & resolving knowledge conflicts |

---

## Important Workflows

### Workflow 1: Autonomous Bug Resolution
```mermaid
sequenceDiagram
    actor User
    actor Dev as Developer / Admin
    participant WS as AI Workspace / Issues API
    participant Orch as AIOrchestrator
    participant Inv as InvestigationOrchestrator
    participant SB as Isolated Sandbox Copy

    User->>WS: "Collection dashboard shows incorrect numbers"
    WS->>Orch: Process message
    Orch-->>User: Contextual clarifying questions (dashboard, symptom)
    User->>WS: Provides details
    Orch->>WS: Classify as Bug + create/link context
    Dev->>Inv: Trigger Investigate Bug
    Inv->>SB: Run 5 read-only tools (logs, API, DB, code, tests)
    Inv->>Inv: RootCauseAnalyzer + FixAgent -> Fix Proposal (pending)
    Dev->>Inv: Approve Fix (RBAC: developer/admin)
    Dev->>Inv: Run Sandbox Tests
    Inv->>SB: Apply patch in temp copy & run pytest_sandbox
    alt Tests Pass
        Inv-->>Dev: TestExecution passed + Local PR Markdown prepared
    else Tests Fail
        Inv-->>Dev: Failed output -> Retry Recovery or Escalate
    end
```

### Workflow 2: Product Requirement Management
`Business Problem` → `Missing Info & Facts vs. Assumptions` → `Challenge Solution & Alternatives` → `Generate PRD, Given/When/Then Criteria & Metrics` → `Assign Stakeholders` → `Detect Conflicts (preserve both viewpoints)` → `Authorized Conflict Resolution (new immutable PRD version)` → `Generate Engineering Tickets`

### Workflow 3: Knowledge Ingestion & Grounded RAG
`Knowledge Source` → `Section-Aware Chunking & SHA-256 Deduplication` → `gemini-embedding-001` → `PostgreSQL JSON Vector Storage` → `Python Cosine Similarity Retrieval` → `Grounded Gemini Answer with Citations` → `Human Feedback & Conflict Review`

---

## Human-in-the-Loop and Security

ResolveAI is explicitly designed **not** to silently execute AI recommendations:

- **Authorization & Ownership Checks:** Endpoints enforce JWT authentication (`get_current_user`), role checks (`require_roles("admin")`, `require_roles("admin", "developer")`), and issue ownership/assignment checks (`_can_access_issue`).
- **Mandatory Fix Approval:** `FixAgent` only creates a `pending` `FixProposal`. Executing `run-tests` is blocked until an authorized `developer` or `admin` explicitly approves the proposal.
- **Isolated Execution:** `TestRunner` copies `sandbox_app/` to a temporary directory before applying any approved patch and runs only an allowlisted `pytest_sandbox` command—never arbitrary LLM-generated shell commands.
- **Bounded Retries & Escalation:** Failed fixes do not loop infinitely; `RecoveryManager` caps recovery attempts and escalates unresolved issues with full failure evidence.
- **Conflict Preservation:** Neither PRD stakeholder conflicts nor knowledge conflicts overwrite prior decisions; both sides are preserved and resolved via explicit authorized actions that create new immutable versions.
- **Auditability & Session Revocation:** Security-critical actions (role changes, password resets, approvals, verifications, reopenings) are written to `audit_events`. Password resets and role changes increment `user.token_version`, immediately invalidating older JWTs.

---

## Screenshots

### Authentication & Password Recovery

<table>
  <tr>
    <td width="50%" align="center">
      <img src="docs/screenshots/login.png" alt="ResolveAI Login Page" />
      <br />
      <sub><b>Login:</b> Email/password sign-in with Forgot Password and Create Account links.</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/screenshots/Create%20Account.png" alt="ResolveAI Create Account Page" />
      <br />
      <sub><b>Create Account:</b> User registration form with full name, email, and password validation.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="docs/screenshots/forgot-password.png" alt="ResolveAI Forgot Password Page" />
      <br />
      <sub><b>Forgot Password:</b> Registered email form to request a single-use password reset link.</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/screenshots/reset-password.png" alt="ResolveAI Reset Password Page" />
      <br />
      <sub><b>Reset Password:</b> Password reset form with strength validation, confirmation, and visibility toggles.</sub>
    </td>
  </tr>
</table>

### Dashboard

![ResolveAI Dashboard](docs/screenshots/dashboard.png)

*Dashboard displaying issue summary cards (Total, Active/Open, Resolved/Closed), AI Workspace quick-launch banner, and Recent Issues.*

### AI Workspace

![ResolveAI AI Workspace](docs/screenshots/AI%20workspace.png)

*Three-pane AI Workspace with conversation list, Autonomous Requirement Chat, and the AI Analysis panel.*

### Issues & Autonomous Bug Investigation

![ResolveAI Issues and Autonomous Bug Investigation](docs/screenshots/issues.png)

*Issues view showing autonomous bug investigation with confirmed root cause, collected tool evidence, approved fix proposal, and sandbox test execution controls.*

### PRD Workspace

![ResolveAI PRD Workspace](docs/screenshots/PRD%20workspace.png)

*Product Requirement Management workspace for creating, selecting, and managing versioned PRDs.*

### Knowledge Base (RAG)

![ResolveAI Knowledge Base](docs/screenshots/knowledge%20base.png)

*Knowledge & Continuous Learning (RAG) interface showing indexed knowledge sources, conflict status, and natural-language RAG search.*

### Ownership, Follow-ups & Notifications

![ResolveAI Ownership, Follow-ups and Notifications](docs/screenshots/ownership.png)

*Ownership view displaying scheduled follow-up reminders with Acknowledge/Complete actions alongside in-app notifications.*

---

## Installation & Setup Guide

### Prerequisites
- **Python 3.13+**
- **Node.js 22+** and **npm**
- **PostgreSQL 18** (database server; `pgAdmin` is only an optional GUI client for inspecting PostgreSQL, not the database server itself)
- **Git**
- A **Google Gemini API key** (for live AI features)

### 1. Clone the Repository
```powershell
git clone <your-repository-url>
cd ResolveAI
```

### 2. Configure PostgreSQL Database
Ensure the PostgreSQL service is running, then create the database user and database (example shown on port `5433` or default `5432`):
```sql
CREATE USER resolveai_user WITH PASSWORD 'replace_with_strong_password';
CREATE DATABASE resolveai OWNER resolveai_user;
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` at the repository root and fill in your values (never commit `.env`):

**Windows PowerShell:**
```powershell
Copy-Item .env.example .env
```
**Linux / macOS:**
```bash
cp .env.example .env
```
Update `DATABASE_URL`, `SECRET_KEY`, and `GEMINI_API_KEY` inside `.env`. Also create `frontend/.env` with:
```env
VITE_API_BASE_URL=http://localhost:8000
```

### 4. Backend Setup & Migrations
**Windows PowerShell:**
```powershell
py -3.13 -m venv .venv                  # Create virtual environment
.\.venv\Scripts\Activate.ps1            # Activate virtual environment
pip install -r backend\requirements.txt # Install backend dependencies
cd backend
$env:PYTHONPATH="."                     # Ensure 'app' package resolves
..\.venv\Scripts\alembic.exe upgrade head  # Apply all 9 Alembic migrations
```

**Linux / macOS:**
```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cd backend
PYTHONPATH=. alembic upgrade head
```

### 5. Start the Backend Server
**Windows PowerShell (from `backend/`):**
```powershell
$env:PYTHONPATH="."
..\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```
**Linux / macOS (from `backend/`):**
```bash
PYTHONPATH=. uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 6. Frontend Setup & Startup
Open a new terminal in `frontend/`:
```powershell
cd frontend
npm install   # Install React, Vite, Tailwind CSS v4, and Playwright dependencies
npm run dev   # Start Vite dev server on http://localhost:5173
```

### 7. Verify Everything Is Running
- **Backend Health:** Open `http://127.0.0.1:8000/health` and `http://127.0.0.1:8000/health/db` (should return `{"status":"ok"}` / DB connected).
- **Swagger API Docs:** Open `http://127.0.0.1:8000/docs`.
- **Frontend App:** Open `http://localhost:5173` and register a user account.

*(Optional)* To promote an existing registered user to `developer` or `admin` locally without any public endpoint:
```powershell
cd backend
$env:PYTHONPATH="."
..\.venv\Scripts\python.exe scripts\manage_role.py --email user@example.com --role developer
```

---

## Environment Variables

Defined from [`.env.example`](.env.example) and [`backend/app/core/config.py`](backend/app/core/config.py):

| Variable | Purpose | Required / Optional | Example Placeholder |
| :--- | :--- | :--- | :--- |
| `APP_NAME` | Application display name | Optional (default `ResolveAI`) | `ResolveAI` |
| `APP_ENV` | Runtime environment (`development` / `production`) | Optional (default `development`) | `development` |
| `DEBUG` | Enables debug behaviors (dev-only reset link fallback requires `development` + `true`) | Optional (default `true`) | `true` |
| `DATABASE_URL` | SQLAlchemy PostgreSQL connection string | **Required** | `postgresql+psycopg://username:password@localhost:5433/resolveai` |
| `GEMINI_API_KEY` | Google Gemini API key (server-side only) | Required for live AI | `your-gemini-api-key` |
| `GEMINI_MODEL` | Gemini model ID for reasoning/structured outputs | Optional (default `gemini-3.5-flash-lite`) | `gemini-3.5-flash-lite` |
| `GEMINI_EMBEDDING_MODEL` | Gemini model ID for RAG embeddings | Optional (default `gemini-embedding-001`) | `gemini-embedding-001` |
| `SECRET_KEY` | Secret key used to sign JWT tokens | **Required** | `replace-with-long-random-secret` |
| `JWT_ALGORITHM` | JWT signing algorithm | Optional (default `HS256`) | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT access token lifetime in minutes | Optional (default `60`) | `60` |
| `RESET_TOKEN_EXPIRE_MINUTES` | Password reset token lifetime in minutes | Optional (default `15`) | `15` |
| `FRONTEND_URL` | Base URL used when building password-reset links | Optional (default `http://localhost:5173`) | `http://localhost:5173` |
| `SMTP_HOST` | SMTP server host for password reset emails | Optional | `smtp.example.com` |
| `SMTP_PORT` | SMTP server port | Optional (default `587`) | `587` |
| `SMTP_USER` | SMTP login username | Optional | `your-smtp-user` |
| `SMTP_PASSWORD` | SMTP login password | Optional | `your-smtp-password` |
| `SMTP_FROM_EMAIL` | Sender address for reset emails | Optional (default `noreply@resolveai.local`) | `noreply@resolveai.local` |
| `VITE_API_BASE_URL` | Frontend (`frontend/.env`) backend base URL | **Required (Frontend)** | `http://localhost:8000` |

---

## API Overview

Interactive OpenAPI documentation is available at `http://127.0.0.1:8000/docs` when the backend is running.

| Group | Endpoints |
| :--- | :--- |
| **Health** | `GET /`, `GET /health`, `GET /health/db` |
| **Authentication** | `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `POST /api/v1/auth/forgot-password`, `POST /api/v1/auth/reset-password` |
| **Users (Admin)** | `GET /api/v1/users`, `PATCH /api/v1/users/{user_id}/role` |
| **Issues** | `POST /api/v1/issues`, `GET /api/v1/issues`, `GET /api/v1/issues/{issue_id}`, `PATCH /api/v1/issues/{issue_id}`, `DELETE /api/v1/issues/{issue_id}` |
| **Conversations & AI** | `POST /api/v1/conversations`, `GET /api/v1/conversations`, `GET /api/v1/conversations/{conversation_id}`, `GET /api/v1/conversations/{conversation_id}/messages`, `POST /api/v1/conversations/{conversation_id}/messages`, `GET /api/v1/conversations/{conversation_id}/workflow`, `GET /api/v1/conversations/{conversation_id}/classification-history`, `POST /api/v1/conversations/{conversation_id}/reclassify` |
| **Bug Investigations** | `POST /api/v1/issues/{issue_id}/investigations`, `GET /api/v1/issues/{issue_id}/investigations`, `GET /api/v1/investigations/{investigation_id}`, `GET /api/v1/investigations/{investigation_id}/evidence`, `POST /api/v1/investigations/{investigation_id}/propose-fix`, `POST /api/v1/investigations/{investigation_id}/approve-fix`, `POST /api/v1/investigations/{investigation_id}/run-tests`, `POST /api/v1/investigations/{investigation_id}/retry`, `POST /api/v1/investigations/{investigation_id}/escalate` |
| **Product Management** | `POST /api/v1/product-requirements`, `GET /api/v1/product-requirements`, `GET /api/v1/product-requirements/{prd_id}`, `PATCH /api/v1/product-requirements/{prd_id}`, `GET /api/v1/product-requirements/{prd_id}/versions`, `POST /api/v1/product-requirements/{prd_id}/analyze`, `POST /api/v1/product-requirements/{prd_id}/challenge-solution`, `POST /api/v1/product-requirements/{prd_id}/generate-prd`, `POST /api/v1/product-requirements/{prd_id}/generate-acceptance-criteria`, `POST /api/v1/product-requirements/{prd_id}/generate-metrics`, `POST /api/v1/product-requirements/{prd_id}/analyze-dependencies`, `POST /api/v1/product-requirements/{prd_id}/stakeholders`, `POST /api/v1/product-requirements/{prd_id}/reviews`, `POST /api/v1/product-requirements/{prd_id}/conflicts`, `POST /api/v1/conflicts/{conflict_id}/resolve`, `POST /api/v1/product-requirements/{prd_id}/generate-tickets` |
| **Knowledge & RAG** | `POST /api/v1/knowledge/sources`, `GET /api/v1/knowledge/sources`, `GET /api/v1/knowledge/sources/{source_id}`, `POST /api/v1/knowledge/sources/{source_id}/ingest`, `POST /api/v1/knowledge/search`, `POST /api/v1/knowledge/ask`, `POST /api/v1/knowledge/feedback`, `POST /api/v1/knowledge/feedback/{feedback_id}/review`, `GET /api/v1/knowledge/conflicts`, `POST /api/v1/knowledge/conflicts`, `POST /api/v1/knowledge/conflicts/{conflict_id}/review` |
| **Ownership & Follow-ups** | `GET /api/v1/issues/{issue_id}/ownership`, `PATCH /api/v1/issues/{issue_id}/ownership`, `GET /api/v1/issues/{issue_id}/blockers`, `POST /api/v1/issues/{issue_id}/blockers`, `POST /api/v1/blockers/{blocker_id}/resolve`, `GET /api/v1/follow-ups`, `POST /api/v1/follow-ups`, `POST /api/v1/follow-ups/run-due`, `POST /api/v1/follow-ups/{follow_up_id}/acknowledge`, `POST /api/v1/follow-ups/{follow_up_id}/complete`, `GET /api/v1/notifications`, `POST /api/v1/notifications/{notification_id}/read`, `POST /api/v1/issues/{issue_id}/verification`, `GET /api/v1/issues/{issue_id}/verification`, `POST /api/v1/issues/{issue_id}/reopen` |

---

## Database Design

PostgreSQL stores **28 tables** managed through 9 Alembic migrations (`backend/migrations/versions/`):

- **Identity & Security:** `users`, `password_reset_tokens`, `audit_events`
- **Conversations & AI State:** `conversations`, `messages`, `conversation_workflow_states`, `classification_histories`, `ai_execution_logs`
- **Issues & Bug Resolution:** `issues`, `bug_investigations`, `investigation_evidence`, `fix_proposals`, `test_executions`
- **Product Management:** `product_requirements`, `prd_versions`, `prd_requirement_items`, `prd_stakeholders`, `prd_conflicts`, `product_decisions`, `engineering_ticket_links`
- **Knowledge & RAG:** `knowledge_sources`, `knowledge_chunks`, `knowledge_feedback`, `knowledge_conflicts`
- **Ownership & Follow-ups:** `issue_blockers`, `follow_ups`, `notifications`, `resolution_verifications`

```mermaid
erDiagram
    users ||--o{ conversations : owns
    users ||--o{ issues : creates_or_assigned
    conversations ||--o{ messages : contains
    conversations ||--o| conversation_workflow_states : tracks
    conversations ||--o{ classification_histories : records
    issues ||--o{ bug_investigations : investigates
    bug_investigations ||--o{ investigation_evidence : gathers
    bug_investigations ||--o{ fix_proposals : proposes
    bug_investigations ||--o{ test_executions : runs
    issues ||--o{ product_requirements : spawns
    product_requirements ||--o{ prd_versions : snapshots
    product_requirements ||--o{ prd_stakeholders : assigns
    product_requirements ||--o{ prd_conflicts : detects
    knowledge_sources ||--o{ knowledge_chunks : chunks
    issues ||--o{ issue_blockers : blocks
    issues ||--o{ follow_ups : schedules
    issues ||--o{ resolution_verifications : verifies
```

---

## Testing & Evaluation

### Running Automated Checks
1. **Backend Unit & Integration Tests (mocked AI):**
   ```powershell
   cd backend
   $env:PYTHONPATH="."
   ..\.venv\Scripts\pytest.exe -m "not live_gemini" -v
   ```
2. **Live Gemini Evaluation Suite:**
   ```powershell
   cd backend
   $env:PYTHONPATH="."
   ..\.venv\Scripts\python.exe tests\ai\run_all_evaluations.py
   ```
3. **Frontend Production Build & Playwright E2E:**
   ```powershell
   cd frontend
   npm run build
   npx playwright test
   ```
4. **Sandbox App Baseline Tests:**
   ```powershell
   cd sandbox_app
   ..\.venv\Scripts\pytest.exe -v
   ```
   > **Note:** `sandbox_app` intentionally contains a calculation bug (`r.status != "pending"` includes `cancelled` records totaling `12000.0` instead of `10000.0`), so its unpatched baseline test suite **intentionally fails** until `FixAgent` applies the approved patch in an isolated copy.

### Recorded Verification & Evaluation Summary
- **Backend Automated Suite:** Verified via Pytest (`-m "not live_gemini"` → `53 passed, 4 deselected`), covering auth, password reset + `token_version` revocation, RBAC, issues/conversations, Day 3 AI workflows, Day 4 bug resolution & sandbox security, Day 5 product management, and Day 6 RAG & ownership.
- **Live Gemini Evaluation (`docs/final-ai-evaluation-report.md`):**
  - *Day 3 Requirement & Classification:* `2/5` strict 1–2 turn expectations matched; the remaining `3` cases conservatively asked one extra clarifying question (`50–75%` completeness) rather than classifying prematurely (`100%` pass on deterministic mocked workflow tests).
  - *Day 4 Bug Investigation:* `5/5` tools executed, root cause confirmed (`confidence: 1.0`), isolated sandbox test passed (`exit_code: 0`).
  - *Day 5 Product Management:* Flagged vague prompt (`missing_info_detected: 4`), generated `2` alternatives, detected stakeholder conflict, and preserved `pending_input` metrics.
  - *Day 6 RAG:* Retrieved `1` historical source (`gemini-embedding-001`, top similarity `0.7684`, confidence `1.0`).

---

## Demo Scenarios

All five assignment scenarios are documented in [`docs/final-submission/demo-script.md`](docs/final-submission/demo-script.md):

1. **Ambiguous Bug (`"The collection dashboard is showing incorrect numbers."`):** Asks clarifying questions, classifies as `bug`, runs 5 sandbox tools, identifies `r.status != "pending"` in `sandbox_app/app/services/metrics_service.py`, proposes fix, requires Developer/Admin approval, passes isolated sandbox tests (`10,000.0` collected), and prepares local PR metadata.
2. **Ambiguous Product Requirement (`"We need AI to improve agent productivity."`):** Separates facts from assumptions, challenges generic chatbot solutions, proposes alternatives, generates PRD + Given/When/Then criteria + `pending_input` metrics, manages stakeholder approvals, and generates tickets.
3. **Classification Revision (`"The system is not allowing agents to call customers after 7 PM."`):** Revises initial classification once compliance policy context emerges and logs the transition in `classification_histories`.
4. **Conflicting Stakeholder Requirements:** Preserves Business vs. Compliance positions side-by-side, blocks PRD approval until resolved, and creates a new immutable PRD version upon authorized resolution.
5. **Failed Autonomous Fix & Recovery:** Captures failed test output, runs `RecoveryManager` for a bounded revised fix proposal (requiring fresh human approval), and escalates cleanly if retries are exhausted.

---

## Project Structure

```text
ResolveAI/
├── backend/
│   ├── app/
│   │   ├── api/routes/          # FastAPI routers (auth, users, issues, conversations, investigations, PRDs, knowledge, ownership)
│   │   ├── core/                # Config, security (bcrypt, JWT, token_version), email utility
│   │   ├── db/                  # SQLAlchemy engine & session management
│   │   ├── models/              # 28 SQLAlchemy ORM models
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   └── services/            # ai/, bug_resolution/, product_management/, knowledge/, ownership/
│   ├── migrations/versions/     # 9 Alembic migrations
│   ├── scripts/manage_role.py   # Local-only CLI for safe RBAC role assignment
│   ├── tests/                   # Pytest suites + tests/ai/ evaluation scripts
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/          # ProtectedRoute and UI components
│   │   ├── context/AuthContext.jsx
│   │   ├── layouts/MainLayout.jsx
│   │   ├── pages/               # Dashboard, Workspace, Issues, PRDWorkspace, Knowledge, Ownership, Auth pages
│   │   └── services/api.js      # Axios client & API wrappers
│   ├── tests/e2e.spec.js        # Playwright end-to-end tests
│   ├── Dockerfile
│   └── package.json
├── sandbox_app/                 # Isolated collection management app with reproducible bug & tests
├── docs/                        # Architecture, Day 3–6 reports, evaluation report, final-submission guides
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Deployment

Container definitions are provided in [`docker-compose.yml`](docker-compose.yml), [`backend/Dockerfile`](backend/Dockerfile), and [`frontend/Dockerfile`](frontend/Dockerfile) (PostgreSQL 18 + FastAPI backend + Nginx-served React build).

> **Verification Note:** Docker is not installed in the current Windows development environment, so `docker compose up` has **not** been executed locally and the application is not deployed to a public URL.

---

## Known Limitations

1. **`pgvector` Not Installed Locally:** Local PostgreSQL 18.4 (`x86_64-windows`) does not have the `vector` extension installed; `VectorStore` stores embeddings in PostgreSQL `JSON` and computes cosine similarity in Python.
2. **Local PR Preparation Only:** No `git remote` is configured, so `PullRequestManager` generates local branch metadata and PR Markdown (`pr_url: null`) without pushing to GitHub.
3. **In-App Notifications Only:** Follow-ups create persistent `notifications` rows; external Slack, WhatsApp, and production SMTP delivery are not configured locally.
4. **Docker Unverified Locally:** Dockerfiles and `docker-compose.yml` are written and reviewed, but not yet built or run via Docker on this machine.
5. **Development JWT Storage:** The React frontend stores Bearer tokens in `sessionStorage` for local development; `HttpOnly; Secure; SameSite` cookies are recommended for production.
6. **Single-Turn Classification Conservatism:** Live Gemini evaluations sometimes ask one additional clarifying question on short feature prompts instead of classifying in a single turn.
7. **Frontend Admin Issue Assignment UI:** Issue assignment (`assigned_to`) is supported via `PATCH /api/v1/issues/{issue_id}` and `PATCH /api/v1/issues/{issue_id}/ownership`, while the React `IssuesPage` currently exposes status updates only.

---

## Future Enhancements

- Install and enable native **`pgvector`** indexing for scalable vector similarity search.
- Connect **GitHub / GitLab API** credentials for automated remote branch pushes and Pull Request creation.
- Add **external notification adapters** (SMTP, Slack, WhatsApp) for scheduled follow-ups.
- Add an **Admin Issue Assignment control** in `IssuesPage.jsx` and complete the placeholder `Settings` route.
- Migrate frontend session storage to **`HttpOnly` cookies** and verify full **Docker Compose** deployment in CI/CD.

---

## What I Learned

- **Multi-Agent AI Orchestration:** Designing a stateful orchestrator with specialized agents rather than a single monolithic prompt.
- **Structured LLM Outputs:** Enforcing strict Pydantic validation on every Gemini response so downstream business logic never trusts raw text.
- **Grounded RAG Pipelines:** Combining section-aware chunking, content hashing, embeddings, citation tracking, and conflict detection.
- **Human-in-the-Loop Safety:** Separating AI *proposals* from human *approvals*, isolating patch execution in temporary sandbox copies, and bounding automated retries.
- **Backend & Security Engineering:** Implementing JWT `token_version` revocation, single-use hashed password reset tokens, RBAC boundaries, 28 normalized PostgreSQL tables with Alembic, and full-stack Pytest + Playwright verification.

---

## Author / Contact

**Wahid Naseem**

- **GitHub:** `<your-github-profile-url>`
- **LinkedIn:** `<your-linkedin-profile-url>`
- **Email:** `<your-email-address>`
