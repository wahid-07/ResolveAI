# ResolveAI – Setup & Deployment Guide

## Prerequisites
- Python 3.13+
- Node.js 20+
- PostgreSQL 18 (configured on port `5433` locally, or `5432` via Docker)
- Google Gemini API key

## Local Setup (Windows PowerShell)
1. **Environment:** Copy `.env.example` to `.env` and `frontend/.env.example` to `frontend/.env`. Set `DATABASE_URL`, `SECRET_KEY`, and `GEMINI_API_KEY`.
2. **Backend:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r backend/requirements.txt
   cd backend
   $env:PYTHONPATH="."
   alembic upgrade head
   uvicorn app.main:app --reload --port 8000
   ```
3. **Frontend:**
   ```powershell
   cd frontend
   npm install
   npm run dev -- --port 5173
   ```
4. **Health Checks:**
   - `GET http://127.0.0.1:8000/health`
   - `GET http://127.0.0.1:8000/health/db`

## Docker Compose (For Containerized Environments)
```bash
docker compose up --build -d
docker compose exec backend alembic upgrade head
```
*(Note: Docker is not installed on the local development machine; Dockerfiles and `docker-compose.yml` are prepared for containerized deployment.)*

## Local Role Management CLI (First Admin / Developer Bootstrap)
To safely promote a registered user to `admin` or `developer` locally (without exposing any public HTTP endpoint):
```powershell
cd backend
..\.venv\Scripts\Activate.ps1
$env:PYTHONPATH="."
python scripts/manage_role.py --email user@example.com --role admin
```
The script requires interactive confirmation (`yes`), updates `users.role`, increments `token_version` to invalidate existing JWT sessions, and records an `AuditEvent`.
