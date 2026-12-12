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
  Ticket,
  Users,
} from "lucide-react";
import { prdAPI } from "../services/api";
import { useAuth } from "../context/AuthContext";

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
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">
            Product Requirement Management
          </h3>
          <p className="text-xs text-slate-500">
            Business analysis, solution challenging, versioned PRDs, stakeholder
            conflicts & linked engineering tickets.
          </p>
        </div>
        <button
          onClick={() => setShowNew((v) => !v)}
          className="bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 hover:bg-blue-700 cursor-pointer"
        >
          <Plus size={16} />
          {showNew ? "Cancel" : "New PRD"}
        </button>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      {showNew && (
        <form
          onSubmit={handleCreate}
          className="bg-white border rounded-xl p-5 space-y-4"
        >
          <input
            required
            minLength={3}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="PRD Title (e.g. Agent Productivity & Call Assistance)"
            className="w-full border rounded-lg px-3 py-2 text-sm"
          />
          <textarea
            required
            minLength={5}
            rows={3}
            value={businessProblem}
            onChange={(e) => setBusinessProblem(e.target.value)}
            placeholder="Describe the business problem..."
            className="w-full border rounded-lg px-3 py-2 text-sm"
          />
          <button
            type="submit"
            disabled={busy}
            className="bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium cursor-pointer"
          >
            {busy ? "Creating..." : "Create Draft PRD"}
          </button>
        </form>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* PRD List */}
        <div className="bg-white border rounded-xl p-4 space-y-2">
          <p className="font-semibold text-sm border-b pb-2">PRDs ({prds.length})</p>
          {loading ? (
            <p className="text-xs text-slate-500">Loading...</p>
          ) : prds.length === 0 ? (
            <p className="text-xs text-slate-500">
              No PRDs yet. Create one to start product analysis.
            </p>
          ) : (
            prds.map((p) => (
              <button
                key={p.id}
                onClick={() => setSelectedId(p.id)}
                className={`w-full text-left p-2.5 rounded-lg text-xs cursor-pointer ${
                  selectedId === p.id
                    ? "bg-blue-50 text-blue-700 font-medium"
                    : "hover:bg-slate-50 text-slate-700"
                }`}
              >
                <p className="truncate font-medium">{p.title}</p>
                <p className="text-[11px] opacity-75 mt-0.5">
                  v{p.current_version} · {p.status}
                </p>
              </button>
            ))
          )}
        </div>

        {/* PRD Workspace Detail */}
        <div className="lg:col-span-3 bg-white border rounded-xl p-6 space-y-6">
          {!prd ? (
            <p className="text-sm text-slate-500">
              Select a PRD or create a new one.
            </p>
          ) : (
            <>
              <div className="flex flex-wrap items-start justify-between gap-3 border-b pb-4">
                <div>
                  <div className="flex items-center gap-2">
                    <FileText size={18} className="text-blue-600" />
                    <h4 className="text-xl font-bold text-slate-900">
                      {prd.title}
                    </h4>
                  </div>
                  <p className="text-xs text-slate-500 mt-1">
                    Version {prd.current_version} · Status:{" "}
                    <span className="font-semibold uppercase">{prd.status}</span>
                  </p>
                </div>

                <div className="flex flex-wrap gap-2">
                  <button
                    disabled={busy}
                    onClick={() => runAction(() => prdAPI.analyze(prd.id))}
                    className="bg-slate-900 text-white px-3 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1.5 cursor-pointer disabled:opacity-50"
                  >
                    {busy ? <Loader2 size={13} className="animate-spin" /> : <Lightbulb size={13} />}
                    Analyze Problem
                  </button>
                  <button
                    disabled={busy}
                    onClick={() => runAction(() => prdAPI.generatePrd(prd.id))}
                    className="bg-blue-600 text-white px-3 py-1.5 rounded-lg text-xs font-medium cursor-pointer disabled:opacity-50"
                  >
                    Generate PRD
                  </button>
                  {prd.status === "approved" && (
                    <button
                      disabled={busy}
                      onClick={() => runAction(() => prdAPI.generateTickets(prd.id))}
                      className="bg-emerald-600 text-white px-3 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1 cursor-pointer disabled:opacity-50"
                    >
                      <Ticket size={13} />
                      Generate Tickets
                    </button>
                  )}
                </div>
              </div>

              <div className="text-sm text-slate-700">
                <span className="font-semibold">Business Problem: </span>
                {prd.business_problem}
              </div>

              {/* Challenge Solution */}
              <div className="flex gap-2">
                <input
                  value={challengeInput}
                  onChange={(e) => setChallengeInput(e.target.value)}
                  placeholder="Proposed solution to challenge (e.g. Build an AI chatbot)..."
                  className="flex-1 border rounded-lg px-3 py-1.5 text-xs"
                />
                <button
                  disabled={busy || !challengeInput.trim()}
                  onClick={() =>
                    runAction(() =>
                      prdAPI.challengeSolution(prd.id, challengeInput.trim())
                    )
                  }
                  className="bg-slate-100 text-slate-800 px-3 py-1.5 rounded-lg text-xs font-medium cursor-pointer disabled:opacity-50"
                >
                  Challenge Solution
                </button>
              </div>

              {businessAnalysis && (
                <div className="p-4 rounded-xl bg-slate-50 border text-xs space-y-2">
                  <p className="font-semibold text-slate-900">
                    Business Analysis (Confidence:{" "}
                    {Math.round((businessAnalysis.confidence || 0) * 100)}%)
                  </p>
                  {businessAnalysis.confirmed_facts?.length > 0 && (
                    <p>
                      <span className="font-semibold">Confirmed Facts: </span>
                      {businessAnalysis.confirmed_facts.join(" · ")}
                    </p>
                  )}
                  {businessAnalysis.assumptions?.length > 0 && (
                    <p>
                      <span className="font-semibold">Assumptions: </span>
                      {businessAnalysis.assumptions.join(" · ")}
                    </p>
                  )}
                  {businessAnalysis.missing_information?.length > 0 && (
                    <p>
                      <span className="font-semibold">Missing Info: </span>
                      {businessAnalysis.missing_information.join(" · ")}
                    </p>
                  )}
                </div>
              )}

              {solutionChallenge && (
                <div className="p-4 rounded-xl bg-slate-50 border text-xs space-y-2">
                  <p className="font-semibold text-slate-900">
                    Solution Challenge & Alternatives
                  </p>
                  <p>{solutionChallenge.trade_off_summary}</p>
                  {solutionChallenge.alternatives?.map((alt, idx) => (
                    <div key={idx} className="p-2 bg-white rounded border">
                      <span className="font-semibold">{alt.solution_name}: </span>
                      {alt.description}
                    </div>
                  ))}
                </div>
              )}

              {doc.functional_requirements?.length > 0 && (
                <div className="space-y-2 text-xs">
                  <h5 className="font-semibold text-slate-900">
                    Functional Requirements ({doc.functional_requirements.length})
                  </h5>
                  {doc.functional_requirements.map((r, i) => (
                    <div key={i} className="p-2.5 rounded-lg border">
                      <span className="font-semibold text-blue-700">
                        {r.req_key}:{" "}
                      </span>
                      {r.description}
                    </div>
                  ))}
                </div>
              )}

              {doc.acceptance_criteria?.length > 0 && (
                <div className="space-y-2 text-xs">
                  <h5 className="font-semibold text-slate-900">
                    Acceptance Criteria (Given / When / Then)
                  </h5>
                  {doc.acceptance_criteria.map((ac, i) => (
                    <div key={i} className="p-2.5 rounded-lg bg-slate-50 border">
                      <span className="font-semibold">{ac.req_key} ({ac.case_type}): </span>
                      Given {ac.given}, When {ac.when}, Then {ac.then}.
                    </div>
                  ))}
                </div>
              )}

              {doc.success_metrics?.length > 0 && (
                <div className="space-y-2 text-xs">
                  <h5 className="font-semibold text-slate-900">Success Metrics</h5>
                  {doc.success_metrics.map((m, i) => (
                    <div key={i} className="p-2.5 rounded-lg border">
                      <span className="font-semibold">{m.metric_name} ({m.metric_type}): </span>
                      {m.measurement_method} · Baseline: {m.baseline_value} · Target: {m.target_value}
                    </div>
                  ))}
                </div>
              )}

              {/* Stakeholders */}
              <div className="border-t pt-4 space-y-2 text-xs">
                <h5 className="font-semibold flex items-center gap-1.5">
                  <Users size={14} /> Stakeholders ({stakeholders.length})
                </h5>
                {stakeholders.map((s) => (
                  <div key={s.id} className="flex justify-between p-2 bg-slate-50 rounded border">
                    <span>{s.stakeholder_role}</span>
                    <span className="uppercase font-semibold">{s.approval_status}</span>
                  </div>
                ))}
                {myStakeholder && myStakeholder.approval_status === "pending" && (
                  <div className="flex gap-2 pt-1">
                    <button
                      disabled={busy}
                      onClick={() =>
                        runAction(() => prdAPI.submitReview(prd.id, "approved", "Approved"))
                      }
                      className="bg-emerald-600 text-white px-3 py-1.5 rounded-lg font-medium flex items-center gap-1 cursor-pointer"
                    >
                      <CheckCircle2 size={13} /> Approve PRD
                    </button>
                    <button
                      disabled={busy}
                      onClick={() =>
                        runAction(() =>
                          prdAPI.submitReview(prd.id, "changes_requested", "Needs clarification")
                        )
                      }
                      className="bg-amber-600 text-white px-3 py-1.5 rounded-lg font-medium cursor-pointer"
                    >
                      Request Changes
                    </button>
                  </div>
                )}
              </div>

              {/* Conflicts */}
              {conflicts.length > 0 && (
                <div className="border-t pt-4 space-y-2 text-xs">
                  <h5 className="font-semibold flex items-center gap-1.5 text-amber-800">
                    <Scale size={14} /> Stakeholder Conflicts ({conflicts.length})
                  </h5>
                  {conflicts.map((c) => (
                    <div key={c.id} className="p-3 rounded-xl border bg-amber-50/50 space-y-2">
                      <div className="flex justify-between font-semibold">
                        <span>{c.conflict_type}</span>
                        <span className="uppercase">{c.status}</span>
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                        <div className="p-2 bg-white rounded border">
                          <p className="font-semibold">{c.stakeholder_a}</p>
                          <p>{c.requirement_a}</p>
                        </div>
                        <div className="p-2 bg-white rounded border">
                          <p className="font-semibold">{c.stakeholder_b}</p>
                          <p>{c.requirement_b}</p>
                        </div>
                      </div>
                      {c.status !== "resolved" && c.resolution_options?.[0] && (
                        <button
                          disabled={busy}
                          onClick={() =>
                            runAction(() =>
                              prdAPI.resolveConflict(c.id, {
                                selected_resolution: c.resolution_options[0].option_title,
                                rationale: "Resolved via stakeholder decision",
                              })
                            )
                          }
                          className="bg-slate-900 text-white px-3 py-1 rounded text-xs cursor-pointer"
                        >
                          Resolve with: {c.resolution_options[0].option_title}
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}

              {/* Decisions, Versions & Tickets */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 border-t pt-4 text-xs">
                <div>
                  <h5 className="font-semibold flex items-center gap-1 mb-1.5">
                    <GitBranch size={13} /> Versions ({detail?.versions?.length || 0})
                  </h5>
                  {detail?.versions?.map((v) => (
                    <p key={v.id} className="text-slate-600">
                      v{v.version_number}: {v.change_summary}
                    </p>
                  ))}
                </div>
                <div>
                  <h5 className="font-semibold flex items-center gap-1 mb-1.5">
                    <AlertTriangle size={13} /> Decisions ({decisions.length})
                  </h5>
                  {decisions.map((d) => (
                    <p key={d.id} className="text-slate-600">
                      {d.decision} ({d.decision_owner})
                    </p>
                  ))}
                </div>
                <div>
                  <h5 className="font-semibold flex items-center gap-1 mb-1.5">
                    <Ticket size={13} /> Tickets ({tickets.length})
                  </h5>
                  {tickets.map((t) => (
                    <p key={t.id} className="text-slate-600">
                      [{t.ticket_type}] {t.requirement_key}
                    </p>
                  ))}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
