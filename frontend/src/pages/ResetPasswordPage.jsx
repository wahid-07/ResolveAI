import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { CheckCircle2, Eye, EyeOff, Lock, Sparkles } from "lucide-react";
import { authAPI } from "../services/api";

export default function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const token = searchParams.get("token") || "";

  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showNew, setShowNew] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess("");

    if (!token) {
      setError("Invalid or missing password reset link.");
      return;
    }
    if (
      newPassword.length < 8 ||
      !/[A-Za-z]/.test(newPassword) ||
      !/\d/.test(newPassword)
    ) {
      setError(
        "Password must be at least 8 characters and include letters and numbers."
      );
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await authAPI.resetPassword(token, newPassword);
      setSuccess(res.data?.message || "Password has been reset successfully.");
      setTimeout(() => navigate("/login"), 1500);
    } catch (err) {
      const detail = err.response?.data?.detail;
      if (Array.isArray(detail)) {
        setError(detail.map((d) => d.msg).join(", "));
      } else {
        setError(detail || "Invalid, expired, or already-used reset link.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center saas-auth-bg p-4">
      <div className="w-full max-w-md saas-card p-8 relative overflow-hidden">
        <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-[#4F46E5] via-[#7C3AED] to-[#3B82F6]" />
        <div className="flex items-center gap-3.5 mb-7">
          <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-[#4F46E5] to-[#7C3AED] flex items-center justify-center shadow-md shadow-indigo-500/20">
            <Sparkles className="text-white" size={22} />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-[#111827] tracking-tight">
              Reset Password
            </h1>
            <p className="text-sm text-[#6B7280]">Choose a strong new password</p>
          </div>
        </div>

        {!token && !error && (
          <div className="mb-4 p-3.5 rounded-xl bg-red-50 border border-red-200 text-[#DC2626] text-sm">
            This reset link is missing a valid token. Please request a new reset
            link.
          </div>
        )}

        {error && (
          <div className="mb-4 p-3.5 rounded-xl bg-red-50 border border-red-200 text-[#DC2626] text-sm">
            {error}
          </div>
        )}

        {success && (
          <div className="mb-4 p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-[#16A34A] text-sm flex items-start gap-2">
            <CheckCircle2 size={18} className="shrink-0 mt-0.5" />
            <span>{success} Redirecting to login...</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-[#111827] mb-1.5">
              New Password
            </label>
            <div className="flex items-center bg-white border border-[#E5E7EB] rounded-xl px-3.5 py-2.5 focus-within:ring-2 focus-within:ring-[#4F46E5]/25 focus-within:border-[#4F46E5] transition-all">
              <Lock size={18} className="text-[#6B7280] mr-2.5 shrink-0" />
              <input
                type={showNew ? "text" : "password"}
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="Min 8 chars, letters & numbers"
                className="w-full outline-none text-sm text-[#111827] placeholder-[#6B7280]/70"
              />
              <button
                type="button"
                onClick={() => setShowNew((v) => !v)}
                aria-label={showNew ? "Hide new password" : "Show new password"}
                className="text-[#6B7280] hover:text-[#111827] cursor-pointer"
              >
                {showNew ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-[#111827] mb-1.5">
              Confirm New Password
            </label>
            <div className="flex items-center bg-white border border-[#E5E7EB] rounded-xl px-3.5 py-2.5 focus-within:ring-2 focus-within:ring-[#4F46E5]/25 focus-within:border-[#4F46E5] transition-all">
              <Lock size={18} className="text-[#6B7280] mr-2.5 shrink-0" />
              <input
                type={showConfirm ? "text" : "password"}
                required
                minLength={8}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Re-enter your new password"
                className="w-full outline-none text-sm text-[#111827] placeholder-[#6B7280]/70"
              />
              <button
                type="button"
                onClick={() => setShowConfirm((v) => !v)}
                aria-label={
                  showConfirm ? "Hide confirm password" : "Show confirm password"
                }
                className="text-[#6B7280] hover:text-[#111827] cursor-pointer"
              >
                {showConfirm ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting || !token}
            className="w-full saas-btn-primary py-2.5"
          >
            {submitting ? "Resetting..." : "Reset Password"}
          </button>
        </form>

        <p className="text-sm text-[#6B7280] mt-6 text-center">
          <Link
            to="/login"
            className="text-[#4F46E5] font-medium hover:text-[#7C3AED] hover:underline"
          >
            Back to Login
          </Link>
        </p>
      </div>
    </div>
  );
}
