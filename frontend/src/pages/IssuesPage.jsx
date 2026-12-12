import { useEffect, useState } from "react";
import { Plus, RefreshCw } from "lucide-react";
import { issuesAPI } from "../services/api";
import { useAuth } from "../context/AuthContext";

const ISSUE_TYPES = [
  "unclassified",
  "bug",
  "feature",
  "enhancement",
  "configuration",
  "duplicate",
];

const PRIORITIES = ["low", "medium", "high", "critical"];

const STATUSES = [
  "open",
  "investigating",
  "waiting_for_information",
  "in_progress",
  "resolved",
  "closed",
  "escalated",
];

export default function IssuesPage() {
  const { user } = useAuth();
  const [issues, setIssues] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [showForm, setShowForm] = useState(false);

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [issueType, setIssueType] = useState("bug");
  const [priority, setPriority] = useState("medium");
  const [expectedBehavior, setExpectedBehavior] = useState("");
  const [actualBehavior, setActualBehavior] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const canUpdateStatus =
    user?.role === "admin" || user?.role === "developer";

  const fetchIssues = async () => {
    setLoading(true);
    setError("");
    try {
      const params = statusFilter ? { status: statusFilter } : {};
      const res = await issuesAPI.list(params);
      setIssues(res.data.items);
      if (res.data.items.length > 0 && !selected) {
        setSelected(res.data.items[0]);
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load issues");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchIssues();
  }, [statusFilter]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      const res = await issuesAPI.create({
        title,
        description,
        issue_type: issueType,
        priority,
        expected_behavior: expectedBehavior || null,
        actual_behavior: actualBehavior || null,
      });
      setTitle("");
      setDescription("");
      setExpectedBehavior("");
      setActualBehavior("");
      setShowForm(false);
      setSelected(res.data);
      await fetchIssues();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to create issue");
    } finally {
      setSubmitting(false);
    }
  };

  const handleStatusChange = async (issueId, newStatus) => {
    try {
      const res = await issuesAPI.update(issueId, { status: newStatus });
      setSelected(res.data);
      setIssues((prev) =>
        prev.map((item) => (item.id === issueId ? res.data : item))
      );
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to update status");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="bg-white border rounded-lg px-3 py-2 text-sm"
          >
            <option value="">All Statuses</option>
            {STATUSES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <button
            onClick={fetchIssues}
            className="bg-white border rounded-lg px-3 py-2 text-sm flex items-center gap-1.5 hover:bg-slate-50 cursor-pointer"
          >
            <RefreshCw size={15} />
            Refresh
          </button>
        </div>

        <button
          onClick={() => setShowForm((v) => !v)}
          className="bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 hover:bg-blue-700 cursor-pointer"
        >
          <Plus size={16} />
          {showForm ? "Cancel" : "Create Issue"}
        </button>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      {showForm && (
        <form
          onSubmit={handleCreate}
          className="bg-white border rounded-xl p-6 space-y-4"
        >
          <h3 className="text-lg font-semibold">Report New Issue</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="md:col-span-2">
              <label className="block text-sm font-medium mb-1">Title</label>
              <input
                required
                minLength={3}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Collection dashboard showing incorrect numbers"
                className="w-full border rounded-lg px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">Type</label>
              <select
                value={issueType}
                onChange={(e) => setIssueType(e.target.value)}
                className="w-full border rounded-lg px-3 py-2 text-sm"
              >
                {ISSUE_TYPES.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">Priority</label>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value)}
                className="w-full border rounded-lg px-3 py-2 text-sm"
              >
                {PRIORITIES.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </div>

            <div className="md:col-span-2">
              <label className="block text-sm font-medium mb-1">
                Description
              </label>
              <textarea
                required
                minLength={5}
                rows={3}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Describe the problem in detail..."
                className="w-full border rounded-lg px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">
                Expected Behavior (optional)
              </label>
              <input
                value={expectedBehavior}
                onChange={(e) => setExpectedBehavior(e.target.value)}
                placeholder="Expected collection total: 10,000"
                className="w-full border rounded-lg px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">
                Actual Behavior (optional)
              </label>
              <input
                value={actualBehavior}
                onChange={(e) => setActualBehavior(e.target.value)}
                placeholder="Displayed total: 12,000"
                className="w-full border rounded-lg px-3 py-2 text-sm"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="bg-blue-600 text-white px-5 py-2 rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50 cursor-pointer"
          >
            {submitting ? "Submitting..." : "Submit Issue"}
          </button>
        </form>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white border rounded-xl overflow-hidden">
          <div className="p-4 border-b font-semibold">
            Issues ({issues.length})
          </div>
          {loading ? (
            <div className="p-6 text-slate-500 text-sm">Loading issues...</div>
          ) : issues.length === 0 ? (
            <div className="p-6 text-slate-500 text-sm">
              No issues found. Click &quot;Create Issue&quot; to report one.
            </div>
          ) : (
            <div className="divide-y">
              {issues.map((issue) => (
                <button
                  key={issue.id}
                  onClick={() => setSelected(issue)}
                  className={`w-full text-left p-4 hover:bg-slate-50 flex items-center justify-between cursor-pointer ${
                    selected?.id === issue.id ? "bg-blue-50/50" : ""
                  }`}
                >
                  <div>
                    <p className="font-medium text-slate-900">{issue.title}</p>
                    <p className="text-xs text-slate-500 mt-1">
                      {issue.issue_type} · priority: {issue.priority}
                    </p>
                  </div>
                  <span className="px-2.5 py-1 text-xs rounded-full bg-slate-100 text-slate-700">
                    {issue.status}
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="bg-white border rounded-xl p-5">
          {selected ? (
            <div className="space-y-4">
              <div>
                <span className="text-xs uppercase text-blue-600 font-semibold">
                  {selected.issue_type}
                </span>
                <h4 className="text-lg font-bold text-slate-900 mt-1">
                  {selected.title}
                </h4>
              </div>
              <p className="text-sm text-slate-600 whitespace-pre-wrap">
                {selected.description}
              </p>

              {selected.expected_behavior && (
                <div className="text-xs bg-slate-50 p-3 rounded-lg">
                  <span className="font-semibold">Expected: </span>
                  {selected.expected_behavior}
                </div>
              )}

              {selected.actual_behavior && (
                <div className="text-xs bg-slate-50 p-3 rounded-lg">
                  <span className="font-semibold">Actual: </span>
                  {selected.actual_behavior}
                </div>
              )}

              <div className="pt-2 border-t">
                <p className="text-xs text-slate-500 mb-1">
                  Status: <span className="font-semibold">{selected.status}</span>
                </p>
                {canUpdateStatus && (
                  <select
                    value={selected.status}
                    onChange={(e) =>
                      handleStatusChange(selected.id, e.target.value)
                    }
                    className="w-full border rounded-lg px-3 py-2 text-sm mt-1"
                  >
                    {STATUSES.map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                )}
              </div>
            </div>
          ) : (
            <p className="text-sm text-slate-500">
              Select an issue to view details.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
