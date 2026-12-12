# ResolveAI – Knowledge & RAG Architecture

1. **Ingestion (`KnowledgeService.create_source` + `ingest_source`):**
   - Validates non-empty content, computes SHA-256 `content_hash` to prevent duplicates, splits into heading-aware chunks, generates embeddings (`gemini-embedding-001`), and stores `KnowledgeChunk` rows in PostgreSQL.
2. **Retrieval (`VectorStore.search`):**
   - Filters by `embedding_model`, `ingestion_status == 'indexed'`, `visibility` (`public` vs `restricted` owner/admin), `source_types`, `validity_status`, and `min_similarity`.
3. **Grounded RAG (`KnowledgeService.ask_rag`):**
   - Returns explicit insufficient-evidence response if 0 chunks meet threshold; otherwise calls Gemini with `RAGAnswerOutput` schema citing source titles, versions, timestamps, and flagging `conflicting` or `outdated` sources.
4. **Feedback & Conflicts:**
   - `KnowledgeFeedback` preserves original AI decisions alongside human corrections (`pending` until approved by `developer`/`admin`).
   - `KnowledgeConflict` preserves both contradictory sources and marks the superseded one only after authorized review.
