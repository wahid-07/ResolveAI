# ResolveAI – Engineering Decision Log

See also `docs/decisions.md` for Day 1–2 decisions.

## Decision 14: `google-genai` Async Client (`client.aio`) + Structured Pydantic Schemas
- **Considered:** Raw REST calls vs synchronous `google-genai` vs `client.aio` with `response_schema`.
- **Implemented:** `client.aio.models.generate_content` with `response_mime_type="application/json"` and Pydantic `response_schema`.
- **Reason:** Non-blocking FastAPI execution + strict schema validation so malformed LLM output is never trusted.

## Decision 15: Model Selection (`gemini-3.5-flash-lite`)
- **Finding:** Live API testing revealed `models/gemini-2.5-flash` returned `404 NOT_FOUND` for new users; Google's API recommended `gemini-3.5-flash-lite`.
- **Implemented:** Updated default `GEMINI_MODEL` to `gemini-3.5-flash-lite` and verified live integration.

## Decision 16: Persist User Message Before Calling Gemini
- **Implemented:** `AIOrchestrator.process_user_message` commits the user's `Message` before invoking Gemini.
- **Reason:** If Gemini times out, hits rate limits, or lacks an API key, the user's message is preserved in PostgreSQL and no fake assistant reply is fabricated.

## Decision 17: Return `200 null` on Uninitialized `/workflow`
- **Finding:** Playwright console monitoring caught a `404` when a brand-new conversation's `useEffect` queried `/workflow` before the first AI turn completed.
- **Implemented:** `GET /api/v1/conversations/{id}/workflow` returns `null` (`200 OK`) when uninitialized, keeping browser console error-free.

## Decision 18: Isolated Subprocess for Sandbox API Inspection
- **Finding:** Importing `sandbox_app.app.main` in-process collided with `backend/app/main.py` in `sys.modules["app.main"]`.
- **Implemented:** `SandboxTools.inspect_api` runs `TestClient` inside a short-lived Python subprocess with `PYTHONPATH=sandbox_app`, guaranteeing 100% module isolation.

## Decision 19: Isolated Temp Working Copy for Fix Validation
- **Considered:** Modifying `sandbox_app/` in-place vs copying to an isolated temp directory (`tempfile.mkdtemp` + `shutil.copytree`).
- **Implemented:** `FixAgent.apply_patch_in_isolated_sandbox` patches a temporary copy so the original reproducible bug in `sandbox_app/` stays intact for repeated demonstrations and production is never touched.

## Decision 20: Reuse Existing `issues` Table for PRD Engineering Tickets
- **Considered:** Creating a separate `engineering_tickets` table vs linking `PRDRequirementItem` to existing `issues` via `engineering_ticket_links`.
- **Implemented:** `EngineeringTicketLink` links `product_requirements` + `requirement_key` to `issues.id`.
- **Reason:** Avoids duplicate ticket/issue systems and lets generated tickets immediately use Day 2–4 RBAC, status tracking, and bug investigation workflows.

## Decision 21: Immutable `PRDVersion` Snapshots + Approval Reset on Edit
- **Implemented:** Every PRD update or conflict resolution inserts a new `PRDVersion` row; editing an `approved` PRD transitions it to `changes_requested` and resets stakeholder approvals to `pending`.
- **Reason:** Prevents silent overwriting of agreed requirements and preserves full auditability.
