# ResolveAI – Day 6 Implementation Guide

## 1. PostgreSQL & `pgvector` Status
- Local PostgreSQL 18.4 (`x86_64-windows`, port `5433`) does not have the `vector` extension installed (`pg_available_extensions` returned 0 rows).
- A full `pg_dump` backup was created prior to Day 6 schema changes.
- `VectorStore` (`app/services/knowledge/vector_store.py`) persists embeddings in PostgreSQL `knowledge_chunks.embedding` (`JSON`) and computes cosine similarity with metadata, permission, and model-version filtering, keeping the interface compatible with future `pgvector` migration.

## 2. Embeddings & Chunking
- **Chunker (`chunker.py`):** Section-heading-aware overlapping text splitter (`max_chars=900`, `overlap_chars=150`).
- **Embedding Model (`embedding_service.py`):** Verified `gemini-embedding-001` via `google-genai` async `embed_content`, with dimension validation (`embedding_dim` + `embedding_model` stored per chunk) and bounded retries.

## 3. Live Evaluation (`tests/ai/run_day6_eval.py`)
Executed against live `gemini-embedding-001` + `gemini-3.5-flash-lite`:
- `chunks_retrieved`: `1`
- `top_similarity`: `0.7675`
- `sources_cited`: `["Collection Dashboard Cancelled Bug"]`
- `rag_confidence`: `1.0`
- `total_latency_ms`: `2420`
