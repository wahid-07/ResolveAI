import { useEffect, useState } from "react";
import { Bell, Check, Clock, Play } from "lucide-react";
import { ownershipAPI } from "../services/api";
import { useAuth } from "../context/AuthContext";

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
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">
            Ownership, Follow-ups & Notifications
          </h3>
          <p className="text-xs text-slate-500">
            Persistent reminder tasks, blockers, and in-app notifications.
          </p>
        </div>

        {canRunDue && (
          <button
            disabled={busy}
            onClick={() => runAction(() => ownershipAPI.runDueFollowUps())}
            className="bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 cursor-pointer disabled:opacity-50"
          >
            <Play size={15} />
            Run Due Follow-ups
          </button>
        )}
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border rounded-xl p-5 space-y-3">
          <h4 className="font-semibold text-sm flex items-center gap-2">
            <Clock size={16} className="text-blue-600" />
            Follow-ups ({followUps.length})
          </h4>
          {followUps.length === 0 ? (
            <p className="text-xs text-slate-500">No follow-ups scheduled.</p>
          ) : (
            <div className="space-y-2">
              {followUps.map((f) => (
                <div key={f.id} className="p-3 rounded-lg border text-xs space-y-2">
                  <div className="flex justify-between">
                    <span className="font-semibold text-slate-900">
                      {f.follow_up_type}
                    </span>
                    <span className="uppercase px-2 py-0.5 rounded bg-slate-100">
                      {f.status} (attempts: {f.attempt_count}/{f.max_attempts})
                    </span>
                  </div>
                  <p className="text-slate-600">{f.reason}</p>
                  {f.status !== "completed" && f.status !== "cancelled" && (
                    <div className="flex gap-2">
                      <button
                        disabled={busy}
                        onClick={() =>
                          runAction(() => ownershipAPI.acknowledgeFollowUp(f.id))
                        }
                        className="bg-slate-100 px-2.5 py-1 rounded cursor-pointer"
                      >
                        Acknowledge
                      </button>
                      <button
                        disabled={busy}
                        onClick={() =>
                          runAction(() => ownershipAPI.completeFollowUp(f.id))
                        }
                        className="bg-emerald-600 text-white px-2.5 py-1 rounded cursor-pointer"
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

        <div className="bg-white border rounded-xl p-5 space-y-3">
          <h4 className="font-semibold text-sm flex items-center gap-2">
            <Bell size={16} className="text-amber-600" />
            In-App Notifications ({notifications.length})
          </h4>
          {notifications.length === 0 ? (
            <p className="text-xs text-slate-500">No notifications yet.</p>
          ) : (
            <div className="space-y-2">
              {notifications.map((n) => (
                <div
                  key={n.id}
                  className={`p-3 rounded-lg border text-xs flex justify-between items-start gap-2 ${
                    n.is_read ? "bg-white" : "bg-blue-50/50"
                  }`}
                >
                  <div>
                    <p className="font-semibold text-slate-900">
                      {n.notification_type}
                    </p>
                    <p className="text-slate-700 mt-0.5">{n.content}</p>
                  </div>
                  {!n.is_read && (
                    <button
                      disabled={busy}
                      onClick={() =>
                        runAction(() => ownershipAPI.markNotificationRead(n.id))
                      }
                      className="text-blue-600 hover:underline flex items-center gap-1 shrink-0 cursor-pointer"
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
