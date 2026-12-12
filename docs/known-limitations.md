# ResolveAI – Known Limitations

1. **Vector Search (`pgvector`):** `pgvector` is not installed in local PostgreSQL 18.4; `VectorStore` persists embeddings in PostgreSQL `JSON` and computes cosine similarity in Python until `pgvector` is installed.
2. **External Notifications:** Follow-ups create persistent in-app `Notification` records; Email/Slack/WhatsApp delivery requires an external provider integration.
3. **Final Polish & Deployment:** Full system demo video, Docker/deployment packaging, and final assignment submission prep remain for Day 7.
4. **Single-Turn Classification Conservatism:** Live `gemini-3.5-flash-lite` evaluation (`3/5`) showed `RequirementAgent` sometimes asks a follow-up question on 1-turn feature/enhancement prompts (`50-60%` completeness) rather than classifying immediately.
5. **Development JWT Storage:** Frontend stores Bearer JWT in `sessionStorage` for local development; `HttpOnly; Secure; SameSite` cookies are recommended for production.
