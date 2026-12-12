import { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  GitPullRequest,
  Loader2,
  Play,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
  Wrench,
  XCircle,
} from "lucide-react";
import { investigationsAPI, issuesAPI } from "../services/api";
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

  const [invDetail, setInvDetail] = useState(null);
  const [invBusy, setInvBusy] = useState(false);

  const canAuthorizeFix =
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

  const loadInvestigationForIssue = async (issueId) => {
    if (!issueId) {
      setInvDetail(null);
      return;
    }
    try {
      const listRes = await investigationsAPI.listForIssue(issueId);
      if (listRes.data.length > 0) {
        const detailRes = await investigationsAPI.getDetail(listRes.data[0].id);
        setInvDetail(detailRes.data);
      } else {
        setInvDetail(null);
      }
    } catch {
      setInvDetail(null);
    }
  };

  useEffect(() => {
    loadInvestigationForIssue(selected?.id);
  }, [selected?.id]);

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

  const runInvAction = async (fn) => {
    if (invBusy) return;
    setInvBusy(true);
    setError("");
    try {
      await fn();
      if (selected?.id) {
        await loadInvestigationForIssue(selected.id);
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Investigation action failed");
    } finally {
      setInvBusy(false);
    }
  };

  const inv = invDetail?.investigation;
  const evidence = invDetail?.evidence || [];
  const proposals = invDetail?.fix_proposals || [];
  const testExecs = invDetail?.test_executions || [];
  const latestProposal =
    proposals.length > 0 ? proposals[proposals.length - 1] : null;
  const latestTest =
    testExecs.length > 0 ? testExecs[testExecs.length - 1] : null;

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
        <div className="bg-white border rounded-xl overflow-hidden">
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

        <div className="lg:col-span-2 bg-white border rounded-xl p-6 space-y-6">
          {selected ? (
            <>
              <div className="space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <span className="text-xs uppercase text-blue-600 font-semibold">
                      {selected.issue_type}
                    </span>
                    <h4 className="text-xl font-bold text-slate-900 mt-1">
                      {selected.title}
                    </h4>
                  </div>

                  <button
                    disabled={invBusy}
                    onClick={() =>
                      runInvAction(async () => {
                        const res = await investigationsAPI.start(selected.id);
                        setInvDetail(res.data);
                      })
                    }
                    className="bg-slate-900 text-white px-3.5 py-2 rounded-lg text-xs font-medium flex items-center gap-1.5 hover:bg-slate-800 disabled:opacity-50 cursor-pointer"
                  >
                    {invBusy ? (
                      <Loader2 size={14} className="animate-spin" />
                    ) : (
                      <Search size={14} />
                    )}
                    Investigate Bug
                  </button>
                </div>

                <p className="text-sm text-slate-600 whitespace-pre-wrap">
                  {selected.description}
                </p>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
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
                </div>

                <div className="pt-2 border-t flex items-center gap-4">
                  <p className="text-xs text-slate-500">
                    Status:{" "}
                    <span className="font-semibold">{selected.status}</span>
                  </p>
                  {canAuthorizeFix && (
                    <select
                      value={selected.status}
                      onChange={(e) =>
                        handleStatusChange(selected.id, e.target.value)
                      }
                      className="border rounded-lg px-3 py-1.5 text-xs"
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

              {inv && (
                <div className="border-t pt-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <h5 className="font-semibold text-slate-900">
                      Autonomous Investigation ({inv.status})
                    </h5>
                    {inv.confidence != null && (
                      <span className="text-xs px-2 py-0.5 rounded bg-blue-50 text-blue-700 font-medium">
                        Confidence: {Math.round(inv.confidence * 100)}%
                      </span>
                    )}
                  </div>

                  {inv.root_cause && (
                    <div className="p-3.5 rounded-lg bg-slate-50 border text-xs space-y-1">
                      <p className="font-semibold text-slate-800">
                        {inv.is_root_cause_confirmed
                          ? "Confirmed Root Cause"
                          : "Suspected Cause (Needs Evidence)"}
                      </p>
                      <p className="text-slate-700">{inv.root_cause}</p>
                    </div>
                  )}

                  {evidence.length > 0 && (
                    <div className="space-y-2">
                      <p className="text-xs font-semibold text-slate-700">
                        Evidence Collected ({evidence.length} tools)
                      </p>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                        {evidence.map((ev) => (
                          <div
                            key={ev.id}
                            className="p-2.5 rounded-lg border bg-white text-xs"
                          >
                            <p className="font-semibold text-slate-800">
                              {ev.tool_name} ({ev.evidence_type})
                            </p>
                            <p className="text-slate-600 mt-0.5">{ev.summary}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  <div className="flex flex-wrap gap-2">
                    <button
                      disabled={invBusy}
                      onClick={() =>
                        runInvAction(() =>
                          investigationsAPI.proposeFix(inv.id)
                        )
                      }
                      className="bg-blue-600 text-white px-3 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1.5 hover:bg-blue-700 disabled:opacity-50 cursor-pointer"
                    >
                      <Wrench size={13} />
                      Propose Fix
                    </button>

                    <button
                      disabled={invBusy}
                      onClick={() =>
                        runInvAction(() =>
                          investigationsAPI.runTests(
                            inv.id,
                            latestProposal?.approval_status === "approved"
                              ? latestProposal.id
                              : null
                          )
                        )
                      }
                      className="bg-slate-100 text-slate-800 px-3 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1.5 hover:bg-slate-200 disabled:opacity-50 cursor-pointer"
                    >
                      <Play size={13} />
                      Run Sandbox Tests
                    </button>
                  </div>

                  {latestProposal && (
                    <div className="p-4 rounded-xl border bg-slate-50 space-y-2 text-xs">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-slate-900">
                          Fix Proposal #{latestProposal.attempt_number} —{" "}
                          {latestProposal.target_file}
                        </span>
                        <span className="uppercase font-semibold px-2 py-0.5 rounded bg-white border">
                          {latestProposal.approval_status}
                        </span>
                      </div>
                      <p className="text-slate-700">{latestProposal.explanation}</p>
                      <p className="text-slate-500">
                        Rollback: {latestProposal.rollback_plan}
                      </p>

                      {canAuthorizeFix &&
                        latestProposal.approval_status === "pending" && (
                          <div className="flex gap-2 pt-2">
                            <button
                              disabled={invBusy}
                              onClick={() =>
                                runInvAction(() =>
                                  investigationsAPI.approveFix(
                                    inv.id,
                                    latestProposal.id,
                                    "approved"
                                  )
                                )
                              }
                              className="bg-emerald-600 text-white px-3 py-1.5 rounded-lg font-medium flex items-center gap-1 cursor-pointer"
                            >
                              <ShieldCheck size={14} />
                              Approve Fix
                            </button>
                            <button
                              disabled={invBusy}
                              onClick={() =>
                                runInvAction(() =>
                                  investigationsAPI.approveFix(
                                    inv.id,
                                    latestProposal.id,
                                    "rejected"
                                  )
                                )
                              }
                              className="bg-red-600 text-white px-3 py-1.5 rounded-lg font-medium cursor-pointer"
                            >
                              Reject
                            </button>
                          </div>
                        )}
                    </div>
                  )}

                  {latestTest && (
                    <div className="p-3.5 rounded-xl border text-xs space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold flex items-center gap-1.5">
                          {latestTest.passed ? (
                            <CheckCircle2 size={15} className="text-emerald-600" />
                          ) : (
                            <XCircle size={15} className="text-red-600" />
                          )}
                          Sandbox Test Run (Exit {latestTest.exit_code})
                        </span>
                        <span className="text-slate-500">
                          {latestTest.duration_ms}ms
                        </span>
                      </div>

                      {!latestTest.passed && (
                        <div className="flex gap-2">
                          <button
                            disabled={invBusy}
                            onClick={() =>
                              runInvAction(() => investigationsAPI.retry(inv.id))
                            }
                            className="bg-amber-600 text-white px-3 py-1.5 rounded-lg font-medium cursor-pointer"
                          >
                            Retry Recovery
                          </button>
                          <button
                            disabled={invBusy}
                            onClick={() =>
                              runInvAction(() =>
                                investigationsAPI.escalate(
                                  inv.id,
                                  "Escalated from UI after failed test run.",
                                  "Engineer review required."
                                )
                              )
                            }
                            className="bg-red-600 text-white px-3 py-1.5 rounded-lg font-medium cursor-pointer"
                          >
                            Escalate
                          </button>
                        </div>
                      )}
                    </div>
                  )}

                  {inv.pr_details && (
                    <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-xs space-y-1">
                      <p className="font-semibold text-emerald-900 flex items-center gap-1.5">
                        <GitPullRequest size={14} />
                        PR Prepared ({inv.pr_details.branch_name})
                      </p>
                      <p className="text-emerald-800">{inv.pr_details.note}</p>
                    </div>
                  )}

                  {inv.escalation_report && (
                    <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-xs space-y-1">
                      <p className="font-semibold text-amber-900 flex items-center gap-1.5">
                        <AlertTriangle size={14} />
                        Escalation Report
                      </p>
                      <p className="text-amber-800">
                        {inv.escalation_report.escalation_reason}
                      </p>
                    </div>
                  )}
                </div>
              )}
            </>
          ) : (
            <p className="text-sm text-slate-500">
              Select an issue to view details and run autonomous investigation.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
