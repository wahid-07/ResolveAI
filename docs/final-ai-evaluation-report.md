# ResolveAI – Final AI Evaluation Report

Executed via `backend/tests/ai/run_all_evaluations.py` against live `gemini-3.5-flash-lite` and `gemini-embedding-001` (total duration: `27,943 ms`).

## 1. Day 3: Requirement Gathering & Classification
- **Result:** `2/5` cases matched strict 1-turn/2-turn stage expectations (`eval_01_ambiguous_bug` & `eval_05_ambiguous_productivity` passed).
- **Observation:** `eval_02`, `eval_03`, and `eval_04` scored `50%`, `50%`, and `75%` completeness (`1500–3313 ms`), conservatively asking 1 additional clarifying question instead of classifying early.
- **Mocked Deterministic Tests:** All 8 Day 3 AI workflow & classification tests pass (`100%`).

## 2. Day 4: Autonomous Bug Investigation & Sandbox Fix
- **Tools Executed:** `log_analyzer`, `api_inspector`, `database_inspector`, `code_inspector`, `test_discovery` (`5/5` tools).
- **Root Cause Confirmed:** `true` (`rca_confidence: 1.0`, `rca_latency_ms: 3178`).
- **Fix Proposal & Isolated Sandbox Validation:** `fix_latency_ms: 1245`, `isolated_test_passed: true` (`exit_code: 0`).

## 3. Day 5: Product Management & Conflict Analysis
- `business_analysis_ready`: `false` (vague productivity prompt correctly flagged)
- `missing_info_detected`: `4`
- `alternatives_generated`: `2`
- `conflict_detected`: `true` (`conflict_options: 2`)
- `metrics_pending_input_preserved`: `true`
- `total_latency_ms`: `8355`

## 4. Day 6: Knowledge Ingestion & Grounded RAG
- `embedding_model`: `gemini-embedding-001`
- `chunks_retrieved`: `1` (`top_similarity: 0.7684`)
- `sources_cited`: `["Collection Dashboard Cancelled Bug"]`
- `rag_confidence`: `1.0`
- `total_latency_ms`: `2438`
