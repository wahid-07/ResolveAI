# ResolveAI – Known Limitations

1. **PostgreSQL `pgvector` Unavailable Locally:** Local PostgreSQL 18.4 (`x86_64-windows`) does not have the `vector` extension installed. `VectorStore` persists embeddings in PostgreSQL `JSON` and computes cosine similarity in Python.
2. **Remote GitHub PR Push:** No `git remote` is configured locally; `PullRequestManager` prepares local branch metadata and PR Markdown (`pr_url: null`).
3. **External Notification Channels:** Follow-ups create persistent in-app `Notification` records; Email/Slack/WhatsApp providers are not configured.
4. **Docker Not Installed Locally:** `Dockerfile`s and `docker-compose.yml` are prepared and reviewed, but `docker compose up` was not executed on this machine because Docker is not installed.
5. **Development JWT Storage:** Frontend stores Bearer tokens in `sessionStorage` for local development; `HttpOnly` cookies are recommended for production.
