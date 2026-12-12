# ResolveAI – Ownership & Follow-up Workflow

1. **Ownership & Blockers (`OwnershipService`):**
   - Tracks `assigned_to`, requester, open blockers (`IssueBlocker`), pending follow-ups, and computes real next-action summaries.
2. **Persistent Follow-up Engine:**
   - Schedules `FollowUp` rows in PostgreSQL (preventing duplicates for the same entity/recipient/type).
   - `execute_due_follow_ups` processes due reminders, creates in-app `Notification` records, increments `attempt_count`, and stops when completed or `max_attempts` is reached.
3. **Resolution Verification & Reopening:**
   - Developer/Admin marks issue resolved (`POST /issues/{id}/verification` with `action="request"`), creating `ResolutionVerification(outcome="awaiting_requester")` and notifying the requester in-app.
   - Original requester verifies (`verified_resolved` -> `closed`) or reopens (`POST /issues/{id}/reopen` -> `reopened`, preserving previous resolution & linking prior investigation).
