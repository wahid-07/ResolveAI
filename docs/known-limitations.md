# ResolveAI – Known Limitations

1. **Vector Search (`pgvector`):** `pgvector` is not yet installed in local PostgreSQL 18; Day 3 duplicate detection uses keyword-overlap candidate filtering + Gemini semantic assessment.
2. **Remote GitHub PR Push:** No `git remote` is configured locally, so `PullRequestManager` prepares a branch name and PR-ready Markdown summary (`local_pr_prepared`, `pr_url=null`) rather than pushing to GitHub.
3. **Ownership Follow-ups & RAG:** Automated follow-ups, issue verification/reopen loops, and `pgvector` RAG knowledge retrieval are planned for Day 6.
4. **Single-Turn Classification Conservatism:** Live `gemini-3.5-flash-lite` evaluation (`3/5`) showed `RequirementAgent` sometimes asks a follow-up question on 1-turn feature/enhancement prompts (`50-60%` completeness) rather than classifying immediately.
5. **Development JWT Storage:** Frontend stores Bearer JWT in `sessionStorage` for local development; `HttpOnly; Secure; SameSite` cookies are recommended for production.
