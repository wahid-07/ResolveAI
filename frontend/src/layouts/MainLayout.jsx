import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Bot,
  Bug,
  ClipboardCheck,
  Database,
  FileText,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquare,
  Plus,
  Settings,
  Sparkles,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const menu = [
  { name: "Dashboard", to: "/", icon: LayoutDashboard },
  { name: "AI Workspace", to: "/workspace", icon: MessageSquare },
  { name: "Issues", to: "/issues", icon: Bug },
  { name: "PRD Workspace", to: "/prd", icon: FileText },
  { name: "Knowledge Base", to: "/knowledge", icon: Database },
  { name: "Ownership", to: "/ownership", icon: ClipboardCheck },
  { name: "Settings", to: "/settings", icon: Settings },
];

export default function MainLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const initials = (user?.name || "U")
    .split(" ")
    .map((n) => n[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  const sidebarContent = (
    <>
      <div>
        <div className="flex items-center justify-between mb-7">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-[#4F46E5] to-[#7C3AED] flex items-center justify-center shadow-md shadow-indigo-500/25">
              <Sparkles size={20} className="text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-white">
                ResolveAI
              </h1>
              <p className="text-xs text-slate-400">AI Engineering Agent</p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="lg:hidden text-slate-400 hover:text-white p-1"
            aria-label="Close navigation"
          >
            <X size={20} />
          </button>
        </div>

        <button
          onClick={() => {
            setMobileOpen(false);
            navigate("/issues");
          }}
          className="w-full bg-gradient-to-r from-[#4F46E5] to-[#7C3AED] hover:from-[#4338CA] hover:to-[#6D28D9] text-white rounded-xl px-4 py-2.5 flex gap-2 items-center justify-center font-medium text-sm mb-6 shadow-md shadow-indigo-950/40 transition-all cursor-pointer"
        >
          <Plus size={18} />
          New Issue
        </button>

        <nav className="space-y-1.5">
          {menu.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.name}
                to={item.to}
                end={item.to === "/"}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `w-full px-3.5 py-2.5 rounded-xl flex gap-3 items-center text-sm font-medium transition-all duration-150 ${
                    isActive
                      ? "bg-gradient-to-r from-[#4F46E5]/30 to-[#7C3AED]/20 text-white border border-indigo-400/35 shadow-sm shadow-indigo-950/30"
                      : "text-slate-300 hover:bg-white/8 hover:text-white border border-transparent"
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    <Icon
                      size={18}
                      className={isActive ? "text-indigo-300" : "text-slate-400"}
                    />
                    <span>{item.name}</span>
                  </>
                )}
              </NavLink>
            );
          })}
        </nav>
      </div>

      <div className="border-t border-white/10 pt-4 mt-6">
        <div className="flex items-center gap-3 p-3 rounded-xl bg-white/8 border border-white/10 mb-3">
          <div className="w-9 h-9 rounded-full bg-gradient-to-br from-[#4F46E5] to-[#7C3AED] flex items-center justify-center text-xs font-semibold text-white shrink-0 ring-2 ring-indigo-400/30">
            {initials}
          </div>
          <div className="min-w-0 flex-1">
            <p className="text-sm font-medium text-white truncate">
              {user?.name}
            </p>
            <p className="text-xs text-slate-400 truncate">{user?.email}</p>
            <span className="inline-block mt-1 px-2 py-0.5 text-[10px] font-semibold tracking-wide rounded-full bg-indigo-500/20 text-indigo-300 border border-indigo-400/20 uppercase">
              {user?.role}
            </span>
          </div>
        </div>
        <button
          onClick={handleLogout}
          className="w-full px-3 py-2 rounded-xl flex gap-2 items-center text-slate-300 hover:bg-white/5 hover:text-white transition-colors cursor-pointer text-sm font-medium"
        >
          <LogOut size={16} />
          Logout
        </button>
      </div>
    </>
  );

  return (
    <div className="min-h-screen flex saas-app-bg text-[#111827]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex w-68 shrink-0 saas-sidebar-bg text-white p-5 flex-col justify-between border-r border-indigo-950/60 shadow-xl shadow-indigo-950/10">
        {sidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-[#111827]/60 backdrop-blur-[2px]"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 w-72 max-w-[85vw] saas-sidebar-bg text-white p-5 flex flex-col justify-between h-full overflow-y-auto">
            {sidebarContent}
          </aside>
        </div>
      )}

      <div className="flex-1 flex flex-col min-w-0">
        <header className="bg-white/80 backdrop-blur-md border-b border-[#E5E7EB]/80 px-4 sm:px-8 py-4 flex justify-between items-center sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-xl border border-[#E5E7EB] text-[#111827] hover:bg-[#F5F6FC]"
              aria-label="Open navigation"
            >
              <Menu size={18} />
            </button>
            <div>
              <h2 className="text-lg sm:text-xl font-bold text-[#111827] tracking-tight">
                ResolveAI Workspace
              </h2>
              <p className="text-xs sm:text-sm text-[#6B7280]">
                Signed in as{" "}
                <span className="font-medium text-[#111827]">{user?.name}</span>{" "}
                <span className="text-[#4F46E5] font-medium">({user?.role})</span>
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 bg-[#EEF0FF] border border-indigo-200/80 px-3 py-1.5 rounded-full">
            <Bot size={16} className="text-[#4F46E5]" />
            <span className="hidden sm:inline text-xs font-semibold text-[#4F46E5]">
              Autonomous Agent Ready
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
