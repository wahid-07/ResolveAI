import { useState } from "react";
import {
  LayoutDashboard,
  MessageSquare,
  Bug,
  FileText,
  Settings,
  Plus,
  Bot,
  ArrowUp,
} from "lucide-react";

const menu = [
  { name: "Dashboard", icon: LayoutDashboard },
  { name: "AI Workspace", icon: MessageSquare },
  { name: "Issues", icon: Bug },
  { name: "PRD Workspace", icon: FileText },
  { name: "Settings", icon: Settings },
];

export default function App() {
  const [active, setActive] = useState("Dashboard");
  const [message, setMessage] = useState("");

  return (
    <div className="min-h-screen flex bg-slate-50">
      <aside className="w-64 bg-slate-950 text-white p-5">
        <h1 className="text-2xl font-bold mb-2">ResolveAI</h1>
        <p className="text-slate-400 text-sm mb-10">
          AI Engineering Platform
        </p>

        <button
          onClick={() => setActive("AI Workspace")}
          className="w-full bg-blue-600 rounded-lg p-3 flex gap-2 items-center mb-8 hover:bg-blue-700 transition-colors"
        >
          <Plus size={18} />
          New Issue
        </button>

        <div className="space-y-2">
          {menu.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.name}
                onClick={() => setActive(item.name)}
                className={`w-full p-3 rounded-lg flex gap-3 items-center transition-colors ${
                  active === item.name ? "bg-blue-600" : "hover:bg-slate-800"
                }`}
              >
                <Icon size={18} />
                {item.name}
              </button>
            );
          })}
        </div>
      </aside>

      <main className="flex-1 p-8">
        <header className="flex justify-between items-center mb-10">
          <div>
            <h2 className="text-2xl font-bold">{active}</h2>
            <p className="text-slate-500">
              Welcome to your AI engineering workspace.
            </p>
          </div>
          <div className="bg-white p-3 rounded-full border">
            <Bot />
          </div>
        </header>

        {active === "Dashboard" && (
          <>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
              {[
                ["Total Issues", "0"],
                ["Resolved Issues", "0"],
                ["Pending Approvals", "0"],
              ].map(([title, value]) => (
                <div key={title} className="bg-white p-6 rounded-xl border">
                  <p className="text-slate-500">{title}</p>
                  <h3 className="text-3xl font-bold mt-3">{value}</h3>
                </div>
              ))}
            </div>

            <div className="bg-white border rounded-xl p-8 mt-8">
              <h3 className="text-xl font-semibold">Welcome to ResolveAI</h3>
              <p className="text-slate-500 mt-2">
                Your autonomous AI product and engineering assistant.
              </p>
              <button
                onClick={() => setActive("AI Workspace")}
                className="mt-5 bg-blue-600 text-white px-5 py-3 rounded-lg hover:bg-blue-700 transition-colors"
              >
                Start a conversation
              </button>
            </div>
          </>
        )}

        {active === "AI Workspace" && (
          <div className="bg-white border rounded-xl p-6 min-h-[500px] flex flex-col">
            <div className="flex-1">
              <Bot className="text-blue-600 mb-3" size={32} />
              <h3 className="font-semibold text-xl">How can I help you?</h3>
              <p className="text-slate-500 mt-2">
                Describe a bug, feature request or operational issue.
              </p>
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                alert("Backend integration will be added next.");
                setMessage("");
              }}
              className="flex gap-3 border rounded-xl p-3"
            >
              <input
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                placeholder="Describe your problem..."
                className="flex-1 outline-none"
              />
              <button
                type="submit"
                disabled={!message.trim()}
                className="bg-blue-600 text-white p-3 rounded-lg disabled:opacity-40"
              >
                <ArrowUp />
              </button>
            </form>
          </div>
        )}

        {active !== "Dashboard" && active !== "AI Workspace" && (
          <div className="bg-white p-8 rounded-xl border">
            <h3 className="text-lg font-semibold">{active}</h3>
            <p className="text-slate-500 mt-2">
              This module will be implemented in upcoming development steps.
            </p>
          </div>
        )}
      </main>
    </div>
  );
}
