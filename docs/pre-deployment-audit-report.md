# ResolveAI – Pre-Deployment Audit & Production Readiness Report

**Audit Date:** 2026-12-13  
**Final Readiness Status:** **READY WITH DOCUMENTED LIMITATIONS**

---

## 1. Executive Summary
A complete end-to-end pre-deployment audit was performed across the ResolveAI frontend (React 19, Vite 8, Tailwind CSS v4), backend (FastAPI, Python 3.13, SQLAlchemy 2), PostgreSQL 18 database (28 tables, Alembic head `1e10d2727f8b`), AI orchestration/agent services (Google Gemini), isolated sandbox bug-resolution engine, and deployment configurations.

Two P1 cross-user authorization defects (`POST /api/v1/follow-ups` and `POST/GET /api/v1/knowledge/conflicts`) and three P2 deployment/usability gaps (hardcoded CORS, missing production `DEBUG`/`SECRET_KEY` startup guardrails, missing auth rate limiting, and missing Admin Issue Assignment UI) were identified, fixed, and verified with new regression tests. After all fixes, **57/57** mocked backend tests, **4/4** Playwright E2E tests, and the Vite production build passed with zero errors.

---

## 2. Application Architecture Reviewed
- **Frontend:** `frontend/src/` (10 pages, `AuthContext`, Axios JWT interceptors, `ProtectedRoute`, responsive `MainLayout`).
- **Backend:** `backend/app/main.py`, 8 FastAPI routers (`auth`, `users`, `issues`, `conversations`, `investigations`, `product_requirements`, `knowledge`, `ownership`), `core/` (`config.py`, `security.py`, `rate_limit.py`, `email.py`), and `services/` (`ai/`, `bug_resolution/`, `product_management/`, `knowledge/`, `ownership/`).
- **Database:** PostgreSQL 18 on port `5433` (`resolveai`), 28 tables managed by 9 Alembic migrations (`1e10d2727f8b (head)`).
- **Sandbox:** `sandbox_app/` (isolated collection management app with intentional `metrics_service.py` bug).

---

## 3. Modules Tested
- Authentication, Password Reset & Session Invalidation (`token_version`)
- Role-Based Access Control (`user`, `developer`, `admin`) & Local Role CLI
- Issue Management CRUD & Admin Issue Assignment
- AI Workspace, Requirement Gathering & Classification Revision
- Autonomous Bug Investigation, Root Cause Analysis, Fix Approval & Isolated Sandbox Execution
- Product Requirement Management, Stakeholder Approvals, Conflict Preservation & Versioning
- Knowledge Ingestion, Grounded RAG, Feedback & Knowledge Conflicts
- Ownership, Blockers, Follow-ups, Notifications & Verification/Reopening

---

## 4. Before / After Test Execution Results

| Suite | Before Fixes | After Fixes | Notes |
| :--- | :--- | :--- | :--- |
| **Backend Automated (`pytest -m "not live_gemini"`)** | `53 passed, 4 deselected` (`73.17s`) | **`57 passed, 4 deselected`** (`32.86s`) | +4 new regression tests added & passing |
| **Live Gemini Tests (`-m live_gemini`)** | `4 deselected` | `4 deselected` (not re-run in this audit) | `test_live_gemini_requirement_gathering`, `test_live_gemini_sandbox_root_cause_analysis`, `test_live_gemini_business_analysis_and_challenge`, `test_live_gemini_embeddings_and_rag` |
| **Frontend Production Build (`npm run build`)** | Passed (`2.80s`, 0 errors) | **Passed** (`1.34s`, 0 errors) | `2294` modules bundled |
| **Frontend Linter (`npm run lint`)** | `0 errors, 13 warnings` | **`0 errors, 13 warnings`** | Pre-existing hook/context warnings only |
| **Playwright E2E (`npx playwright test`)** | `4 passed` (`26.4s`) | **4 passed** (`14.5s`) | Includes Admin Assign Developer UI check |
| **Sandbox Baseline (`sandbox_app/tests/test_metrics.py`)** | Timed out in restricted terminal sandbox (`task-1114`) | **Completed in `0.96s`** (`2 passed, 1 intentional fail`) | Intentional baseline bug (`12000.0 != 10000.0`) preserved |

---

## 5. Browser E2E & API / Database Verification
- **Playwright E2E (`frontend/tests/e2e.spec.js`):**
  1. Protected routes redirect to `/login`; invalid login returns HTTP `401` and displays `"Invalid email or password"`.
  2. Registration, auto-login, Dashboard, Issue creation, AI Workspace message persistence across reload, Logout, and post-logout route protection.
  3. RBAC check: normal `user` cannot see status dropdown or `"Assign Developer"` selector; `admin` sees both and successfully updates issue status (`PATCH 200`).
  4. Forgot Password & Reset Password UI flow with `token_version` session invalidation.
- **Database & Health:**
  - `GET /health` → `{"status":"healthy","application":"ResolveAI"}`
  - `GET /health/db` → `{"status":"connected","database":"resolveai"}`
  - `alembic current` == `alembic heads` (`1e10d2727f8b (head)`).

---

## 6. Security Findings & Fixes Applied

