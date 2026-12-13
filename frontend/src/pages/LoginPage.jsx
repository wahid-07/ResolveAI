import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Lock, Mail, Sparkles } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(email, password);
      navigate("/");
    } catch (err) {
      setError(
        err.response?.data?.detail || "Login failed. Please check your credentials."
      );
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
              ResolveAI
            </h1>
            <p className="text-sm text-[#6B7280]">Sign in to your workspace</p>
          </div>
        </div>

        {error && (
          <div className="mb-4 p-3.5 rounded-xl bg-red-50 border border-red-200 text-[#DC2626] text-sm">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-[#111827] mb-1.5">
              Email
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

          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="block text-sm font-medium text-[#111827]">
                Password
              </label>
              <Link
                to="/forgot-password"
                className="text-xs text-[#4F46E5] font-medium hover:text-[#7C3AED] hover:underline"
              >
                Forgot Password?
              </Link>
            </div>
            <div className="flex items-center bg-white border border-[#E5E7EB] rounded-xl px-3.5 py-2.5 focus-within:ring-2 focus-within:ring-[#4F46E5]/25 focus-within:border-[#4F46E5] transition-all">
              <Lock size={18} className="text-[#6B7280] mr-2.5 shrink-0" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                className="w-full outline-none text-sm text-[#111827] placeholder-[#6B7280]/70"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full saas-btn-primary py-2.5"
          >
            {submitting ? "Signing in..." : "Sign In"}
          </button>
        </form>

        <p className="text-sm text-[#6B7280] mt-6 text-center">
          Don&apos;t have an account?{" "}
          <Link
            to="/register"
            className="text-[#4F46E5] font-medium hover:text-[#7C3AED] hover:underline"
          >
            Create one
          </Link>
        </p>
      </div>
    </div>
  );
}
