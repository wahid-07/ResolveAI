# ResolveAI – Architecture Overview

ResolveAI is an Autonomous AI Product & Engineering Agent built across 4 layers:

1. **Frontend (React 19 + Vite 8 + Tailwind CSS v4):**
   - Pages: Login, Register, Dashboard (`/`), AI Workspace (`/workspace`), Issues & Autonomous Investigation (`/issues`), PRD Workspace (`/prd`), Knowledge Base (`/knowledge`), Ownership & Follow-ups (`/ownership`).
2. **Backend (FastAPI + Python 3.13 + SQLAlchemy 2 + Alembic):**
   - Modular routers for Auth, Users, Issues, Conversations, Bug Investigations, Product Requirements, Knowledge & RAG, and Ownership/Follow-ups.
3. **AI Intelligence Layer (`google-genai` `gemini-3.5-flash-lite` & `gemini-embedding-001`):**
   - `AIOrchestrator` (`RequirementAgent`, `ClassificationAgent`)
   - `InvestigationOrchestrator` (`SandboxTools`, `RootCauseAnalyzer`, `FixAgent`, `SandboxTestRunner`, `RecoveryManager`, `PullRequestManager`)
   - `ProductAgent` (Business Analysis, Solution Challenger, PRD Generator, Conflicts, Tickets)
   - `KnowledgeService` (Chunker, Embeddings, VectorStore, Grounded RAG, Feedback)
   - `OwnershipService` (Blockers, Persistent Follow-ups, Notifications, Verification & Reopening)
4. **Data & Sandbox Layer:**
   - PostgreSQL 18 (28 tables managed by Alembic, head `b9aff7a0ea84`).
   - Isolated `sandbox_app/` (FastAPI + SQLite) for safe, reproducible bug investigation and test validation.
