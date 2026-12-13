# ResolveAI – Day 3 Implementation Guide

## 1. Gemini Integration (`app/services/ai/gemini_client.py`)
- Uses the official `google-genai` SDK (`v3.9.0`) with `client.aio.models.generate_content(...)` so FastAPI's async event loop is never blocked.
- Configured via `.env` (`GEMINI_API_KEY`, `GEMINI_MODEL=gemini-3.5-flash-lite`).
- Enforces structured JSON output via `types.GenerateContentConfig(response_mime_type="application/json", response_schema=...)` and validates every response with Pydantic.
- Handles timeouts (`asyncio.wait_for`), rate limits (`429`), bounded retries, token usage tracking, and latency logging without exposing secrets.
- **Missing API Key Behavior:** The app starts normally; auth, issues, and conversation reads keep working; AI message endpoints return HTTP `503` while preserving the user's message in PostgreSQL.

## 2. Central AI Orchestrator (`app/services/ai/orchestrator.py`)
1. Saves the user's message to PostgreSQL first (never lost on AI failure).
2. Loads conversation history and `ConversationWorkflowState`.
3. Runs `RequirementAgent` to update `known_facts`, `assumptions`, `missing_information`, `asked_questions`, and `completeness_score`.
4. If `ready_for_classification` is true (or revising an existing classification), runs `ClassificationAgent` with candidate existing issues from PostgreSQL.
5. Logs every AI call in `ai_execution_logs` and preserves every classification change in `classification_histories`.

## 3. Classification & Revision
- Categories: `bug`, `feature`, `enhancement`, `configuration_operational`, `duplicate`.
- Revisions (e.g. `bug` -> `configuration_operational` when compliance evidence arrives) append a new `ClassificationHistory` row with `previous_category`, `new_category`, `reason`, `supporting_evidence`, and `confidence`.

## 4. AI Evaluation Results (`tests/ai/run_eval.py`)
- Executed against live `gemini-3.5-flash-lite` using `tests/ai/evaluation_cases.json`:
  - **Score:** `3/5` cases matched 1-turn expectations:
    - `eval_01_ambiguous_bug`: PASS (`gathering_requirements`, completeness `30%`, `1694ms`)
    - `eval_04_operational_revision`: PASS (`configuration_operational` after compliance evidence, `4370ms`)
    - `eval_05_ambiguous_productivity`: PASS (`gathering_requirements`, completeness `20%`, `1241ms`)
    - `eval_02_clear_feature` & `eval_03_enhancement`: `RequirementAgent` conservatively asked a clarifying question (`completeness` `60%` / `50%`) instead of classifying in 1 turn.
