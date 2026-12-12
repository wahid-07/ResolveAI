import { useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowUp,
  Bot,
  CheckCircle2,
  HelpCircle,
  History,
  Loader2,
  MessageSquarePlus,
  Sparkles,
  User,
} from "lucide-react";
import { conversationsAPI } from "../services/api";

export default function WorkspacePage() {
  const [conversations, setConversations] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [workflow, setWorkflow] = useState(null);
  const [history, setHistory] = useState([]);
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

  const loadConversationDetails = async (convId) => {
    try {
      const [msgRes, wfRes, histRes] = await Promise.allSettled([
        conversationsAPI.getMessages(convId),
        conversationsAPI.getWorkflow(convId),
        conversationsAPI.getClassificationHistory(convId),
      ]);
      setMessages(msgRes.status === "fulfilled" ? msgRes.value.data : []);
      setWorkflow(wfRes.status === "fulfilled" ? wfRes.value.data : null);
      setHistory(histRes.status === "fulfilled" ? histRes.value.data : []);
    } catch {
      setMessages([]);
      setWorkflow(null);
      setHistory([]);
    }
  };

  useEffect(() => {
    if (!activeId) {
      setMessages([]);
      setWorkflow(null);
      setHistory([]);
      return;
    }
    loadConversationDetails(activeId);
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
      setWorkflow(null);
      setHistory([]);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to create conversation");
    }
  };

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || sending) return;

    const text = input.trim();
    setSending(true);
    setError("");
    try {
      let targetId = activeId;
      if (!targetId) {
        const convRes = await conversationsAPI.create({
          title: text.slice(0, 60),
        });
        setConversations((prev) => [convRes.data, ...prev]);
        targetId = convRes.data.id;
        setActiveId(targetId);
      }

      const res = await conversationsAPI.sendMessage(targetId, text);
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

      setWorkflow({
        workflow_stage: res.data.workflow_stage,
        current_intent: res.data.current_intent,
        completeness_score: res.data.completeness_score,
        current_classification: res.data.classification,
        classification_confidence: res.data.classification_confidence,
        classification_reasoning: res.data.classification_reasoning,
        next_action: res.data.next_action,
        requirement_state: res.data.requirement_state,
      });

      const [updatedConvs, histRes] = await Promise.allSettled([
        conversationsAPI.list(),
        conversationsAPI.getClassificationHistory(targetId),
      ]);
      if (updatedConvs.status === "fulfilled") {
        setConversations(updatedConvs.value.data);
      }
      if (histRes.status === "fulfilled") {
        setHistory(histRes.value.data);
      }
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(
        detail ||
          "AI service could not process your request. Your message is safe — please try again."
      );
      if (activeId) {
        await loadConversationDetails(activeId);
      }
    } finally {
      setSending(false);
    }
  };

  const reqState = workflow?.requirement_state || {};
  const knownFacts = reqState.known_facts || [];
  const assumptions = reqState.assumptions || [];
  const missingInfo = reqState.missing_information || [];
  const completeness = workflow?.completeness_score ?? 0;

  return (
    <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 min-h-[620px]">
      {/* Left: Conversations List */}
      <div className="xl:col-span-3 bg-white border rounded-xl p-4 flex flex-col max-h-[660px]">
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
              No conversations yet. Describe an issue to start.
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

      {/* Center: Chat Stream */}
      <div className="xl:col-span-5 bg-white border rounded-xl p-5 flex flex-col max-h-[660px]">
        {error && (
          <div className="mb-3 p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs flex items-start gap-2">
            <AlertCircle size={15} className="shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <div className="flex-1 overflow-y-auto space-y-4 pr-2">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center">
              <Bot className="text-blue-600 mb-3" size={36} />
              <h3 className="font-semibold text-xl">How can I help you?</h3>
              <p className="text-slate-500 mt-1 text-sm max-w-sm">
                Describe a bug, feature request, or operational problem. ResolveAI
                will gather missing context and classify it.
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
                  className={`max-w-[85%] rounded-xl px-4 py-3 text-sm ${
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

          {sending && (
            <div className="flex items-center gap-2 text-xs text-slate-500 bg-slate-50 px-3 py-2 rounded-lg w-fit">
              <Loader2 size={14} className="animate-spin text-blue-600" />
              Analyzing requirements with Gemini...
            </div>
          )}
        </div>

        <form
          onSubmit={handleSend}
          className="flex gap-3 border rounded-xl p-2.5 mt-4"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={sending}
            placeholder="Describe your problem or answer the question..."
            className="flex-1 outline-none text-sm px-2 disabled:opacity-60"
          />
          <button
            type="submit"
            disabled={!input.trim() || sending}
            className="bg-blue-600 text-white p-2.5 rounded-lg disabled:opacity-40 cursor-pointer"
          >
            {sending ? (
              <Loader2 size={18} className="animate-spin" />
            ) : (
              <ArrowUp size={18} />
            )}
          </button>
        </form>
      </div>

      {/* Right: AI Orchestrator & Classification State */}
      <div className="xl:col-span-4 bg-white border rounded-xl p-5 overflow-y-auto max-h-[660px] space-y-5">
        <div className="flex items-center gap-2 border-b pb-3">
          <Sparkles size={18} className="text-blue-600" />
          <h3 className="font-semibold text-slate-900">AI Analysis</h3>
        </div>

        {!workflow ? (
          <p className="text-xs text-slate-500">
            Send a message to see live requirement completeness, confirmed facts,
            and AI classification reasoning.
          </p>
        ) : (
          <>
            <div className="space-y-2">
              <div className="flex justify-between text-xs">
                <span className="text-slate-500">Workflow Stage</span>
                <span className="font-medium px-2 py-0.5 rounded bg-blue-50 text-blue-700">
                  {workflow.workflow_stage}
                </span>
              </div>

              <div>
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-slate-500">Requirement Completeness</span>
                  <span className="font-semibold text-slate-800">
                    {completeness}%
                  </span>
                </div>
                <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-blue-600 transition-all"
                    style={{ width: `${completeness}%` }}
                  />
                </div>
              </div>
            </div>

            {workflow.current_classification && (
              <div className="p-3.5 rounded-xl bg-slate-50 border space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase text-blue-700">
                    {workflow.current_classification}
                  </span>
                  {workflow.classification_confidence != null && (
                    <span className="text-xs text-slate-600">
                      Confidence:{" "}
                      {Math.round(workflow.classification_confidence * 100)}%
                    </span>
                  )}
                </div>
                {workflow.classification_reasoning && (
                  <p className="text-xs text-slate-700">
                    {workflow.classification_reasoning}
                  </p>
                )}
                {workflow.next_action && (
                  <p className="text-xs font-medium text-slate-900 pt-1 border-t">
                    Next Action: {workflow.next_action}
                  </p>
                )}
              </div>
            )}

            {knownFacts.length > 0 && (
              <div>
                <h4 className="text-xs font-semibold text-slate-700 flex items-center gap-1.5 mb-1.5">
                  <CheckCircle2 size={14} className="text-emerald-600" />
                  Confirmed Facts
                </h4>
                <ul className="space-y-1 text-xs text-slate-600 list-disc pl-4">
                  {knownFacts.map((fact, idx) => (
                    <li key={idx}>{fact}</li>
                  ))}
                </ul>
              </div>
            )}

            {assumptions.length > 0 && (
              <div>
                <h4 className="text-xs font-semibold text-slate-700 flex items-center gap-1.5 mb-1.5">
                  <HelpCircle size={14} className="text-amber-600" />
                  Unconfirmed Assumptions
                </h4>
                <ul className="space-y-1 text-xs text-slate-600 list-disc pl-4">
                  {assumptions.map((a, idx) => (
                    <li key={idx}>{a}</li>
                  ))}
                </ul>
              </div>
            )}

            {missingInfo.length > 0 && (
              <div>
                <h4 className="text-xs font-semibold text-slate-700 mb-1.5">
                  Missing Information
                </h4>
                <ul className="space-y-1 text-xs text-slate-600 list-disc pl-4">
                  {missingInfo.map((m, idx) => (
                    <li key={idx}>{m}</li>
                  ))}
                </ul>
              </div>
            )}

            {history.length > 0 && (
              <div>
                <h4 className="text-xs font-semibold text-slate-700 flex items-center gap-1.5 mb-1.5">
                  <History size={14} className="text-slate-500" />
                  Classification History
                </h4>
                <div className="space-y-2">
                  {history.map((h) => (
                    <div
                      key={h.id}
                      className="text-xs p-2.5 rounded-lg bg-slate-50 border"
                    >
                      <p className="font-medium text-slate-800">
                        {h.previous_category
                          ? `${h.previous_category} -> ${h.new_category}`
                          : h.new_category}
                      </p>
                      <p className="text-slate-600 mt-0.5">{h.reason}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
