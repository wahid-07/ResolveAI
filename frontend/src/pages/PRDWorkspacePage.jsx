import { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  FileText,
  GitBranch,
  Lightbulb,
  Loader2,
  Plus,
  Scale,
  Sparkles,
  Ticket,
  Users,
} from "lucide-react";
import { prdAPI } from "../services/api";
import { useAuth } from "../context/AuthContext";

function prdStatusBadge(status) {
  switch (status) {
    case "approved":
      return "bg-emerald-50 text-[#16A34A] border-emerald-200";
    case "rejected":
    case "changes_requested":
      return "bg-red-50 text-[#DC2626] border-red-200";
    case "in_review":
    case "pending":
      return "bg-amber-50 text-[#D97706] border-amber-200";
    default:
      return "bg-[#EEF0FF] text-[#4F46E5] border-indigo-200";
  }
}

export default function PRDWorkspacePage() {
  const { user } = useAuth();
  const [prds, setPrds] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [detail, setDetail] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [showNew, setShowNew] = useState(false);
  const [title, setTitle] = useState("");
  const [businessProblem, setBusinessProblem] = useState("");
  const [challengeInput, setChallengeInput] = useState("");

  const loadList = async () => {
    setLoading(true);
    try {
      const res = await prdAPI.list();
      setPrds(res.data);
      if (res.data.length > 0 && !selectedId) {
        setSelectedId(res.data[0].id);
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load PRDs");
    } finally {
      setLoading(false);
    }
  };

  const loadDetail = async (id) => {
    if (!id) {
      setDetail(null);
      return;
    }
    try {
      const res = await prdAPI.get(id);
      setDetail(res.data);
    } catch {
      setDetail(null);
    }
  };

  useEffect(() => {
    loadList();
  }, []);

  useEffect(() => {
    loadDetail(selectedId);
  }, [selectedId]);

  const handleCreate = async (e) => {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const res = await prdAPI.create({
        title,
        business_problem: businessProblem,
      });
      setTitle("");
      setBusinessProblem("");
      setShowNew(false);
      setSelectedId(res.data.prd.id);
      setDetail(res.data);
      await loadList();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to create PRD");
    } finally {
      setBusy(false);
    }
  };

  const runAction = async (fn) => {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const res = await fn();
      if (res?.data?.prd) {
        setDetail(res.data);
        await loadList();
      } else if (selectedId) {
        await loadDetail(selectedId);
      }
    } catch (err) {
      setError(err.response?.data?.detail || "PRD action failed");
    } finally {
      setBusy(false);
    }
  };

  const prd = detail?.prd;
  const doc = detail?.latest_version?.document || {};
  const businessAnalysis = doc.business_analysis;
  const solutionChallenge = doc.solution_challenge;
  const stakeholders = detail?.stakeholders || [];
  const conflicts = detail?.conflicts || [];
  const decisions = detail?.decisions || [];
  const tickets = detail?.tickets || [];
  const myStakeholder = stakeholders.find((s) => s.user_id === user?.id);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h3 className="text-xl font-bold text-[#111827] tracking-tight">
            Product Requirement Management
          </h3>
          <p className="text-xs sm:text-sm text-[#6B7280] mt-0.5">
            Business analysis, solution challenging, versioned PRDs, stakeholder
            conflicts & linked engineering tickets.
          </p>
        </div>
        <button
          onClick={() => setShowNew((v) => !v)}
          className="saas-btn-primary"
        >
          <Plus size={16} />
          {showNew ? "Cancel" : "New PRD"}
        </button>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-[#DC2626] text-sm">
          {error}
        </div>
      )}

      {showNew && (
        <form onSubmit={handleCreate} className="saas-card p-6 space-y-4">
          <h4 className="font-semibold text-[#111827]">Create Draft PRD</h4>
          <input
            required
            minLength={3}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="PRD Title (e.g. Agent Productivity & Call Assistance)"
            className="saas-input"
          />
          <textarea
            required
            minLength={5}
            rows={3}
            value={businessProblem}
            onChange={(e) => setBusinessProblem(e.target.value)}
            placeholder="Describe the business problem..."
            className="saas-input"
          />
          <button type="submit" disabled={busy} className="saas-btn-primary">
            {busy ? "Creating..." : "Create Draft PRD"}
          </button>
        </form>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* PRD List */}
        <div className="saas-card p-4 space-y-2 h-fit">
          <p className="font-semibold text-sm text-[#111827] border-b border-[#E5E7EB] pb-2.5">
            PRDs ({prds.length})
          </p>
          {loading ? (
            <p className="text-xs text-[#6B7280] py-2">Loading...</p>
          ) : prds.length === 0 ? (
            <p className="text-xs text-[#6B7280] py-2">
              No PRDs yet. Create one to start product analysis.
            </p>
          ) : (
            <div className="space-y-1.5">
              {prds.map((p) => (
                <button
                  key={p.id}
                  onClick={() => setSelectedId(p.id)}
                  className={`w-full text-left p-3 rounded-xl text-xs transition-all cursor-pointer ${
                    selectedId === p.id
                      ? "bg-[#EEF0FF] text-[#4F46E5] font-semibold border border-indigo-200/80"
                      : "hover:bg-[#F5F6FC] text-[#111827] border border-transparent"
                  }`}
                >
                  <p className="truncate font-medium">{p.title}</p>
                  <div className="flex items-center justify-between mt-1.5">
                    <span className="text-[11px] text-[#6B7280]">
                      v{p.current_version}
                    </span>
                    <span
                      className={`px-2 py-0.5 text-[10px] rounded-full border uppercase font-semibold ${prdStatusBadge(
                        p.status
                      )}`}
                    >
                      {p.status}
                    </span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* PRD Workspace Detail */}
        <div className="lg:col-span-3 saas-card p-6 space-y-6">
          {!prd ? (
            <div className="py-12 text-center">
              <p className="text-sm text-[#6B7280]">
                Select a PRD or create a new one.
              </p>
            </div>
          ) : (
            <>
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#E5E7EB] pb-4">
                <div>
                  <div className="flex items-center gap-2.5">
                    <div className="w-8 h-8 rounded-lg bg-[#EEF0FF] text-[#4F46E5] flex items-center justify-center">
                      <FileText size={16} />
                    </div>
                    <h4 className="text-xl font-bold text-[#111827]">
                      {prd.title}
                    </h4>
                  </div>
                  <div className="flex items-center gap-2 mt-2 text-xs text-[#6B7280]">
                    <span>Version {prd.current_version}</span>
                    <span>·</span>
                    <span
                      className={`px-2.5 py-0.5 rounded-full border font-semibold uppercase text-[11px] ${prdStatusBadge(
                        prd.status
                      )}`}
                    >
                      {prd.status}
                    </span>
                  </div>
                </div>

                <div className="flex flex-wrap gap-2">
                  <button
                    disabled={busy}
                    onClick={() => runAction(() => prdAPI.analyze(prd.id))}
                    className="bg-[#111827] hover:bg-slate-800 text-white px-3.5 py-2 rounded-xl text-xs font-medium flex items-center gap-1.5 transition-colors cursor-pointer disabled:opacity-50"
                  >
                    {busy ? (
                      <Loader2 size={13} className="animate-spin" />
                    ) : (
                      <Lightbulb size={13} />
                    )}
                    Analyze Problem
                  </button>
                  <button
                    disabled={busy}
                    onClick={() => runAction(() => prdAPI.generatePrd(prd.id))}
                    className="saas-btn-primary px-3.5 py-2 text-xs"
                  >
                    <Sparkles size={13} />
                    Generate PRD
                  </button>
                  {prd.status === "approved" && (
                    <button
                      disabled={busy}
                      onClick={() =>
                        runAction(() => prdAPI.generateTickets(prd.id))
                      }
                      className="bg-[#16A34A] hover:bg-emerald-700 text-white px-3.5 py-2 rounded-xl text-xs font-medium flex items-center gap-1.5 transition-colors cursor-pointer disabled:opacity-50"
                    >
                      <Ticket size={13} />
                      Generate Tickets
                    </button>
                  )}
                </div>
              </div>

              <div className="p-4 rounded-xl bg-[#F5F6FC] border border-[#E5E7EB] text-sm text-[#111827]">
                <span className="font-semibold text-[#4F46E5]">
                  Business Problem:{" "}
                </span>
                {prd.business_problem}
              </div>

              {/* Challenge Solution */}
              <div className="flex flex-col sm:flex-row gap-2.5">
                <input
                  value={challengeInput}
                  onChange={(e) => setChallengeInput(e.target.value)}
                  placeholder="Proposed solution to challenge (e.g. Build an AI chatbot)..."
                  className="saas-input flex-1 py-2 text-xs"
                />
                <button
                  disabled={busy || !challengeInput.trim()}
                  onClick={() =>
                    runAction(() =>
                      prdAPI.challengeSolution(prd.id, challengeInput.trim())
                    )
                  }
                  className="saas-btn-secondary px-4 py-2 text-xs shrink-0"
                >
                  Challenge Solution
                </button>
              </div>

              {businessAnalysis && (
                <div className="saas-ai-card p-4 text-xs space-y-2.5">
                  <div className="flex items-center justify-between">
                    <p className="font-semibold text-[#111827] flex items-center gap-1.5">
                      <Sparkles size={14} className="text-[#4F46E5]" />
                      Business Analysis
                    </p>
                    <span className="px-2.5 py-0.5 rounded-full bg-white border border-indigo-200 text-[#4F46E5] font-semibold">
                      Confidence:{" "}
                      {Math.round((businessAnalysis.confidence || 0) * 100)}%
                    </span>
                  </div>
                  {businessAnalysis.confirmed_facts?.length > 0 && (
                    <p className="text-[#111827]">
                      <span className="font-semibold text-[#16A34A]">
                        Confirmed Facts:{" "}
                      </span>
                      {businessAnalysis.confirmed_facts.join(" · ")}
                    </p>
                  )}
                  {businessAnalysis.assumptions?.length > 0 && (
                    <p className="text-[#111827]">
                      <span className="font-semibold text-[#D97706]">
                        Assumptions:{" "}
                      </span>
                      {businessAnalysis.assumptions.join(" · ")}
                    </p>
                  )}
                  {businessAnalysis.missing_information?.length > 0 && (
                    <p className="text-[#6B7280]">
                      <span className="font-semibold text-[#111827]">
                        Missing Info:{" "}
                      </span>
                      {businessAnalysis.missing_information.join(" · ")}
                    </p>
                  )}
                </div>
              )}

              {solutionChallenge && (
                <div className="saas-ai-card p-4 text-xs space-y-2.5">
                  <p className="font-semibold text-[#111827]">
                    Solution Challenge & Alternatives
                  </p>
                  <p className="text-[#6B7280] leading-relaxed">
                    {solutionChallenge.trade_off_summary}
                  </p>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                    {solutionChallenge.alternatives?.map((alt, idx) => (
                      <div
                        key={idx}
                        className="p-3 bg-white rounded-xl border border-indigo-100"
                      >
                        <span className="font-semibold text-[#4F46E5]">
                          {alt.solution_name}:{" "}
                        </span>
                        <span className="text-[#111827]">{alt.description}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {doc.functional_requirements?.length > 0 && (
                <div className="space-y-2 text-xs">
                  <h5 className="font-semibold text-[#111827]">
                    Functional Requirements (
                    {doc.functional_requirements.length})
                  </h5>
                  <div className="space-y-2">
                    {doc.functional_requirements.map((r, i) => (
                      <div
                        key={i}
                        className="p-3 rounded-xl border border-[#E5E7EB] bg-white hover:border-indigo-200 transition-colors"
                      >
                        <span className="font-semibold text-[#4F46E5]">
                          {r.req_key}:{" "}
                        </span>
                        <span className="text-[#111827]">{r.description}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {doc.acceptance_criteria?.length > 0 && (
                <div className="space-y-2 text-xs">
                  <h5 className="font-semibold text-[#111827]">
                    Acceptance Criteria (Given / When / Then)
                  </h5>
                  <div className="space-y-2">
                    {doc.acceptance_criteria.map((ac, i) => (
                      <div
                        key={i}
                        className="p-3 rounded-xl bg-[#F5F6FC] border border-[#E5E7EB]"
                      >
                        <span className="font-semibold text-[#4F46E5]">
                          {ac.req_key} ({ac.case_type}):{" "}
                        </span>
                        <span className="text-[#111827]">
                          Given {ac.given}, When {ac.when}, Then {ac.then}.
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {doc.success_metrics?.length > 0 && (
                <div className="space-y-2 text-xs">
                  <h5 className="font-semibold text-[#111827]">
                    Success Metrics
                  </h5>
                  <div className="space-y-2">
                    {doc.success_metrics.map((m, i) => (
                      <div
                        key={i}
                        className="p-3 rounded-xl border border-[#E5E7EB] bg-white hover:border-indigo-200 transition-colors"
                      >
                        <span className="font-semibold text-[#111827]">
                          {m.metric_name} ({m.metric_type}):{" "}
                        </span>
                        <span className="text-[#6B7280]">
                          {m.measurement_method} · Baseline: {m.baseline_value} ·
                          Target: {m.target_value}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Stakeholders */}
              <div className="border-t border-[#E5E7EB] pt-5 space-y-2.5 text-xs">
                <h5 className="font-semibold text-[#111827] flex items-center gap-1.5">
                  <Users size={14} className="text-[#4F46E5]" /> Stakeholders (
                  {stakeholders.length})
                </h5>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {stakeholders.map((s) => (
                    <div
                      key={s.id}
                      className="flex justify-between items-center p-3 bg-[#F5F6FC] rounded-xl border border-[#E5E7EB]"
                    >
                      <span className="font-medium text-[#111827]">
                        {s.stakeholder_role}
                      </span>
                      <span
                        className={`uppercase font-semibold px-2 py-0.5 rounded-full border text-[10px] ${prdStatusBadge(
                          s.approval_status
                        )}`}
                      >
                        {s.approval_status}
                      </span>
                    </div>
                  ))}
                </div>
                {myStakeholder && myStakeholder.approval_status === "pending" && (
                  <div className="flex gap-2.5 pt-2">
                    <button
                      disabled={busy}
                      onClick={() =>
                        runAction(() =>
                          prdAPI.submitReview(prd.id, "approved", "Approved")
                        )
                      }
                      className="bg-[#16A34A] hover:bg-emerald-700 text-white px-3.5 py-2 rounded-xl font-medium flex items-center gap-1.5 transition-colors cursor-pointer"
                    >
                      <CheckCircle2 size={13} /> Approve PRD
                    </button>
                    <button
                      disabled={busy}
                      onClick={() =>
                        runAction(() =>
                          prdAPI.submitReview(
                            prd.id,
                            "changes_requested",
                            "Needs clarification"
                          )
                        )
                      }
                      className="bg-[#D97706] hover:bg-amber-700 text-white px-3.5 py-2 rounded-xl font-medium transition-colors cursor-pointer"
                    >
                      Request Changes
                    </button>
                  </div>
                )}
              </div>

              {/* Conflicts */}
              {conflicts.length > 0 && (
                <div className="border-t border-[#E5E7EB] pt-5 space-y-2.5 text-xs">
                  <h5 className="font-semibold flex items-center gap-1.5 text-[#D97706]">
                    <Scale size={14} /> Stakeholder Conflicts ({conflicts.length})
                  </h5>
                  {conflicts.map((c) => (
                    <div
                      key={c.id}
                      className="p-4 rounded-xl border border-amber-200 bg-amber-50/60 space-y-3"
                    >
                      <div className="flex justify-between font-semibold text-[#111827]">
                        <span>{c.conflict_type}</span>
                        <span className="uppercase text-[#D97706]">
                          {c.status}
                        </span>
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                        <div className="p-3 bg-white rounded-xl border border-amber-200/80">
                          <p className="font-semibold text-[#4F46E5] mb-1">
                            {c.stakeholder_a}
                          </p>
                          <p className="text-[#111827]">{c.requirement_a}</p>
                        </div>
                        <div className="p-3 bg-white rounded-xl border border-amber-200/80">
                          <p className="font-semibold text-[#7C3AED] mb-1">
                            {c.stakeholder_b}
                          </p>
                          <p className="text-[#111827]">{c.requirement_b}</p>
                        </div>
                      </div>
                      {c.status !== "resolved" && c.resolution_options?.[0] && (
                        <button
                          disabled={busy}
                          onClick={() =>
                            runAction(() =>
                              prdAPI.resolveConflict(c.id, {
                                selected_resolution:
                                  c.resolution_options[0].option_title,
                                rationale: "Resolved via stakeholder decision",
                              })
                            )
                          }
                          className="bg-[#111827] hover:bg-slate-800 text-white px-3.5 py-2 rounded-xl text-xs font-medium cursor-pointer"
                        >
                          Resolve with: {c.resolution_options[0].option_title}
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}

              {/* Decisions, Versions & Tickets */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 border-t border-[#E5E7EB] pt-5 text-xs">
                <div className="p-3.5 rounded-xl bg-[#F5F6FC] border border-[#E5E7EB]">
                  <h5 className="font-semibold text-[#111827] flex items-center gap-1.5 mb-2">
                    <GitBranch size={13} className="text-[#4F46E5]" /> Versions (
                    {detail?.versions?.length || 0})
                  </h5>
                  <div className="space-y-1">
                    {detail?.versions?.map((v) => (
                      <p key={v.id} className="text-[#6B7280]">
                        <span className="font-semibold text-[#111827]">
                          v{v.version_number}:
                        </span>{" "}
                        {v.change_summary}
                      </p>
                    ))}
                  </div>
                </div>
                <div className="p-3.5 rounded-xl bg-[#F5F6FC] border border-[#E5E7EB]">
                  <h5 className="font-semibold text-[#111827] flex items-center gap-1.5 mb-2">
                    <AlertTriangle size={13} className="text-[#D97706]" />{" "}
                    Decisions ({decisions.length})
                  </h5>
                  <div className="space-y-1">
                    {decisions.map((d) => (
                      <p key={d.id} className="text-[#6B7280]">
                        {d.decision} ({d.decision_owner})
                      </p>
                    ))}
                  </div>
                </div>
                <div className="p-3.5 rounded-xl bg-[#F5F6FC] border border-[#E5E7EB]">
                  <h5 className="font-semibold text-[#111827] flex items-center gap-1.5 mb-2">
                    <Ticket size={13} className="text-[#16A34A]" /> Tickets (
                    {tickets.length})
                  </h5>
                  <div className="space-y-1">
                    {tickets.map((t) => (
                      <p key={t.id} className="text-[#6B7280]">
                        [{t.ticket_type}] {t.requirement_key}
                      </p>
                    ))}
                  </div>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
