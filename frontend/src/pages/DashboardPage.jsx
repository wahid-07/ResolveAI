import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  BarChart3,
  Bug,
  CheckCircle2,
  Layers,
  MessageSquare,
  Sparkles,
} from "lucide-react";
import { issuesAPI } from "../services/api";
import { useAuth } from "../context/AuthContext";

function statusBadgeClass(status) {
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

export default function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [issues, setIssues] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    issuesAPI
      .list({ limit: 50 })
      .then((res) => {
        setIssues(res.data.items);
        setTotal(res.data.total);
      })
      .catch(() => {
        setIssues([]);
        setTotal(0);
      })
      .finally(() => setLoading(false));
  }, []);

  const openCount = issues.filter(
    (i) =>
      i.status === "open" ||
      i.status === "investigating" ||
      i.status === "in_progress"
  ).length;
  const resolvedCount = issues.filter(
    (i) => i.status === "resolved" || i.status === "closed"
  ).length;
  const otherCount = Math.max(0, issues.length - openCount - resolvedCount);
  const denominator = Math.max(1, issues.length);
  const resolvedPct = Math.round((resolvedCount / denominator) * 100);
  const openPct = Math.round((openCount / denominator) * 100);
  const otherPct = Math.max(0, 100 - resolvedPct - openPct);

  const stats = [
    {
      title: "Total Issues",
      value: loading ? "..." : String(total),
      subtitle: "Tracked across workspace",
      icon: Layers,
      iconBg: "bg-[#EEF0FF] text-[#4F46E5] ring-4 ring-indigo-50",
      topBar: "from-[#4F46E5] to-[#7C3AED]",
      cardTint: "bg-gradient-to-br from-white via-white to-[#EEF0FF]/45",
    },
    {
      title: "Active / Open",
      value: loading ? "..." : String(openCount),
      subtitle: "Open, investigating & in progress",
      icon: Activity,
      iconBg: "bg-amber-50 text-[#D97706] ring-4 ring-amber-50/70",
      topBar: "from-amber-400 to-orange-500",
      cardTint: "bg-gradient-to-br from-white via-white to-amber-50/45",
    },
    {
      title: "Resolved / Closed",
      value: loading ? "..." : String(resolvedCount),
      subtitle: "Verified and completed",
      icon: CheckCircle2,
      iconBg: "bg-emerald-50 text-[#16A34A] ring-4 ring-emerald-50/70",
      topBar: "from-emerald-400 to-teal-500",
      cardTint: "bg-gradient-to-br from-white via-white to-emerald-50/45",
    },
  ];

  return (
    <div className="space-y-6">
      {/* Statistic Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <div
              key={stat.title}
              className={`saas-card-hover p-6 relative overflow-hidden ${stat.cardTint}`}
            >
              <div
                className={`absolute top-0 left-0 right-0 h-1 bg-gradient-to-r ${stat.topBar}`}
              />
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-sm font-medium text-[#6B7280]">
                    {stat.title}
                  </p>
                  <h3 className="text-3xl font-bold mt-2 text-[#111827] tracking-tight">
                    {stat.value}
                  </h3>
                  <p className="text-xs text-[#6B7280] mt-1.5">
                    {stat.subtitle}
                  </p>
                </div>
                <div
                  className={`w-11 h-11 rounded-full flex items-center justify-center shrink-0 ${stat.iconBg}`}
                >
                  <Icon size={20} />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Hero AI Assistant Banner */}
      <div className="saas-ai-card p-6 sm:p-8 flex flex-col md:flex-row md:items-center justify-between gap-6 relative overflow-hidden">
        <div className="max-w-2xl">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/90 border border-indigo-200 text-xs font-semibold text-[#4F46E5] mb-3 shadow-2xs">
            <Sparkles size={14} />
            AI Product & Engineering Assistant
          </div>
          <h3 className="text-xl sm:text-2xl font-bold text-[#111827] tracking-tight">
            Welcome, {user?.name}
          </h3>
          <p className="text-[#6B7280] mt-2 text-sm sm:text-base leading-relaxed">
            Your autonomous AI product and engineering assistant. Report an issue
            or start a persistent conversation in the AI Workspace.
          </p>
        </div>

        <div className="flex flex-wrap gap-3 shrink-0">
          <button
            onClick={() => navigate("/workspace")}
            className="saas-btn-primary px-5 py-2.5"
          >
            <MessageSquare size={17} />
            Open AI Workspace
          </button>
          <button
            onClick={() => navigate("/issues")}
            className="saas-btn-secondary px-5 py-2.5"
          >
            View Issues
            <ArrowRight size={16} />
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Issues */}
        <div className="lg:col-span-2 saas-card p-6">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-[#EEF0FF] text-[#4F46E5] flex items-center justify-center">
                <Bug size={16} />
              </div>
              <h3 className="text-lg font-semibold text-[#111827]">
                Recent Issues
              </h3>
            </div>
            <button
              onClick={() => navigate("/issues")}
              className="text-xs font-semibold text-[#4F46E5] hover:text-[#7C3AED] transition-colors cursor-pointer"
            >
              View all →
            </button>
          </div>

          {loading ? (
            <div className="py-8 text-center text-[#6B7280] text-sm">
              Loading issues...
            </div>
          ) : issues.length === 0 ? (
            <div className="py-8 text-center bg-[#F5F6FC] rounded-xl border border-dashed border-[#E5E7EB]">
              <p className="text-[#6B7280] text-sm">
                No issues reported yet. Create your first issue from the Issues
                tab.
              </p>
            </div>
          ) : (
            <div className="divide-y divide-[#E5E7EB]">
              {issues.slice(0, 5).map((issue) => (
                <div
                  key={issue.id}
                  onClick={() => navigate("/issues")}
                  className="py-3.5 px-3 -mx-3 rounded-xl flex items-center justify-between gap-4 hover:bg-[#EEF0FF]/45 transition-colors cursor-pointer"
                >
                  <div className="min-w-0">
                    <p className="font-medium text-[#111827] truncate">
                      {issue.title}
                    </p>
                    <p className="text-xs text-[#6B7280] mt-0.5">
                      Type:{" "}
                      <span className="font-medium">{issue.issue_type}</span> ·
                      Priority:{" "}
                      <span className="font-medium">{issue.priority}</span>
                    </p>
                  </div>
                  <span
                    className={`px-2.5 py-1 text-xs rounded-full border font-medium shrink-0 ${statusBadgeClass(
                      issue.status
                    )}`}
                  >
                    {issue.status}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Resolution Distribution */}
        <div className="saas-card p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2.5 mb-4">
              <div className="w-8 h-8 rounded-lg bg-[#EEF0FF] text-[#7C3AED] flex items-center justify-center">
                <BarChart3 size={16} />
              </div>
              <div>
                <h3 className="text-base font-semibold text-[#111827]">
                  Workspace Health
                </h3>
                <p className="text-xs text-[#6B7280]">
                  Issue resolution distribution
                </p>
              </div>
            </div>

            {issues.length === 0 ? (
              <div className="py-6 text-center bg-[#F5F6FC] rounded-xl border border-dashed border-[#E5E7EB]">
                <p className="text-xs text-[#6B7280]">
                  Metrics will appear once issues are created.
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="w-full h-3 rounded-full bg-[#EEF0FF] overflow-hidden flex">
                  {resolvedPct > 0 && (
                    <div
                      className="h-full bg-[#16A34A] transition-all"
                      style={{ width: `${resolvedPct}%` }}
                    />
                  )}
                  {openPct > 0 && (
                    <div
                      className="h-full bg-amber-400 transition-all"
                      style={{ width: `${openPct}%` }}
                    />
                  )}
                  {otherPct > 0 && (
                    <div
                      className="h-full bg-[#4F46E5] transition-all"
                      style={{ width: `${otherPct}%` }}
                    />
                  )}
                </div>

                <div className="space-y-2.5 text-xs">
                  <div className="flex items-center justify-between p-2.5 rounded-xl bg-emerald-50/70 border border-emerald-200/70">
                    <span className="font-medium text-[#111827]">
                      Resolved / Closed
                    </span>
                    <span className="font-bold text-[#16A34A]">
                      {resolvedCount} ({resolvedPct}%)
                    </span>
                  </div>
                  <div className="flex items-center justify-between p-2.5 rounded-xl bg-amber-50/70 border border-amber-200/70">
                    <span className="font-medium text-[#111827]">
                      Active / Open
                    </span>
                    <span className="font-bold text-[#D97706]">
                      {openCount} ({openPct}%)
                    </span>
                  </div>
                  <div className="flex items-center justify-between p-2.5 rounded-xl bg-[#EEF0FF]/70 border border-indigo-200/70">
                    <span className="font-medium text-[#111827]">
                      Other / Escalated
                    </span>
                    <span className="font-bold text-[#4F46E5]">
                      {otherCount} ({otherPct}%)
                    </span>
                  </div>
                </div>
              </div>
            )}
          </div>

          <div className="mt-5 pt-4 border-t border-[#E5E7EB] flex items-center justify-between text-xs text-[#6B7280]">
            <span>Resolution Rate</span>
            <span className="font-bold text-[#4F46E5]">
              {issues.length === 0 ? "—" : `${resolvedPct}%`}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
