# ResolveAI

Autonomous AI Product & Engineering Agent.

## Tech Stack
- **Frontend:** React 19, Vite 8, Tailwind CSS v4, Axios, React Router, Lucide React
- **Backend:** FastAPI, Python 3.13, SQLAlchemy 2, Alembic
- **Database:** PostgreSQL 18 (port 5433) + pgvector (planned for Day 6 RAG)
- **Auth & Security:** bcrypt password hashing, JWT Bearer tokens (`python-jose`), RBAC (`admin`, `developer`, `user`)
- **AI:** Google Gemini API (Day 3+ integration)

## Local Development

### 1. Environment Variables
Root `.env` (never commit):
- `APP_NAME`, `APP_ENV`, `DEBUG`
- `DATABASE_URL` (e.g. `postgresql+psycopg://resolveai_user:<password>@localhost:5433/resolveai`)
- `SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`
- `GEMINI_API_KEY`, `GEMINI_MODEL`

Frontend `frontend/.env`:
- `VITE_API_BASE_URL=http://localhost:8000`

### 2. Backend
```powershell
cd backend
..\.venv\Scripts\Activate.ps1
$env:PYTHONPATH="."
alembic upgrade head
uvicorn app.main:app --reload
```

### 3. Frontend
```powershell
cd frontend
npm install
npm run dev
```

### 4. Running Tests
```powershell
cd backend
$env:PYTHONPATH="."
..\.venv\Scripts\pytest.exe -v
```

## API Endpoints (Day 2)
- **Health:** `GET /`, `GET /health`, `GET /health/db`
- **Auth:** `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`
- **Users (Admin):** `GET /api/v1/users`, `PATCH /api/v1/users/{user_id}/role`
- **Issues:** `POST /api/v1/issues`, `GET /api/v1/issues`, `GET /api/v1/issues/{issue_id}`, `PATCH /api/v1/issues/{issue_id}`, `DELETE /api/v1/issues/{issue_id}`
- **Conversations & AI Chat:** `POST /api/v1/conversations`, `GET /api/v1/conversations`, `GET /api/v1/conversations/{conversation_id}`, `GET /api/v1/conversations/{conversation_id}/messages`, `POST /api/v1/conversations/{conversation_id}/messages`, `GET /api/v1/conversations/{conversation_id}/workflow`, `GET /api/v1/conversations/{conversation_id}/classification-history`, `POST /api/v1/conversations/{conversation_id}/reclassify`

- **Bug Investigations:** `POST /api/v1/issues/{issue_id}/investigations`, `GET /api/v1/issues/{issue_id}/investigations`, `GET /api/v1/investigations/{investigation_id}`, `GET /api/v1/investigations/{investigation_id}/evidence`, `POST /api/v1/investigations/{investigation_id}/propose-fix`, `POST /api/v1/investigations/{investigation_id}/approve-fix`, `POST /api/v1/investigations/{investigation_id}/run-tests`, `POST /api/v1/investigations/{investigation_id}/retry`, `POST /api/v1/investigations/{investigation_id}/escalate`

- **Product Management (PRDs, Conflicts, Tickets):** `POST/GET /api/v1/product-requirements`, `GET/PATCH /api/v1/product-requirements/{prd_id}`, `GET /.../versions`, `POST /.../analyze`, `POST /.../challenge-solution`, `POST /.../generate-prd`, `POST /.../generate-acceptance-criteria`, `POST /.../generate-metrics`, `POST /.../analyze-dependencies`, `POST /.../stakeholders`, `POST /.../reviews`, `POST /.../conflicts`, `POST /api/v1/conflicts/{conflict_id}/resolve`, `POST /.../generate-tickets`

- **Knowledge & RAG:** `POST/GET /api/v1/knowledge/sources`, `POST /.../ingest`, `POST /api/v1/knowledge/search`, `POST /api/v1/knowledge/ask`, `POST /api/v1/knowledge/feedback`, `POST /.../feedback/{id}/review`, `GET/POST /api/v1/knowledge/conflicts`, `POST /.../conflicts/{id}/review`
- **Ownership, Follow-ups & Verification:** `GET/PATCH /api/v1/issues/{id}/ownership`, `GET/POST /api/v1/issues/{id}/blockers`, `POST /api/v1/blockers/{id}/resolve`, `GET/POST /api/v1/follow-ups`, `POST /api/v1/follow-ups/run-due`, `GET /api/v1/notifications`, `POST/GET /api/v1/issues/{id}/verification`, `POST /api/v1/issues/{id}/reopen`

## Known Limitations
See `docs/known-limitations.md`.

## Project Status
- **Day 1–5:** Auth, RBAC, Issues, Gemini Orchestrator, Sandbox Bug Resolution, Product Management & PRDs.
- **Day 6:** Knowledge & RAG (`gemini-embedding-001`), Human Feedback, Knowledge Conflicts, Ownership, Blockers, Persistent Follow-ups, Notifications, Resolution Verification & Reopen (`docs/day-6-implementation.md`).
