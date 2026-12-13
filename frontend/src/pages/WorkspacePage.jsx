import { useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowUp,
  Bot,
  CheckCircle2,
  HelpCircle,
  History,
  Loader2,
  MessageSquare,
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
    <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 min-h-[640px]">
      {/* Left: Conversations List */}
      <div className="xl:col-span-3 saas-card p-4 flex flex-col max-h-[680px]">
        <button
          onClick={handleNewConversation}
          className="w-full saas-btn-primary text-sm mb-4"
        >
          <MessageSquarePlus size={16} />
          New Conversation
        </button>

        <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6B7280] px-2 mb-2">
          Conversations
        </div>

        <div className="flex-1 overflow-y-auto space-y-1.5">
          {loading ? (
            <p className="text-xs text-[#6B7280] px-2">Loading...</p>
          ) : conversations.length === 0 ? (
            <p className="text-xs text-[#6B7280] px-2">
              No conversations yet. Describe an issue to start.
            </p>
          ) : (
            conversations.map((conv) => (
              <button
                key={conv.id}
                onClick={() => setActiveId(conv.id)}
                className={`w-full text-left px-3 py-2.5 rounded-xl text-sm flex items-center gap-2.5 transition-all cursor-pointer ${
                  activeId === conv.id
                    ? "bg-[#EEF0FF] text-[#4F46E5] font-semibold border border-indigo-200/80"
                    : "hover:bg-[#F5F6FC] text-[#111827] border border-transparent"
                }`}
              >
                <MessageSquare
                  size={14}
                  className={
                    activeId === conv.id
                      ? "text-[#4F46E5] shrink-0"
                      : "text-[#6B7280] shrink-0"
                  }
                />
                <span className="truncate">{conv.title}</span>
              </button>
            ))
          )}
        </div>
      </div>

      {/* Center: Chat Stream */}
      <div className="xl:col-span-5 saas-card p-5 flex flex-col max-h-[680px]">
        <div className="flex items-center justify-between pb-3 mb-3 border-b border-[#E5E7EB]">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-[#EEF0FF] text-[#4F46E5] flex items-center justify-center">
              <Bot size={17} />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-[#111827]">
                Autonomous Requirement Chat
              </h3>
              <p className="text-[11px] text-[#6B7280]">
                Contextual clarification & live classification
              </p>
            </div>
          </div>
          {workflow?.current_classification && (
            <span className="px-2.5 py-1 text-[11px] font-semibold uppercase rounded-full bg-[#EEF0FF] text-[#4F46E5] border border-indigo-200">
              {workflow.current_classification}
            </span>
          )}
        </div>

        {error && (
          <div className="mb-3 p-3 rounded-xl bg-red-50 border border-red-200 text-[#DC2626] text-xs flex items-start gap-2">
            <AlertCircle size={15} className="shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <div className="flex-1 overflow-y-auto space-y-4 pr-2 py-2">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center px-4">
              <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-[#EEF0FF] to-indigo-100 border border-indigo-200 flex items-center justify-center mb-4 shadow-sm shadow-indigo-500/10">
                <Bot className="text-[#4F46E5]" size={28} />
              </div>
              <h3 className="font-semibold text-lg text-[#111827]">
                How can I help you?
              </h3>
              <p className="text-[#6B7280] mt-1.5 text-sm max-w-sm leading-relaxed">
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
                  className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                    msg.sender === "user"
                      ? "bg-gradient-to-r from-[#4F46E5] to-[#7C3AED] text-white shadow-sm shadow-indigo-500/20"
                      : "bg-[#EEF0FF]/80 border border-indigo-200/70 text-[#111827]"
                  }`}
                >
                  <div
                    className={`flex items-center gap-1.5 text-[11px] font-medium mb-1 ${
                      msg.sender === "user"
                        ? "text-indigo-100"
                        : "text-[#4F46E5]"
                    }`}
                  >
                    {msg.sender === "user" ? (
                      <User size={12} />
                    ) : (
                      <Bot size={12} />
                    )}
                    <span className="capitalize">
                      {msg.sender === "user" ? "user" : "ResolveAI"}
                    </span>
                  </div>
                  <p className="whitespace-pre-wrap">{msg.content}</p>
                </div>
              </div>
            ))
          )}

          {sending && (
            <div className="flex items-center gap-2 text-xs text-[#4F46E5] bg-[#EEF0FF] border border-indigo-200/80 px-3.5 py-2.5 rounded-xl w-fit font-medium">
              <Loader2 size={14} className="animate-spin" />
              Analyzing requirements with Gemini...
            </div>
          )}
        </div>

        <form
          onSubmit={handleSend}
          className="flex gap-2.5 bg-[#F5F6FC] border border-[#E5E7EB] focus-within:border-[#4F46E5] focus-within:ring-2 focus-within:ring-[#4F46E5]/20 rounded-xl p-2 mt-4 transition-all"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={sending}
            placeholder="Describe your problem or answer the question..."
            className="flex-1 bg-transparent outline-none text-sm text-[#111827] placeholder-[#6B7280] px-2 disabled:opacity-60"
          />
          <button
            type="submit"
            disabled={!input.trim() || sending}
            className="saas-btn-primary p-2.5 rounded-lg"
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
      <div className="xl:col-span-4 saas-ai-card p-5 overflow-y-auto max-h-[680px] space-y-5">
        <div className="flex items-center gap-2.5 border-b border-indigo-200/70 pb-3">
          <div className="w-8 h-8 rounded-lg bg-white border border-indigo-200 flex items-center justify-center">
            <Sparkles size={16} className="text-[#4F46E5]" />
          </div>
          <div>
            <h3 className="font-semibold text-[#111827]">AI Analysis</h3>
            <p className="text-[11px] text-[#6B7280]">
              Orchestrator state & structured reasoning
            </p>
          </div>
        </div>

        {!workflow ? (
          <div className="bg-white/80 border border-indigo-100 rounded-xl p-4">
            <p className="text-xs text-[#6B7280] leading-relaxed">
              Send a message to see live requirement completeness, confirmed facts,
              and AI classification reasoning.
            </p>
          </div>
        ) : (
          <>
            <div className="bg-white rounded-xl border border-indigo-100 p-4 space-y-3">
              <div className="flex justify-between items-center text-xs">
                <span className="text-[#6B7280] font-medium">Workflow Stage</span>
                <span className="font-semibold px-2.5 py-0.5 rounded-full bg-[#EEF0FF] text-[#4F46E5] border border-indigo-200">
                  {workflow.workflow_stage}
                </span>
              </div>

              <div>
                <div className="flex justify-between text-xs mb-1.5">
                  <span className="text-[#6B7280] font-medium">
                    Requirement Completeness
                  </span>
                  <span className="font-bold text-[#4F46E5]">
                    {completeness}%
                  </span>
                </div>
                <div className="w-full h-2.5 bg-[#EEF0FF] rounded-full overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-[#4F46E5] to-[#7C3AED] transition-all rounded-full"
                    style={{ width: `${completeness}%` }}
                  />
                </div>
              </div>
            </div>

            {workflow.current_classification && (
              <div className="p-4 rounded-xl bg-white border border-indigo-200/80 space-y-2 shadow-2xs">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold uppercase tracking-wide text-[#4F46E5]">
                    {workflow.current_classification}
                  </span>
                  {workflow.classification_confidence != null && (
                    <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-[#EEF0FF] text-[#4F46E5]">
                      Confidence:{" "}
                      {Math.round(workflow.classification_confidence * 100)}%
                    </span>
                  )}
                </div>
                {workflow.classification_reasoning && (
                  <p className="text-xs text-[#6B7280] leading-relaxed">
                    {workflow.classification_reasoning}
                  </p>
                )}
                {workflow.next_action && (
                  <p className="text-xs font-semibold text-[#111827] pt-2 border-t border-[#E5E7EB]">
                    Next Action: {workflow.next_action}
                  </p>
                )}
              </div>
            )}

            {knownFacts.length > 0 && (
              <div className="bg-white rounded-xl border border-emerald-200/80 p-3.5">
                <h4 className="text-xs font-semibold text-[#16A34A] flex items-center gap-1.5 mb-2">
                  <CheckCircle2 size={14} />
                  Confirmed Facts
                </h4>
                <ul className="space-y-1 text-xs text-[#111827] list-disc pl-4">
                  {knownFacts.map((fact, idx) => (
                    <li key={idx}>{fact}</li>
                  ))}
                </ul>
              </div>
            )}

            {assumptions.length > 0 && (
              <div className="bg-white rounded-xl border border-amber-200/80 p-3.5">
                <h4 className="text-xs font-semibold text-[#D97706] flex items-center gap-1.5 mb-2">
                  <HelpCircle size={14} />
                  Unconfirmed Assumptions
                </h4>
                <ul className="space-y-1 text-xs text-[#111827] list-disc pl-4">
                  {assumptions.map((a, idx) => (
                    <li key={idx}>{a}</li>
                  ))}
                </ul>
              </div>
            )}

            {missingInfo.length > 0 && (
              <div className="bg-white rounded-xl border border-[#E5E7EB] p-3.5">
                <h4 className="text-xs font-semibold text-[#111827] mb-2">
                  Missing Information
                </h4>
                <ul className="space-y-1 text-xs text-[#6B7280] list-disc pl-4">
                  {missingInfo.map((m, idx) => (
                    <li key={idx}>{m}</li>
                  ))}
                </ul>
              </div>
            )}

            {history.length > 0 && (
              <div className="bg-white rounded-xl border border-[#E5E7EB] p-3.5">
                <h4 className="text-xs font-semibold text-[#111827] flex items-center gap-1.5 mb-2">
                  <History size={14} className="text-[#4F46E5]" />
                  Classification History
                </h4>
                <div className="space-y-2">
                  {history.map((h) => (
                    <div
                      key={h.id}
                      className="text-xs p-2.5 rounded-lg bg-[#F5F6FC] border border-[#E5E7EB]"
                    >
                      <p className="font-semibold text-[#4F46E5]">
                        {h.previous_category
                          ? `${h.previous_category} -> ${h.new_category}`
                          : h.new_category}
                      </p>
                      <p className="text-[#6B7280] mt-0.5">{h.reason}</p>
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
