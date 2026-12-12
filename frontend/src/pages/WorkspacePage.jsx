import { useEffect, useState } from "react";
import { ArrowUp, Bot, MessageSquarePlus, User } from "lucide-react";
import { conversationsAPI } from "../services/api";

export default function WorkspacePage() {
  const [conversations, setConversations] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  const loadConversations = async () => {
    setLoading(true);
    try {
      const res = await conversationsAPI.list();
      setConversations(res.data);
      if (res.data.length > 0 && !activeId) {
        setActiveId(res.data[0].id);
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load conversations");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadConversations();
  }, []);

  useEffect(() => {
    if (!activeId) {
      setMessages([]);
      return;
    }
    conversationsAPI
      .getMessages(activeId)
      .then((res) => setMessages(res.data))
      .catch(() => setMessages([]));
  }, [activeId]);

  const handleNewConversation = async () => {
    setError("");
    try {
      const res = await conversationsAPI.create({
        title: "New Conversation",
      });
      setConversations((prev) => [res.data, ...prev]);
      setActiveId(res.data.id);
      setMessages([]);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to create conversation");
    }
  };

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;

    setSending(true);
    setError("");
    try {
      let targetId = activeId;
      if (!targetId) {
        const convRes = await conversationsAPI.create({
          title: input.trim().slice(0, 60),
        });
        setConversations((prev) => [convRes.data, ...prev]);
        targetId = convRes.data.id;
        setActiveId(targetId);
      }

      const res = await conversationsAPI.sendMessage(targetId, input.trim());
      setMessages((prev) => {
        const existingIds = new Set(prev.map((m) => m.id));
        const next = [...prev];
        for (const msg of [res.data.user_message, res.data.assistant_message]) {
          if (!existingIds.has(msg.id)) {
            next.push(msg);
          }
        }
        return next;
      });
      setInput("");
      const updated = await conversationsAPI.list();
      setConversations(updated.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to send message");
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 h-[600px]">
      <div className="bg-white border rounded-xl p-4 flex flex-col">
        <button
          onClick={handleNewConversation}
          className="w-full bg-blue-600 text-white rounded-lg p-2.5 text-sm font-medium flex items-center justify-center gap-2 hover:bg-blue-700 mb-4 cursor-pointer"
        >
          <MessageSquarePlus size={16} />
          New Conversation
        </button>

        <div className="flex-1 overflow-y-auto space-y-1.5">
          {loading ? (
            <p className="text-xs text-slate-500">Loading...</p>
          ) : conversations.length === 0 ? (
            <p className="text-xs text-slate-500">
              No conversations yet. Send a message to start one.
            </p>
          ) : (
            conversations.map((conv) => (
              <button
                key={conv.id}
                onClick={() => setActiveId(conv.id)}
                className={`w-full text-left p-2.5 rounded-lg text-sm truncate cursor-pointer ${
                  activeId === conv.id
                    ? "bg-blue-50 text-blue-700 font-medium"
                    : "hover:bg-slate-50 text-slate-700"
                }`}
              >
                {conv.title}
              </button>
            ))
          )}
        </div>
      </div>

      <div className="lg:col-span-3 bg-white border rounded-xl p-6 flex flex-col">
        {error && (
          <div className="mb-3 p-2.5 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs">
            {error}
          </div>
        )}

        <div className="flex-1 overflow-y-auto space-y-4 pr-2">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center">
              <Bot className="text-blue-600 mb-3" size={36} />
              <h3 className="font-semibold text-xl">How can I help you?</h3>
              <p className="text-slate-500 mt-1 text-sm max-w-md">
                Describe a bug, feature request, or operational issue. Messages are
                persisted in PostgreSQL.
              </p>
            </div>
          ) : (
            messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex gap-3 ${
                  msg.sender === "user" ? "justify-end" : "justify-start"
                }`}
              >
                <div
                  className={`max-w-[80%] rounded-xl px-4 py-3 text-sm ${
                    msg.sender === "user"
                      ? "bg-blue-600 text-white"
                      : "bg-slate-100 text-slate-800"
                  }`}
                >
                  <div className="flex items-center gap-1.5 text-xs opacity-75 mb-1">
                    {msg.sender === "user" ? (
                      <User size={12} />
                    ) : (
                      <Bot size={12} />
                    )}
                    <span className="capitalize">{msg.sender}</span>
                  </div>
                  <p className="whitespace-pre-wrap">{msg.content}</p>
                </div>
              </div>
            ))
          )}
        </div>

        <form
          onSubmit={handleSend}
          className="flex gap-3 border rounded-xl p-2.5 mt-4"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Describe your problem..."
            className="flex-1 outline-none text-sm px-2"
          />
          <button
            type="submit"
            disabled={!input.trim() || sending}
            className="bg-blue-600 text-white p-2.5 rounded-lg disabled:opacity-40 cursor-pointer"
          >
            <ArrowUp size={18} />
          </button>
        </form>
      </div>
    </div>
  );
}
