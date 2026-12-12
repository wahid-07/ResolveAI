import { useEffect, useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  Database,
  Loader2,
  Plus,
  Search,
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
      setError(err.response?.data?.detail || "Failed to ingest knowledge source");
    } finally {
      setBusy(false);
    }
  };

  const handleAsk = async (e) => {
    e.preventDefault();
    if (!query.trim() || searching) return;
    setSearching(true);
    setError("");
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
    try {
      await knowledgeAPI.submitFeedback({
        feedback_type: "rag_feedback",
        original_decision: ragResult.rag_answer.answer.slice(0, 300),
        human_correction: "Flagged by user for knowledge review",
        explanation: `Query: ${query}`,
      });
      alert("Feedback recorded for human review.");
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to submit feedback");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">
            Knowledge & Continuous Learning (RAG)
          </h3>
          <p className="text-xs text-slate-500">
            Ingest historical bugs, PRDs, and business rules for grounded AI retrieval.
          </p>
        </div>
        <button
          onClick={() => setShowNew((v) => !v)}
          className="bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 cursor-pointer"
        >
          <Plus size={16} />
          {showNew ? "Cancel" : "Add & Index Knowledge"}
        </button>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      {showNew && (
        <form
          onSubmit={handleCreateAndIngest}
          className="bg-white border rounded-xl p-5 space-y-4"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <input
              required
              minLength={3}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Source Title (e.g. Collection Dashboard Cancelled Filter Bug)"
              className="border rounded-lg px-3 py-2 text-sm"
            />
            <select
              value={sourceType}
              onChange={(e) => setSourceType(e.target.value)}
              className="border rounded-lg px-3 py-2 text-sm"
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
            className="w-full border rounded-lg px-3 py-2 text-sm"
          />
          <button
            type="submit"
            disabled={busy}
            className="bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium cursor-pointer"
          >
            {busy ? "Chunking & Embedding..." : "Save & Ingest"}
          </button>
        </form>
      )}

      {/* Grounded RAG Search */}
      <div className="bg-white border rounded-xl p-5 space-y-4">
        <form onSubmit={handleAsk} className="flex gap-3">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Ask historical knowledge (e.g. Why did collection dashboard show wrong numbers?)"
            className="flex-1 border rounded-lg px-3 py-2 text-sm"
          />
          <button
            type="submit"
            disabled={!query.trim() || searching}
            className="bg-slate-900 text-white px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 cursor-pointer disabled:opacity-50"
          >
            {searching ? <Loader2 size={15} className="animate-spin" /> : <Search size={15} />}
            Ask RAG
          </button>
        </form>

        {ragResult && (
          <div className="p-4 rounded-xl bg-slate-50 border space-y-3 text-xs">
            <div className="flex justify-between items-start">
              <p className="font-semibold text-slate-900 text-sm">Grounded Answer</p>
              <button
                onClick={handleFlagFeedback}
                className="text-slate-600 hover:text-red-600 flex items-center gap-1 cursor-pointer"
              >
                <ThumbsDown size={13} /> Flag Incorrect
              </button>
            </div>
            <p className="text-slate-800 whitespace-pre-wrap">
              {ragResult.rag_answer.answer}
            </p>
            {ragResult.rag_answer.retrieved_sources?.length > 0 && (
              <p className="text-slate-600">
                <span className="font-semibold">Sources: </span>
                {ragResult.rag_answer.retrieved_sources.join(", ")}
              </p>
            )}
            {ragResult.rag_answer.conflicting_information?.length > 0 && (
              <div className="p-2.5 rounded bg-amber-50 border border-amber-200 text-amber-900">
                <span className="font-semibold">Conflicts Detected: </span>
                {ragResult.rag_answer.conflicting_information.join(" · ")}
              </div>
            )}
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border rounded-xl p-5 space-y-3">
          <h4 className="font-semibold text-sm flex items-center gap-2">
            <Database size={16} className="text-blue-600" />
            Knowledge Sources ({sources.length})
          </h4>
          {sources.length === 0 ? (
            <p className="text-xs text-slate-500">No knowledge sources yet.</p>
          ) : (
            <div className="space-y-2">
              {sources.map((s) => (
                <div key={s.id} className="p-3 rounded-lg border text-xs flex justify-between">
                  <div>
                    <p className="font-semibold text-slate-900">{s.title}</p>
                    <p className="text-slate-500">
                      {s.source_type} · v{s.version} · {s.validity_status}
                    </p>
                  </div>
                  <span className="px-2 py-0.5 h-fit rounded bg-slate-100 uppercase font-medium">
                    {s.ingestion_status}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="bg-white border rounded-xl p-5 space-y-3">
          <h4 className="font-semibold text-sm flex items-center gap-2">
            <AlertTriangle size={16} className="text-amber-600" />
            Knowledge Conflicts ({conflicts.length})
          </h4>
          {conflicts.length === 0 ? (
            <p className="text-xs text-slate-500">No knowledge conflicts detected.</p>
          ) : (
            <div className="space-y-2">
              {conflicts.map((c) => (
                <div key={c.id} className="p-3 rounded-lg border bg-amber-50/40 text-xs">
                  <p className="font-semibold text-slate-900">{c.description}</p>
                  <p className="text-slate-600 mt-1">Status: {c.status}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
