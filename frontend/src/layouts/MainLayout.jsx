import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Bot,
  Bug,
  ClipboardCheck,
  Database,
  FileText,
  LayoutDashboard,
  LogOut,
  MessageSquare,
  Plus,
  Settings,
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

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="min-h-screen flex bg-slate-50">
      <aside className="w-64 bg-slate-950 text-white p-5 flex flex-col justify-between">
        <div>
          <h1 className="text-2xl font-bold mb-1">ResolveAI</h1>
          <p className="text-slate-400 text-sm mb-8">
            AI Engineering Platform
          </p>

          <button
            onClick={() => navigate("/issues")}
            className="w-full bg-blue-600 rounded-lg p-3 flex gap-2 items-center mb-6 hover:bg-blue-700 transition-colors cursor-pointer"
          >
            <Plus size={18} />
            New Issue
          </button>

          <nav className="space-y-2">
            {menu.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.name}
                  to={item.to}
                  end={item.to === "/"}
                  className={({ isActive }) =>
                    `w-full p-3 rounded-lg flex gap-3 items-center transition-colors ${
                      isActive ? "bg-blue-600 text-white" : "hover:bg-slate-800 text-slate-200"
                    }`
                  }
                >
                  <Icon size={18} />
                  {item.name}
                </NavLink>
              );
            })}
          </nav>
        </div>

        <div className="border-t border-slate-800 pt-4">
          <div className="mb-3">
            <p className="text-sm font-medium truncate">{user?.name}</p>
            <p className="text-xs text-slate-400 truncate">{user?.email}</p>
            <span className="inline-block mt-1 px-2 py-0.5 text-xs rounded bg-slate-800 text-blue-300 uppercase">
              {user?.role}
            </span>
          </div>
          <button
            onClick={handleLogout}
            className="w-full p-2.5 rounded-lg flex gap-2 items-center text-slate-300 hover:bg-slate-800 hover:text-white transition-colors cursor-pointer text-sm"
          >
            <LogOut size={16} />
            Logout
          </button>
        </div>
      </aside>

      <main className="flex-1 p-8 overflow-y-auto">
        <header className="flex justify-between items-center mb-8">
          <div>
            <h2 className="text-2xl font-bold text-slate-900">ResolveAI Workspace</h2>
            <p className="text-slate-500 text-sm">
              Signed in as <span className="font-medium text-slate-700">{user?.name}</span> ({user?.role})
            </p>
          </div>
          <div className="bg-white p-3 rounded-full border shadow-xs">
            <Bot className="text-blue-600" />
          </div>
        </header>

        <Outlet />
      </main>
    </div>
  );
}
