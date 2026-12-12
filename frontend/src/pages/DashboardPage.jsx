import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { issuesAPI } from "../services/api";
import { useAuth } from "../context/AuthContext";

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
    (i) => i.status === "open" || i.status === "investigating" || i.status === "in_progress"
  ).length;
  const resolvedCount = issues.filter(
    (i) => i.status === "resolved" || i.status === "closed"
  ).length;

  return (
    <div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {[
          ["Total Issues", loading ? "..." : String(total)],
          ["Active / Open", loading ? "..." : String(openCount)],
          ["Resolved / Closed", loading ? "..." : String(resolvedCount)],
        ].map(([title, value]) => (
          <div key={title} className="bg-white p-6 rounded-xl border">
            <p className="text-slate-500 text-sm">{title}</p>
            <h3 className="text-3xl font-bold mt-3 text-slate-900">{value}</h3>
          </div>
        ))}
      </div>

      <div className="bg-white border rounded-xl p-8 mt-8">
        <h3 className="text-xl font-semibold text-slate-900">
          Welcome, {user?.name}
        </h3>
        <p className="text-slate-500 mt-2">
          Your autonomous AI product and engineering assistant. Report an issue or
          start a persistent conversation in the AI Workspace.
        </p>
        <div className="flex gap-3 mt-5">
          <button
            onClick={() => navigate("/workspace")}
            className="bg-blue-600 text-white px-5 py-2.5 rounded-lg hover:bg-blue-700 cursor-pointer"
          >
            Open AI Workspace
          </button>
          <button
            onClick={() => navigate("/issues")}
            className="bg-slate-100 text-slate-800 px-5 py-2.5 rounded-lg hover:bg-slate-200 cursor-pointer"
          >
            View Issues
          </button>
        </div>
      </div>

      <div className="bg-white border rounded-xl p-6 mt-6">
        <h3 className="text-lg font-semibold mb-4">Recent Issues</h3>
        {loading ? (
          <p className="text-slate-500 text-sm">Loading issues...</p>
        ) : issues.length === 0 ? (
          <p className="text-slate-500 text-sm">
            No issues reported yet. Create your first issue from the Issues tab.
          </p>
        ) : (
          <div className="divide-y">
            {issues.slice(0, 5).map((issue) => (
              <div
                key={issue.id}
                className="py-3 flex items-center justify-between"
              >
                <div>
                  <p className="font-medium text-slate-900">{issue.title}</p>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Type: {issue.issue_type} · Priority: {issue.priority}
                  </p>
                </div>
                <span className="px-2.5 py-1 text-xs rounded-full bg-slate-100 text-slate-700 font-medium">
                  {issue.status}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
