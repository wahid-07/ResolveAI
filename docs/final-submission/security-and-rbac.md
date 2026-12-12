# ResolveAI – Security & RBAC Audit Summary

1. **Authentication:** `bcrypt` password hashing (`$2b$12$...`), signed HS256 JWT tokens with configurable expiry (`ACCESS_TOKEN_EXPIRE_MINUTES`), 401 on missing/invalid/expired tokens.
2. **RBAC (`admin`, `developer`, `user`):**
   - `user`: report issues, view own issues/conversations/PRDs, submit verification/reopen on own issues. Cannot approve code fixes (`403`), manage users (`403`), or resolve knowledge feedback (`403`).
   - `developer`: investigate & update assigned issues, approve sandbox fixes, resolve blockers, run due follow-ups, review knowledge feedback/conflicts.
   - `admin`: full user role management, issue assignment/deletion, PRD oversight, and approvals.
3. **Tool & Sandbox Isolation:**
   - `resolve_sandbox_path` rejects `..` traversal, absolute paths, and `.env`/`.pem`/`.key` files.
   - `inspect_database` executes only allowlisted read-only SQLite templates on `sandbox_app/sandbox.db`.
   - `SandboxTestRunner` executes only allowlisted `pytest` inside an isolated temporary copy (`shell=False`, 30s timeout).
4. **Secret Hygiene:** `.env` and `frontend/.env` are gitignored; `git grep "AIza"` confirmed zero secrets in tracked files.
