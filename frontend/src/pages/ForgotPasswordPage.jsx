import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, CheckCircle2, Mail, Sparkles } from "lucide-react";
import { authAPI } from "../services/api";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [devResetLink, setDevResetLink] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setMessage("");
    setDevResetLink("");
    setSubmitting(true);
    try {
      const res = await authAPI.forgotPassword(email.trim());
      setMessage(
        res.data?.message ||
          "If an account exists with this email, you will receive password reset instructions."
      );
      if (res.data?.dev_reset_link) {
        setDevResetLink(res.data.dev_reset_link);
      }
    } catch (err) {
      if (!err.response) {
        setError(
          "Unable to reach the backend server. Please ensure the API is running."
        );
      } else {
        const detail = err.response?.data?.detail;
        if (Array.isArray(detail)) {
          setError(detail.map((d) => d.msg).join(", "));
        } else {
          setError(detail || "Unable to process request. Please try again.");
        }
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
              Forgot Password
            </h1>
            <p className="text-sm text-[#6B7280]">
              Enter your registered email to receive reset instructions
            </p>
          </div>
        </div>

        {error && (
          <div className="mb-4 p-3.5 rounded-xl bg-red-50 border border-red-200 text-[#DC2626] text-sm">
            {error}
          </div>
        )}

        {message && (
          <div className="mb-4 p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-[#16A34A] text-sm flex items-start gap-2">
            <CheckCircle2 size={18} className="shrink-0 mt-0.5" />
            <span>{message}</span>
          </div>
        )}

        {devResetLink && (
          <div className="mb-4 p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-[#D97706] text-xs space-y-1">
            <p className="font-semibold">
              Development Mode Only (SMTP not configured)
            </p>
            <a
              href={devResetLink}
              className="text-[#4F46E5] underline break-all block font-medium"
            >
              Open Reset Password Link
            </a>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-[#111827] mb-1.5">
              Registered Email Address
            </label>
            <div className="flex items-center bg-white border border-[#E5E7EB] rounded-xl px-3.5 py-2.5 focus-within:ring-2 focus-within:ring-[#4F46E5]/25 focus-within:border-[#4F46E5] transition-all">
              <Mail size={18} className="text-[#6B7280] mr-2.5 shrink-0" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
                className="w-full outline-none text-sm text-[#111827] placeholder-[#6B7280]/70"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full saas-btn-primary py-2.5"
          >
            {submitting ? "Sending..." : "Send Reset Link"}
          </button>
        </form>

        <div className="mt-6 text-center">
          <Link
            to="/login"
            className="inline-flex items-center gap-1.5 text-sm text-[#4F46E5] font-medium hover:text-[#7C3AED] hover:underline"
          >
            <ArrowLeft size={15} />
            Back to Login
          </Link>
        </div>
      </div>
    </div>
  );
}