| ID | Severity | Finding & Root Cause | Files Modified | Fix Implemented & Regression Test |
| :--- | :--- | :--- | :--- | :--- |
| **F-01** | **P1** | **Follow-up Injection:** `POST /api/v1/follow-ups` allowed any user to schedule follow-ups for arbitrary `issue_id`, `prd_id`, or `recipient_id`. | `backend/app/api/routes/ownership.py`, `backend/tests/test_day6_ownership_followups.py` | Enforced `_get_issue_with_access`, PRD owner/admin check, recipient existence check, and `admin`/`developer` restriction for targeting other recipients. Tested in `test_followup_creation_blocks_unauthorized_cross_user_access`. |
| **F-02** | **P1** | **Restricted Knowledge Conflict Exposure:** `POST /api/v1/knowledge/conflicts` allowed linking `restricted` sources owned by other users; `GET /conflicts` returned all conflicts. | `backend/app/api/routes/knowledge.py`, `backend/tests/test_day6_knowledge_rag.py` | Enforced `_can_access_source` on `source_a` and `source_b` during creation (`403`) and filtered `GET /conflicts` for non-admin users. Tested in `test_knowledge_conflict_blocks_unauthorized_restricted_sources`. |
| **F-03** | **P2** | **Hardcoded CORS & Missing Prod Guardrails:** `main.py` hardcoded `localhost:5173`; no startup block if `APP_ENV=production` had `DEBUG=true` or weak `SECRET_KEY`. | `backend/app/core/config.py`, `backend/app/main.py`, `.env.example`, `backend/tests/test_auth.py` | Added `CORS_ORIGINS`, `cors_origins_list`, and `validate_runtime_security()` in FastAPI `lifespan`. Tested in `test_production_security_validation_blocks_debug_and_weak_secret`. |
| **F-04** | **P2** | **Missing Auth Rate Limiting:** `/login` and `/forgot-password` lacked brute-force rate limiting. | `backend/app/core/rate_limit.py`, `backend/app/api/routes/auth.py`, `backend/tests/test_auth.py` | Added thread-safe sliding-window limiter returning HTTP `429` with `Retry-After` without leaking account existence. Tested in `test_login_and_forgot_password_rate_limiting`. |
| **F-05** | **P2** | **Missing Admin Issue Assignment UI:** Frontend `IssuesPage` lacked an Admin-only `assigned_to` selector. | `frontend/src/services/api.js`, `frontend/src/pages/IssuesPage.jsx`, `backend/tests/test_rbac_issues_conversations.py`, `frontend/tests/e2e.spec.js` | Added Admin-only `Assign Developer` dropdown calling `GET /api/v1/users` + `PATCH /api/v1/issues/{id}`; added backend 403 tests + E2E visibility assertions. |
| **F-06** | **P2** | **Sandbox Baseline Stall Investigation:** `sandbox_app` pytest stalled inside Windows restricted terminal sandbox because Starlette `TestClient` uses `anyio` `socket.socketpair()`. | *No code change required* | Verified outside restricted socket sandbox (`0.96s`, intentional `12000.0 != 10000.0` baseline preserved). |

---

## 7. Screenshots Captured
All **10** screenshots are saved in `docs/screenshots/` and linked in `README.md`:
`login.png`, `Create Account.png`, `forgot-password.png`, `reset-password.png`, `dashboard.png`, `AI workspace.png`, `issues.png`, `PRD workspace.png`, `knowledge base.png`, `ownership.png`.

---

## 8. Unresolved Issues, Infrastructure Limitations & Pre-Deployment Checklist
1. **PostgreSQL `pgvector` Unavailable Locally:** Embeddings are stored in PostgreSQL `JSON` and compared in Python (`VectorStore`). Install `pgvector` in production Postgres for scale.
2. **Frontend JWT in `sessionStorage`:** Convenient for local dev; migrate to `HttpOnly; Secure; SameSite` cookies behind HTTPS for production hardening.
3. **In-Memory Rate Limiter:** `SlidingWindowRateLimiter` (`backend/app/core/rate_limit.py`) is process-local and keys by `request.client.host`. Multi-worker deployments or reverse-proxied traffic require a shared Redis-backed rate limiter and trusted proxy header handling (`--proxy-headers`).
4. **Docker Not Installed Locally:** `docker-compose.yml`, `backend/Dockerfile`, and `frontend/Dockerfile` were reviewed statically but `docker compose up` was not executed on this machine.
5. **External Integrations Unconfigured Locally:** SMTP credentials, Slack/WhatsApp channels, and a remote Git repository (`pr_url: null`) are not configured.
6. **Pre-existing Hygiene (P3):** 3 `PytestCollectionWarning`s in `test_runner.py`, 13 `oxlint` warnings, and placeholder `/settings` route.

### Production Deployment Checklist
- [ ] Set `APP_ENV=production`, `DEBUG=false`, strong `SECRET_KEY` (>=32 chars), and production `CORS_ORIGINS` / `FRONTEND_URL`.
- [ ] Configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, and `SMTP_FROM_EMAIL`.
- [ ] Configure `GEMINI_API_KEY` and verify quota/billing.
- [ ] Run `alembic upgrade head` against production PostgreSQL (and install `pgvector` if enabling native vector indexing).
- [ ] Build and verify containers via `docker compose up --build` behind TLS (HTTPS).
