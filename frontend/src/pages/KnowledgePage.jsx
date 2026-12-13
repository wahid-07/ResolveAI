import { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Database,
  Loader2,
  Plus,
  Search,
  Sparkles,
  ThumbsDown,
} from "lucide-react";
import { knowledgeAPI } from "../services/api";

const SOURCE_TYPES = [
  "resolved_bug",
  "product_documentation",
  "historical_prd",
  "business_rule",
  "resolution_summary",
];

export default function KnowledgePage() {
  const [sources, setSources] = useState([]);
  const [conflicts, setConflicts] = useState([]);
  const [query, setQuery] = useState("");
  const [ragResult, setRagResult] = useState(null);
  const [searching, setSearching] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [feedbackNotice, setFeedbackNotice] = useState("");
  const [showNew, setShowNew] = useState(false);

  const [title, setTitle] = useState("");
  const [sourceType, setSourceType] = useState("resolved_bug");
  const [content, setContent] = useState("");

  const loadData = async () => {
    try {
      const [sRes, cRes] = await Promise.all([
        knowledgeAPI.listSources(),
        knowledgeAPI.listConflicts(),
      ]);
      setSources(sRes.data);
      setConflicts(cRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load knowledge base");
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreateAndIngest = async (e) => {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const res = await knowledgeAPI.createSource({
        title,
        source_type: sourceType,
        content,
      });
      await knowledgeAPI.ingestSource(res.data.id);
      setTitle("");
      setContent("");
      setShowNew(false);
      await loadData();
    } catch (err) {
      setError(
        err.response?.data?.detail || "Failed to ingest knowledge source"
      );
    } finally {
      setBusy(false);
    }
  };

  const handleAsk = async (e) => {
    e.preventDefault();
    if (!query.trim() || searching) return;
    setSearching(true);
    setError("");
    setFeedbackNotice("");
    try {
      const res = await knowledgeAPI.ask(query.trim());
      setRagResult(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Knowledge RAG query failed");
    } finally {
      setSearching(false);
    }
  };

  const handleFlagFeedback = async () => {
    if (!ragResult) return;
    setFeedbackNotice("");
    try {
      await knowledgeAPI.submitFeedback({
        feedback_type: "rag_feedback",
        original_decision: ragResult.rag_answer.answer.slice(0, 300),
        human_correction: "Flagged by user for knowledge review",
        explanation: `Query: ${query}`,
      });
      setFeedbackNotice("Feedback recorded for human review.");
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to submit feedback");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h3 className="text-xl font-bold text-[#111827] tracking-tight">
            Knowledge & Continuous Learning (RAG)
          </h3>
          <p className="text-xs sm:text-sm text-[#6B7280] mt-0.5">
            Ingest historical bugs, PRDs, and business rules for grounded AI
            retrieval.
          </p>
        </div>
        <button
          onClick={() => setShowNew((v) => !v)}
          className="saas-btn-primary"
        >
          <Plus size={16} />
          {showNew ? "Cancel" : "Add & Index Knowledge"}
        </button>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-[#DC2626] text-sm">
          {error}
        </div>
      )}

      {feedbackNotice && (
        <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-[#16A34A] text-sm flex items-center gap-2">
          <CheckCircle2 size={16} />
          <span>{feedbackNotice}</span>
        </div>
      )}

      {showNew && (
        <form
          onSubmit={handleCreateAndIngest}
          className="saas-card p-6 space-y-4"
        >
          <h4 className="font-semibold text-[#111827]">
            Ingest Knowledge Source
          </h4>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <input
              required
              minLength={3}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Source Title (e.g. Collection Dashboard Cancelled Filter Bug)"
              className="saas-input"
            />
            <select
              value={sourceType}
              onChange={(e) => setSourceType(e.target.value)}
              className="saas-input"
            >
              {SOURCE_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
          <textarea
            required
            rows={4}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="Paste resolved bug summary, PRD decision, or business rule..."
            className="saas-input"
          />
          <button type="submit" disabled={busy} className="saas-btn-primary">
            {busy ? "Chunking & Embedding..." : "Save & Ingest"}
          </button>
        </form>
      )}

      {/* Grounded RAG Search */}
      <div className="saas-card p-5 space-y-4">
        <form onSubmit={handleAsk} className="flex flex-col sm:flex-row gap-3">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Ask historical knowledge (e.g. Why did collection dashboard show wrong numbers?)"
            className="saas-input flex-1"
          />
          <button
            type="submit"
            disabled={!query.trim() || searching}
            className="saas-btn-primary px-5 shrink-0"
          >
            {searching ? (
              <Loader2 size={15} className="animate-spin" />
            ) : (
              <Search size={15} />
            )}
            Ask RAG
          </button>
        </form>

        {ragResult && (
          <div className="saas-ai-card p-5 space-y-3 text-xs">
            <div className="flex justify-between items-start gap-3">
              <p className="font-semibold text-[#111827] text-sm flex items-center gap-1.5">
                <Sparkles size={15} className="text-[#4F46E5]" />
                Grounded Answer
              </p>
              <button
                onClick={handleFlagFeedback}
                className="text-[#6B7280] hover:text-[#DC2626] flex items-center gap-1 font-medium transition-colors cursor-pointer"
              >
                <ThumbsDown size={13} /> Flag Incorrect
              </button>
            </div>
            <p className="text-[#111827] whitespace-pre-wrap leading-relaxed bg-white/90 p-3.5 rounded-xl border border-indigo-100">
              {ragResult.rag_answer.answer}
            </p>
            {ragResult.rag_answer.retrieved_sources?.length > 0 && (
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="font-semibold text-[#4F46E5]">Sources:</span>
                {ragResult.rag_answer.retrieved_sources.map((src, i) => (
                  <span
                    key={i}
                    className="px-2.5 py-0.5 rounded-full bg-white border border-indigo-200 text-[#4F46E5] font-medium"
                  >
                    {src}
                  </span>
                ))}
              </div>
            )}
            {ragResult.rag_answer.conflicting_information?.length > 0 && (
              <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-[#D97706]">
                <span className="font-semibold">Conflicts Detected: </span>
                {ragResult.rag_answer.conflicting_information.join(" · ")}
              </div>
            )}
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="saas-card p-5 space-y-3">
          <h4 className="font-semibold text-sm text-[#111827] flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-[#EEF0FF] text-[#4F46E5] flex items-center justify-center">
              <Database size={15} />
            </div>
            Knowledge Sources ({sources.length})
          </h4>
          {sources.length === 0 ? (
            <p className="text-xs text-[#6B7280] py-4">
              No knowledge sources yet.
            </p>
          ) : (
            <div className="space-y-2.5">
              {sources.map((s) => (
                <div
                  key={s.id}
                  className="p-3.5 rounded-xl border border-[#E5E7EB] bg-[#F5F6FC]/60 text-xs flex justify-between items-start gap-3 hover:border-indigo-200 hover:bg-[#EEF0FF]/40 transition-all"
                >
                  <div>
                    <p className="font-semibold text-[#111827]">{s.title}</p>
                    <p className="text-[#6B7280] mt-0.5">
                      {s.source_type} · v{s.version} · {s.validity_status}
                    </p>
                  </div>
                  <span className="px-2.5 py-0.5 h-fit rounded-full bg-emerald-50 text-[#16A34A] border border-emerald-200 uppercase font-semibold text-[10px]">
                    {s.ingestion_status}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="saas-card p-5 space-y-3">
          <h4 className="font-semibold text-sm text-[#111827] flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-amber-50 text-[#D97706] flex items-center justify-center">
              <AlertTriangle size={15} />
            </div>
            Knowledge Conflicts ({conflicts.length})
          </h4>
          {conflicts.length === 0 ? (
            <p className="text-xs text-[#6B7280] py-4">
              No knowledge conflicts detected.
            </p>
          ) : (
            <div className="space-y-2.5">
              {conflicts.map((c) => (
                <div
                  key={c.id}
                  className="p-3.5 rounded-xl border border-amber-200 bg-amber-50/50 text-xs"
                >
                  <p className="font-semibold text-[#111827]">
                    {c.description}
                  </p>
                  <p className="text-[#D97706] font-medium mt-1">
                    Status: {c.status}
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
