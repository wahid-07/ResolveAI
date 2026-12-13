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
  Sparkles,
  Wrench,
  XCircle,
} from "lucide-react";
import { investigationsAPI, issuesAPI, usersAPI } from "../services/api";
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

function getStatusBadge(status) {
  switch (status) {
    case "resolved":
    case "closed":
      return "bg-emerald-50 text-[#16A34A] border-emerald-200";
    case "open":
    case "waiting_for_information":
      return "bg-amber-50 text-[#D97706] border-amber-200";
    case "escalated":
      return "bg-red-50 text-[#DC2626] border-red-200";
    default:
      return "bg-[#EEF0FF] text-[#4F46E5] border-indigo-200";
  }
}

function getPriorityBadge(priority) {
  switch (priority) {
    case "critical":
    case "high":
      return "bg-red-50 text-[#DC2626] border-red-200";
    case "medium":
      return "bg-amber-50 text-[#D97706] border-amber-200";
    default:
      return "bg-slate-100 text-[#6B7280] border-[#E5E7EB]";
  }
}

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
  const [developers, setDevelopers] = useState([]);

  const isAdmin = user?.role === "admin";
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

  useEffect(() => {
    if (!isAdmin) return;
    usersAPI
      .list()
      .then((res) => {
        setDevelopers(
          (res.data || []).filter(
            (u) => (u.role || "").toLowerCase() === "developer"
          )
        );
      })
      .catch(() => setDevelopers([]));
  }, [isAdmin]);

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

  const handleAssignDeveloper = async (issueId, developerId) => {
    setError("");
    try {
      const res = await issuesAPI.update(issueId, {
        assigned_to: developerId || null,
      });
      setSelected(res.data);
      setIssues((prev) =>
        prev.map((item) => (item.id === issueId ? res.data : item))
      );
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to assign developer");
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
            className="bg-white border border-[#E5E7EB] rounded-xl px-3.5 py-2 text-sm text-[#111827] focus:outline-none focus:ring-2 focus:ring-[#4F46E5]/25 focus:border-[#4F46E5]"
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
            className="saas-btn-secondary py-2 px-3.5"
          >
            <RefreshCw size={15} />
            Refresh
          </button>
        </div>

        <button
          onClick={() => setShowForm((v) => !v)}
          className="saas-btn-primary"
        >
          <Plus size={16} />
          {showForm ? "Cancel" : "Create Issue"}
        </button>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-[#DC2626] text-sm">
          {error}
        </div>
      )}

      {showForm && (
        <form
          onSubmit={handleCreate}
          className="saas-card p-6 space-y-4"
        >
          <h3 className="text-lg font-semibold text-[#111827]">
            Report New Issue
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-[#111827] mb-1">
                Title
              </label>
              <input
                required
                minLength={3}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Collection dashboard showing incorrect numbers"
                className="saas-input"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-[#111827] mb-1">
                Type
              </label>
              <select
                value={issueType}
                onChange={(e) => setIssueType(e.target.value)}
                className="saas-input"
              >
                {ISSUE_TYPES.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-[#111827] mb-1">
                Priority
              </label>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value)}
                className="saas-input"
              >
                {PRIORITIES.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </div>

            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-[#111827] mb-1">
                Description
              </label>
              <textarea
                required
                minLength={5}
                rows={3}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Describe the problem in detail..."
                className="saas-input"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-[#111827] mb-1">
                Expected Behavior (optional)
              </label>
              <input
                value={expectedBehavior}
                onChange={(e) => setExpectedBehavior(e.target.value)}
                placeholder="Expected collection total: 10,000"
                className="saas-input"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-[#111827] mb-1">
                Actual Behavior (optional)
              </label>
              <input
                value={actualBehavior}
                onChange={(e) => setActualBehavior(e.target.value)}
                placeholder="Displayed total: 12,000"
                className="saas-input"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="saas-btn-primary px-5"
          >
            {submitting ? "Submitting..." : "Submit Issue"}
          </button>
        </form>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="saas-card overflow-hidden">
          <div className="p-4 border-b border-[#E5E7EB] font-semibold text-[#111827] flex items-center justify-between">
            <span>Issues ({issues.length})</span>
          </div>
          {loading ? (
            <div className="p-6 text-[#6B7280] text-sm">Loading issues...</div>
          ) : issues.length === 0 ? (
            <div className="p-6 text-[#6B7280] text-sm">
              No issues found. Click &quot;Create Issue&quot; to report one.
            </div>
          ) : (
            <div className="divide-y divide-[#E5E7EB]">
              {issues.map((issue) => (
                <button
                  key={issue.id}
                  onClick={() => setSelected(issue)}
                  className={`w-full text-left p-4 hover:bg-[#F5F6FC] flex items-center justify-between gap-3 transition-colors cursor-pointer ${
                    selected?.id === issue.id
                      ? "bg-[#EEF0FF]/70 border-l-4 border-l-[#4F46E5]"
                      : ""
                  }`}
                >
                  <div className="min-w-0">
                    <p className="font-medium text-[#111827] truncate">
                      {issue.title}
                    </p>
                    <div className="flex items-center gap-2 mt-1.5">
                      <span className="text-[11px] font-medium text-[#6B7280]">
                        {issue.issue_type}
                      </span>
                      <span
                        className={`px-2 py-0.5 text-[10px] font-semibold uppercase rounded-full border ${getPriorityBadge(
                          issue.priority
                        )}`}
                      >
                        {issue.priority}
                      </span>
                    </div>
                  </div>
                  <span
                    className={`px-2.5 py-1 text-xs font-medium rounded-full border shrink-0 ${getStatusBadge(
                      issue.status
                    )}`}
                  >
                    {issue.status}
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-2 saas-card p-6 space-y-6">
          {selected ? (
            <>
              <div className="space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs uppercase px-2.5 py-0.5 rounded-full bg-[#EEF0FF] text-[#4F46E5] border border-indigo-200 font-semibold">
                        {selected.issue_type}
                      </span>
                      <span
                        className={`text-xs uppercase px-2.5 py-0.5 rounded-full border font-semibold ${getPriorityBadge(
                          selected.priority
                        )}`}
                      >
                        {selected.priority}
                      </span>
                    </div>
                    <h4 className="text-xl font-bold text-[#111827] mt-2">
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
                    className="bg-[#111827] text-white px-4 py-2 rounded-xl text-xs font-medium flex items-center gap-1.5 hover:bg-slate-800 disabled:opacity-50 transition-colors cursor-pointer"
                  >
                    {invBusy ? (
                      <Loader2 size={14} className="animate-spin" />
                    ) : (
                      <Search size={14} />
                    )}
                    Investigate Bug
                  </button>
                </div>

                <p className="text-sm text-[#6B7280] whitespace-pre-wrap leading-relaxed">
                  {selected.description}
                </p>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {selected.expected_behavior && (
                    <div className="text-xs bg-emerald-50/60 border border-emerald-200/80 p-3.5 rounded-xl">
                      <span className="font-semibold text-[#16A34A]">
                        Expected:{" "}
                      </span>
                      <span className="text-[#111827]">
                        {selected.expected_behavior}
                      </span>
                    </div>
                  )}
                  {selected.actual_behavior && (
                    <div className="text-xs bg-red-50/60 border border-red-200/80 p-3.5 rounded-xl">
                      <span className="font-semibold text-[#DC2626]">
                        Actual:{" "}
                      </span>
                      <span className="text-[#111827]">
                        {selected.actual_behavior}
                      </span>
                    </div>
                  )}
                </div>

                <div className="pt-2 border-t border-[#E5E7EB] flex flex-wrap items-center gap-4">
                  <p className="text-xs text-[#6B7280]">
                    Status:{" "}
                    <span
                      className={`ml-1 px-2.5 py-0.5 rounded-full border font-semibold ${getStatusBadge(
                        selected.status
                      )}`}
                    >
                      {selected.status}
                    </span>
                  </p>
                  {canAuthorizeFix && (
                    <select
                      value={selected.status}
                      onChange={(e) =>
                        handleStatusChange(selected.id, e.target.value)
                      }
                      className="bg-white border border-[#E5E7EB] rounded-xl px-3 py-1.5 text-xs text-[#111827] focus:outline-none focus:ring-2 focus:ring-[#4F46E5]/25 focus:border-[#4F46E5]"
                    >
                      {STATUSES.map((s) => (
                        <option key={s} value={s}>
                          {s}
                        </option>
                      ))}
                    </select>
                  )}
                </div>

                {isAdmin && (
                  <div className="flex flex-wrap items-center gap-3 text-xs">
                    <span className="text-[#6B7280] font-medium">
                      Assigned Developer:
                    </span>
                    <select
                      aria-label="Assign Developer"
                      value={selected.assigned_to || ""}
                      onChange={(e) =>
                        handleAssignDeveloper(selected.id, e.target.value)
                      }
                      className="bg-white border border-[#E5E7EB] rounded-xl px-3 py-1.5 text-xs text-[#111827] focus:outline-none focus:ring-2 focus:ring-[#4F46E5]/25 focus:border-[#4F46E5]"
                    >
                      <option value="">Unassigned</option>
                      {developers.map((dev) => (
                        <option key={dev.id} value={dev.id}>
                          {dev.name} ({dev.email})
                        </option>
                      ))}
                    </select>
                  </div>
                )}
              </div>

              {inv && (
                <div className="saas-ai-card p-5 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h5 className="font-semibold text-[#111827] flex items-center gap-2">
                      <Sparkles size={16} className="text-[#4F46E5]" />
                      Autonomous Investigation ({inv.status})
                    </h5>
                    {inv.confidence != null && (
                      <span className="text-xs px-2.5 py-1 rounded-full bg-white border border-indigo-200 text-[#4F46E5] font-semibold">
                        Confidence: {Math.round(inv.confidence * 100)}%
                      </span>
                    )}
                  </div>

                  {inv.root_cause && (
                    <div className="p-4 rounded-xl bg-white border border-indigo-200/80 text-xs space-y-1.5">
                      <p className="font-semibold text-[#4F46E5]">
                        {inv.is_root_cause_confirmed
                          ? "Confirmed Root Cause"
                          : "Suspected Cause (Needs Evidence)"}
                      </p>
                      <p className="text-[#111827] leading-relaxed">
                        {inv.root_cause}
                      </p>
                    </div>
                  )}

                  {evidence.length > 0 && (
                    <div className="space-y-2">
                      <p className="text-xs font-semibold text-[#111827]">
                        Evidence Collected ({evidence.length} tools)
                      </p>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                        {evidence.map((ev) => (
                          <div
                            key={ev.id}
                            className="p-3 rounded-xl border border-indigo-100 bg-white text-xs hover:border-indigo-200 hover:shadow-xs transition-all"
                          >
                            <p className="font-semibold text-[#4F46E5]">
                              {ev.tool_name}{" "}
                              <span className="text-[#6B7280] font-normal">
                                ({ev.evidence_type})
                              </span>
                            </p>
                            <p className="text-[#111827] mt-1">{ev.summary}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  <div className="flex flex-wrap gap-2.5">
                    <button
                      disabled={invBusy}
                      onClick={() =>
                        runInvAction(() =>
                          investigationsAPI.proposeFix(inv.id)
                        )
                      }
                      className="saas-btn-primary px-3.5 py-2 text-xs"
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
                      className="saas-btn-secondary px-3.5 py-2 text-xs"
                    >
                      <Play size={13} />
                      Run Sandbox Tests
                    </button>
                  </div>

                  {latestProposal && (
                    <div className="p-4 rounded-xl border border-[#E5E7EB] bg-white space-y-2.5 text-xs">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-[#111827]">
                          Fix Proposal #{latestProposal.attempt_number} —{" "}
                          <code className="text-[#4F46E5]">
                            {latestProposal.target_file}
                          </code>
                        </span>
                        <span
                          className={`uppercase font-semibold px-2.5 py-0.5 rounded-full border ${
                            latestProposal.approval_status === "approved"
                              ? "bg-emerald-50 text-[#16A34A] border-emerald-200"
                              : latestProposal.approval_status === "rejected"
                              ? "bg-red-50 text-[#DC2626] border-red-200"
                              : "bg-amber-50 text-[#D97706] border-amber-200"
                          }`}
                        >
                          {latestProposal.approval_status}
                        </span>
                      </div>
                      <p className="text-[#111827] leading-relaxed">
                        {latestProposal.explanation}
                      </p>
                      <p className="text-[#6B7280]">
                        Rollback: {latestProposal.rollback_plan}
                      </p>

                      {canAuthorizeFix &&
                        latestProposal.approval_status === "pending" && (
                          <div className="flex gap-2.5 pt-2">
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
                              className="bg-[#16A34A] hover:bg-emerald-700 text-white px-3.5 py-2 rounded-xl font-medium flex items-center gap-1.5 transition-colors cursor-pointer"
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
                              className="bg-[#DC2626] hover:bg-red-700 text-white px-3.5 py-2 rounded-xl font-medium transition-colors cursor-pointer"
                            >
                              Reject
                            </button>
                          </div>
                        )}
                    </div>
                  )}

                  {latestTest && (
                    <div
                      className={`p-4 rounded-xl border text-xs space-y-2.5 bg-white ${
                        latestTest.passed
                          ? "border-emerald-200"
                          : "border-red-200"
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-semibold flex items-center gap-1.5 text-[#111827]">
                          {latestTest.passed ? (
                            <CheckCircle2
                              size={15}
                              className="text-[#16A34A]"
                            />
                          ) : (
                            <XCircle size={15} className="text-[#DC2626]" />
                          )}
                          Sandbox Test Run (Exit {latestTest.exit_code})
                        </span>
                        <span className="text-[#6B7280] font-medium">
                          {latestTest.duration_ms}ms
                        </span>
                      </div>

                      {!latestTest.passed && (
                        <div className="flex gap-2.5">
                          <button
                            disabled={invBusy}
                            onClick={() =>
                              runInvAction(() => investigationsAPI.retry(inv.id))
                            }
                            className="bg-[#D97706] hover:bg-amber-700 text-white px-3.5 py-2 rounded-xl font-medium transition-colors cursor-pointer"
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
                            className="bg-[#DC2626] hover:bg-red-700 text-white px-3.5 py-2 rounded-xl font-medium transition-colors cursor-pointer"
                          >
                            Escalate
                          </button>
                        </div>
                      )}
                    </div>
                  )}

                  {inv.pr_details && (
                    <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-xs space-y-1">
                      <p className="font-semibold text-[#16A34A] flex items-center gap-1.5">
                        <GitPullRequest size={14} />
                        PR Prepared ({inv.pr_details.branch_name})
                      </p>
                      <p className="text-emerald-900">{inv.pr_details.note}</p>
                    </div>
                  )}

                  {inv.escalation_report && (
                    <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-xs space-y-1">
                      <p className="font-semibold text-[#D97706] flex items-center gap-1.5">
                        <AlertTriangle size={14} />
                        Escalation Report
                      </p>
                      <p className="text-amber-900">
                        {inv.escalation_report.escalation_reason}
                      </p>
                    </div>
                  )}
                </div>
              )}
            </>
          ) : (
            <div className="py-12 text-center">
              <p className="text-[#6B7280] text-sm">
                Select an issue to inspect details and run autonomous
                investigation.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
