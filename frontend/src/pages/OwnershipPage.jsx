import { useEffect, useState } from "react";
import { Bell, Check, Clock, Play } from "lucide-react";
import { ownershipAPI } from "../services/api";
import { useAuth } from "../context/AuthContext";

function followUpBadge(status) {
  switch (status) {
    case "completed":
      return "bg-emerald-50 text-[#16A34A] border-emerald-200";
    case "cancelled":
      return "bg-slate-100 text-[#6B7280] border-[#E5E7EB]";
    case "acknowledged":
      return "bg-[#EEF0FF] text-[#4F46E5] border-indigo-200";
    default:
      return "bg-amber-50 text-[#D97706] border-amber-200";
  }
}

export default function OwnershipPage() {
  const { user } = useAuth();
  const [followUps, setFollowUps] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const canRunDue = user?.role === "admin" || user?.role === "developer";

  const loadAll = async () => {
    try {
      const [fRes, nRes] = await Promise.all([
        ownershipAPI.listFollowUps(),
        ownershipAPI.listNotifications(),
      ]);
      setFollowUps(fRes.data);
      setNotifications(nRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load ownership data");
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const runAction = async (fn) => {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      await fn();
      await loadAll();
    } catch (err) {
      setError(err.response?.data?.detail || "Action failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h3 className="text-xl font-bold text-[#111827] tracking-tight">
            Ownership, Follow-ups & Notifications
          </h3>
          <p className="text-xs sm:text-sm text-[#6B7280] mt-0.5">
            Persistent reminder tasks, blockers, and in-app notifications.
          </p>
        </div>

        {canRunDue && (
          <button
            disabled={busy}
            onClick={() => runAction(() => ownershipAPI.runDueFollowUps())}
            className="saas-btn-primary"
          >
            <Play size={15} />
            Run Due Follow-ups
          </button>
        )}
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-[#DC2626] text-sm">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="saas-card p-5 space-y-3">
          <h4 className="font-semibold text-sm text-[#111827] flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-[#EEF0FF] text-[#4F46E5] flex items-center justify-center">
              <Clock size={15} />
            </div>
            Follow-ups ({followUps.length})
          </h4>
          {followUps.length === 0 ? (
            <p className="text-xs text-[#6B7280] py-4">
              No follow-ups scheduled.
            </p>
          ) : (
            <div className="space-y-2.5">
              {followUps.map((f) => (
                <div
                  key={f.id}
                  className="p-3.5 rounded-xl border border-[#E5E7EB] bg-[#F5F6FC]/50 text-xs space-y-2.5 hover:border-indigo-200 hover:bg-[#EEF0FF]/35 transition-all"
                >
                  <div className="flex justify-between items-center gap-2">
                    <span className="font-semibold text-[#111827]">
                      {f.follow_up_type}
                    </span>
                    <span
                      className={`uppercase px-2.5 py-0.5 rounded-full border font-semibold text-[10px] ${followUpBadge(
                        f.status
                      )}`}
                    >
                      {f.status} ({f.attempt_count}/{f.max_attempts})
                    </span>
                  </div>
                  <p className="text-[#6B7280]">{f.reason}</p>
                  {f.status !== "completed" && f.status !== "cancelled" && (
                    <div className="flex gap-2">
                      <button
                        disabled={busy}
                        onClick={() =>
                          runAction(() => ownershipAPI.acknowledgeFollowUp(f.id))
                        }
                        className="saas-btn-secondary px-3 py-1.5 text-xs"
                      >
                        Acknowledge
                      </button>
                      <button
                        disabled={busy}
                        onClick={() =>
                          runAction(() => ownershipAPI.completeFollowUp(f.id))
                        }
                        className="bg-[#16A34A] hover:bg-emerald-700 text-white px-3 py-1.5 rounded-xl font-medium transition-colors cursor-pointer"
                      >
                        Complete
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="saas-card p-5 space-y-3">
          <h4 className="font-semibold text-sm text-[#111827] flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-amber-50 text-[#D97706] flex items-center justify-center">
              <Bell size={15} />
            </div>
            In-App Notifications ({notifications.length})
          </h4>
          {notifications.length === 0 ? (
            <p className="text-xs text-[#6B7280] py-4">
              No notifications yet.
            </p>
          ) : (
            <div className="space-y-2.5">
              {notifications.map((n) => (
                <div
                  key={n.id}
                  className={`p-3.5 rounded-xl border text-xs flex justify-between items-start gap-3 transition-colors ${
                    n.is_read
                      ? "bg-white border-[#E5E7EB]"
                      : "bg-[#EEF0FF]/70 border-indigo-200"
                  }`}
                >
                  <div>
                    <p className="font-semibold text-[#111827]">
                      {n.notification_type}
                    </p>
                    <p className="text-[#6B7280] mt-0.5">{n.content}</p>
                  </div>
                  {!n.is_read && (
                    <button
                      disabled={busy}
                      onClick={() =>
                        runAction(() => ownershipAPI.markNotificationRead(n.id))
                      }
                      className="text-[#4F46E5] hover:text-[#7C3AED] font-semibold flex items-center gap-1 shrink-0 cursor-pointer"
                    >
                      <Check size={12} /> Read
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
