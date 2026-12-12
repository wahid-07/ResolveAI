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
- **Conversations & Chat:** `POST /api/v1/conversations`, `GET /api/v1/conversations`, `GET /api/v1/conversations/{conversation_id}`, `GET /api/v1/conversations/{conversation_id}/messages`, `POST /api/v1/conversations/{conversation_id}/messages`

## Known Limitations (Day 2)
- Gemini AI Orchestrator is not wired yet; `POST /conversations/{id}/messages` stores a Day 2 placeholder assistant reply.
- `pgvector` is not yet installed in local PostgreSQL 18 (planned before Day 6 RAG).
- Frontend stores JWT access token in `sessionStorage` for local development (see `docs/decisions.md` for security trade-offs).

## Project Status
- **Day 1:** Project foundation, PostgreSQL schema, Alembic, React shell.
- **Day 2:** JWT Auth, RBAC, Issues CRUD, Persistent Conversations/Messages, Frontend integration, Pytest suite.
