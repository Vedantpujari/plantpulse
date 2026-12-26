import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Check, Info, RefreshCw, Wrench, XCircle } from "lucide-react";
import { apiRequest, buildQuery } from "../api/client";
import type { Anomaly, User } from "../types";
import { useAuth } from "../context/AuthContext";
import { SeverityBadge, SimulatedBadge, StatusBadge } from "../components/Badges";
import { EmptyState, ErrorState, LoadingState } from "../components/States";

export const AnomaliesPage: React.FC = () => {
  const { canManageMaintenance } = useAuth();
  const [anomalies, setAnomalies] = useState<Anomaly[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [severityFilter, setSeverityFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [woTarget, setWoTarget] = useState<Anomaly | null>(null);
  const [assigneeId, setAssigneeId] = useState<string>("");
  const [woNotes, setWoNotes] = useState("");

  const load = () => {
    setLoading(true);
    setError(null);
    const qs = buildQuery({ status: statusFilter || undefined, severity: severityFilter || undefined });
    Promise.all([
      apiRequest<Anomaly[]>(`/api/anomalies${qs}`),
      apiRequest<User[]>("/api/auth/users"),
    ])
      .then(([an, us]) => {
        setAnomalies(an);
        setUsers(us);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load anomalies."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [statusFilter, severityFilter]);

  const runScan = async () => {
    setScanning(true);
    setNotice(null);
    try {
      const res = await apiRequest<{ created: number; machines_evaluated: number; window_start: string; window_end: string }>(
        "/api/anomalies/detect?lookback_days=3",
        { method: "POST" }
      );
      setNotice(
        `Scan complete across ${res.machines_evaluated} machines (${res.window_start}..${res.window_end}): ${res.created} new alert(s).`
      );
      load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Scan failed.");
    } finally {
      setScanning(false);
    }
  };

  const updateStatus = async (id: number, status: string) => {
    try {
      await apiRequest(`/api/anomalies/${id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Status update failed.");
    }
  };

  const submitCreateWO = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!woTarget) return;
    try {
      const wo = await apiRequest<{ wo_number: string }>(`/api/anomalies/${woTarget.id}/create-work-order`, {
        method: "POST",
        body: JSON.stringify({
          assigned_to_id: assigneeId ? Number(assigneeId) : null,
          notes: woNotes || null,
        }),
      });
      setNotice(`Created work order ${wo.wo_number} linked to anomaly #${woTarget.id}.`);
      setWoTarget(null);
      setAssigneeId("");
      setWoNotes("");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create work order.");
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-[#eef2f6]">Explainable Alerts</h1>
          <p className="text-xs text-[#9aa7b8]">
            Transparent rule + statistical baseline diagnostics (no black-box ML claims). Every alert shows formula, baseline, evidence & suggested check.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-md border border-[#24303f] bg-[#121820] px-2.5 py-1.5 text-xs text-[#eef2f6]"
          >
            <option value="">All Statuses</option>
            <option value="open">Open</option>
            <option value="acknowledged">Acknowledged</option>
            <option value="work_order_created">WO Created</option>
            <option value="resolved">Resolved</option>
            <option value="dismissed">Dismissed</option>
          </select>
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="rounded-md border border-[#24303f] bg-[#121820] px-2.5 py-1.5 text-xs text-[#eef2f6]"
          >
            <option value="">All Severities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
          <button
            onClick={runScan}
            disabled={scanning}
            className="inline-flex items-center gap-1.5 rounded-md bg-teal-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-teal-500 disabled:opacity-60"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${scanning ? "animate-spin" : ""}`} />
            {scanning ? "Scanning..." : "Run Diagnostic Scan"}
          </button>
        </div>
      </div>

      {notice && (
        <div className="rounded-md border border-teal-500/30 bg-teal-500/10 px-3.5 py-2 text-xs text-teal-200">
          {notice}
        </div>
      )}
      {error && <ErrorState message={error} onRetry={load} />}

      {loading ? (
        <LoadingState label="Loading explainable diagnostics..." />
      ) : anomalies.length === 0 ? (
        <EmptyState title="No anomalies match filters" description="Run a diagnostic scan or relax your status/severity filter." />
      ) : (
        <div className="space-y-3">
          {anomalies.map((a) => (
            <div key={a.id} className="rounded-lg border border-[#24303f] bg-[#121820] p-4">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <Link to={`/machines/${a.machine_id}`} className="font-mono text-sm font-semibold text-teal-300 hover:underline">
                      {a.machine_code}
                    </Link>
                    <span className="text-sm font-semibold text-[#eef2f6]">
                      {a.anomaly_type.replace(/_/g, " ").toUpperCase()}
                    </span>
                    <SeverityBadge severity={a.severity} />
                    <StatusBadge status={a.status} />
                    {a.is_simulated && <SimulatedBadge compact />}
                  </div>
                  <p className="mt-1 text-xs text-[#9aa7b8]">
                    Window: <span className="font-mono">{a.window_start} → {a.window_end}</span> · {a.metric_name}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  {a.linked_wo_number ? (
                    <Link
                      to="/maintenance"
                      className="rounded border border-teal-500/40 bg-teal-500/12 px-2.5 py-1 font-mono text-xs text-teal-300 hover:bg-teal-500/20"
                    >
                      {a.linked_wo_number}
                    </Link>
                  ) : (
                    canManageMaintenance &&
                    a.status !== "resolved" &&
                    a.status !== "dismissed" && (
                      <button
                        onClick={() => setWoTarget(a)}
                        className="inline-flex items-center gap-1 rounded bg-teal-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-teal-500"
                      >
                        <Wrench className="h-3 w-3" /> Create Work Order
                      </button>
                    )
                  )}
                  {a.status === "open" && (
                    <button
                      onClick={() => updateStatus(a.id, "acknowledged")}
                      className="inline-flex items-center gap-1 rounded border border-[#24303f] bg-[#18202b] px-2.5 py-1 text-xs text-[#eef2f6] hover:border-sky-500/40"
                    >
                      <Check className="h-3 w-3" /> Acknowledge
                    </button>
                  )}
                  {a.status !== "dismissed" && a.status !== "resolved" && (
                    <button
                      onClick={() => updateStatus(a.id, "dismissed")}
                      className="inline-flex items-center gap-1 rounded border border-[#24303f] bg-[#18202b] px-2 py-1 text-xs text-[#9aa7b8] hover:text-red-300"
                    >
                      <XCircle className="h-3 w-3" /> Dismiss
                    </button>
                  )}
                </div>
              </div>

              <p className="mt-3 text-sm text-[#eef2f6]">{a.explanation}</p>

              {/* Quantitative proof bar */}
              <div className="mt-3 grid grid-cols-2 gap-2 rounded-md border border-[#24303f] bg-[#0e1319] p-3 font-mono text-xs tabular-nums sm:grid-cols-5">
                <div>
                  <div className="text-[10px] font-sans uppercase text-[#6e7d91]">Observed</div>
                  <div className="font-semibold text-red-400">{a.observed_value}</div>
                </div>
                <div>
                  <div className="text-[10px] font-sans uppercase text-[#6e7d91]">Baseline</div>
                  <div className="text-[#eef2f6]">{a.expected_baseline}</div>
                </div>
                <div>
                  <div className="text-[10px] font-sans uppercase text-[#6e7d91]">Threshold</div>
                  <div className="text-amber-300">{a.threshold_value}</div>
                </div>
                <div>
                  <div className="text-[10px] font-sans uppercase text-[#6e7d91]">Deviation</div>
                  <div className="text-[#eef2f6]">{a.deviation_pct > 0 ? `+${a.deviation_pct}%` : `${a.deviation_pct}%`}</div>
                </div>
                <div>
                  <div className="text-[10px] font-sans uppercase text-[#6e7d91]">z-score</div>
                  <div className="text-sky-300">{a.z_score !== null ? a.z_score : "Rule-only"}</div>
                </div>
              </div>

              <div className="mt-3 grid grid-cols-1 gap-2 text-xs md:grid-cols-2">
                <div className="rounded border border-[#24303f] bg-[#161e28] p-2.5">
                  <div className="mb-1 flex items-center gap-1 font-medium text-[#9aa7b8]">
                    <Info className="h-3.5 w-3.5 text-teal-400" /> Formula & Data Quality
                  </div>
                  <p className="font-mono text-[11px] text-[#eef2f6]">{a.formula_used}</p>
                  <p className="mt-1 text-[11px] text-[#9aa7b8]">{a.data_quality_note}</p>
                </div>
                <div className="rounded border border-teal-500/20 bg-teal-500/5 p-2.5">
                  <div className="mb-1 font-medium text-teal-300">Suggested Inspection Action</div>
                  <p className="text-[#eef2f6]">{a.suggested_action}</p>
                </div>
              </div>

              {a.evidence && Object.keys(a.evidence).length > 0 && (
                <div className="mt-2.5 flex flex-wrap items-center gap-1.5 text-[11px]">
                  <span className="font-medium uppercase tracking-wider text-[#6e7d91]">Correlated Evidence:</span>
                  {Object.entries(a.evidence).map(([k, v]) => (
                    <span
                      key={k}
                      className="rounded border border-[#24303f] bg-[#0e1319] px-2 py-0.5 font-mono text-[#9aa7b8]"
                    >
                      {k.replace(/_/g, " ")}:{" "}
                      <span className="text-[#eef2f6]">
                        {Array.isArray(v)
                          ? v.map((item) => (Array.isArray(item) ? `${item[0]} (${item[1]})` : String(item))).join(", ") || "none"
                          : String(v)}
                      </span>
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Modal: Convert Anomaly -> Work Order */}
      {woTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <form onSubmit={submitCreateWO} className="w-full max-w-md rounded-lg border border-[#334356] bg-[#121820] p-5 space-y-4">
            <h2 className="text-base font-semibold text-[#eef2f6]">
              Create Work Order from Alert
            </h2>
            <p className="text-xs text-[#9aa7b8]">
              <span className="font-mono font-semibold text-teal-300">{woTarget.machine_code}</span> — {woTarget.explanation}
            </p>
            <div>
              <label className="mb-1 block text-xs text-[#9aa7b8]">Assign Technician</label>
              <select
                value={assigneeId}
                onChange={(e) => setAssigneeId(e.target.value)}
                className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-3 py-2 text-xs text-[#eef2f6]"
              >
                <option value="">Unassigned (Open)</option>
                {users.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.full_name} ({u.role.replace(/_/g, " ")})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs text-[#9aa7b8]">Triage Notes (Optional)</label>
              <textarea
                value={woNotes}
                onChange={(e) => setWoNotes(e.target.value)}
                rows={3}
                className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-3 py-2 text-xs text-[#eef2f6]"
                placeholder="Spare tooling required, shift handover instructions..."
              />
            </div>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setWoTarget(null)}
                className="rounded border border-[#24303f] px-3 py-1.5 text-xs text-[#9aa7b8]"
              >
                Cancel
              </button>
              <button type="submit" className="rounded bg-teal-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-teal-500">
                Create Work Order
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
