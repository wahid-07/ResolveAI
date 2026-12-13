import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Lock, Mail, Sparkles, User } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function RegisterPage() {
  const { register, login } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await register(name, email, password);
      await login(email, password);
      navigate("/");
    } catch (err) {
      const detail = err.response?.data?.detail;
      if (Array.isArray(detail)) {
        setError(detail.map((d) => d.msg).join(", "));
      } else {
        setError(detail || "Registration failed. Please check your inputs.");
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
              Create Account
            </h1>
            <p className="text-sm text-[#6B7280]">Join ResolveAI Engineering</p>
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
              Full Name
            </label>
            <div className="flex items-center bg-white border border-[#E5E7EB] rounded-xl px-3.5 py-2.5 focus-within:ring-2 focus-within:ring-[#4F46E5]/25 focus-within:border-[#4F46E5] transition-all">
              <User size={18} className="text-[#6B7280] mr-2.5 shrink-0" />
              <input
                type="text"
                required
                minLength={2}
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Aarav Sharma"
                className="w-full outline-none text-sm text-[#111827] placeholder-[#6B7280]/70"
              />
            </div>
          </div>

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
            <label className="block text-sm font-medium text-[#111827] mb-1.5">
              Password
            </label>
            <div className="flex items-center bg-white border border-[#E5E7EB] rounded-xl px-3.5 py-2.5 focus-within:ring-2 focus-within:ring-[#4F46E5]/25 focus-within:border-[#4F46E5] transition-all">
              <Lock size={18} className="text-[#6B7280] mr-2.5 shrink-0" />
              <input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Min 8 chars, include letters & numbers"
                className="w-full outline-none text-sm text-[#111827] placeholder-[#6B7280]/70"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full saas-btn-primary py-2.5"
          >
            {submitting ? "Creating account..." : "Create Account"}
          </button>
        </form>

        <p className="text-sm text-[#6B7280] mt-6 text-center">
          Already have an account?{" "}
          <Link
            to="/login"
            className="text-[#4F46E5] font-medium hover:text-[#7C3AED] hover:underline"
          >
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
