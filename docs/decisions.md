# ResolveAI – Engineering Decision Log

## Decision 1–8 (Day 1)
- FastAPI, React, PostgreSQL, Gemini API, Central Orchestrator, SQLAlchemy, pgvector, Human Approval.

## Decision 9: Direct `bcrypt` instead of `passlib[bcrypt]`
- **Considered:** `passlib[bcrypt]` vs direct `bcrypt` library.
- **Rejected:** `passlib[bcrypt]` (can hit compatibility issues with `bcrypt >= 4.1` / `5.x`).
- **Implemented:** Direct `bcrypt.hashpw` / `bcrypt.checkpw` in `app/core/security.py`.
- **Trade-off:** Simple, zero-warning, industry-standard hashing; easy to swap later if Argon2 is needed.

## Decision 10: Regex Email Validator in Pydantic Schemas
- **Considered:** `pydantic.EmailStr` (requires `email-validator` package) vs regex `field_validator`.
- **Implemented:** Normalized lowercase + regex validation in `app/schemas/auth.py` so no extra runtime dependency is required.

## Decision 11: Preserving `issues.category` as `issue_type`
- **Considered:** Renaming `issues.category` column to `issue_type` vs keeping `category` in DB and exposing `issue_type` property + Pydantic schema field.
- **Implemented:** Kept `category` column intact in PostgreSQL to preserve Day 1 schema compatibility, added `@property def issue_type` on `Issue` model, and added `classification_reason`, `expected_behavior`, `actual_behavior`, `assigned_to`, `updated_at` via Alembic migration `aee1b3e21bc5`.

## Decision 12: Development JWT Storage in `sessionStorage`
- **Considered:** `HttpOnly` cookies vs `localStorage` vs `sessionStorage` Bearer token.
- **Implemented:** `sessionStorage` Bearer token for Day 2 local development (clears automatically when browser tab closes, never stores passwords).
- **Trade-off / Limitation:** `sessionStorage` is still accessible to JavaScript (XSS risk) compared to `HttpOnly; Secure; SameSite` cookies. Moving to `HttpOnly` cookies + CSRF protection is recommended before production deployment.

## Decision 13: Transactional Savepoint Rollback for Pytest
- **Implemented:** `backend/tests/conftest.py` wraps each test in a PostgreSQL transaction with `join_transaction_mode="create_savepoint"` and rolls back on teardown, testing real PostgreSQL constraints without polluting the `resolveai` database.
