import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { apiRequest, buildQuery } from "../api/client";
import type { Machine, User, WorkOrder, WorkOrderSummary } from "../types";
import { useAuth } from "../context/AuthContext";
import { SeverityBadge, StatusBadge } from "../components/Badges";
import { KpiCard } from "../components/KpiCard";
import { EmptyState, ErrorState, LoadingState } from "../components/States";

export const MaintenancePage: React.FC = () => {
  const { canManageMaintenance } = useAuth();
  const [wos, setWos] = useState<WorkOrder[]>([]);
  const [summary, setSummary] = useState<WorkOrderSummary | null>(null);
  const [machines, setMachines] = useState<Machine[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showNew, setShowNew] = useState(false);
  const [resolveTarget, setResolveTarget] = useState<WorkOrder | null>(null);
  const [verifyTarget, setVerifyTarget] = useState<WorkOrder | null>(null);

  const [newForm, setNewForm] = useState({
    machine_id: "",
    title: "",
    description: "",
    wo_type: "corrective",
    priority: "medium",
    assigned_to_id: "",
  });
  const [resolveForm, setResolveForm] = useState({
    root_cause_code: "",
    resolution_summary: "",
    spare_parts_note: "",
    downtime_min: "30",
  });
  const [verifyForm, setVerifyForm] = useState({
    post_fix_oee_pct: "78",
    verification_note: "",
  });

  const load = () => {
    setLoading(true);
    setError(null);
    Promise.all([
      apiRequest<WorkOrder[]>(`/api/work-orders${buildQuery({ status: statusFilter || undefined })}`),
      apiRequest<WorkOrderSummary>("/api/work-orders/summary"),
      apiRequest<Machine[]>("/api/machines"),
      apiRequest<User[]>("/api/auth/users"),
    ])
      .then(([woList, sum, mList, uList]) => {
        setWos(woList);
        setSummary(sum);
        setMachines(mList);
        setUsers(uList);
        if (!newForm.machine_id && mList.length > 0) {
          setNewForm((f) => ({ ...f, machine_id: String(mList[0].id) }));
        }
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load work orders."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [statusFilter]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest("/api/work-orders", {
        method: "POST",
        body: JSON.stringify({
          machine_id: Number(newForm.machine_id),
          title: newForm.title,
          description: newForm.description,
          wo_type: newForm.wo_type,
          priority: newForm.priority,
          assigned_to_id: newForm.assigned_to_id ? Number(newForm.assigned_to_id) : null,
        }),
      });
      setShowNew(false);
      setNewForm((f) => ({ ...f, title: "", description: "" }));
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create work order.");
    }
  };

  const quickStatus = async (woId: number, status: string) => {
    try {
      await apiRequest(`/api/work-orders/${woId}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update work order.");
    }
  };

  const submitResolve = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resolveTarget) return;
    try {
      await apiRequest(`/api/work-orders/${resolveTarget.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          status: "resolved",
          root_cause_code: resolveForm.root_cause_code.toUpperCase(),
          resolution_summary: resolveForm.resolution_summary,
          spare_parts_note: resolveForm.spare_parts_note || null,
          downtime_min: Number(resolveForm.downtime_min || 0),
        }),
      });
      setResolveTarget(null);
      setResolveForm({ root_cause_code: "", resolution_summary: "", spare_parts_note: "", downtime_min: "30" });
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to resolve work order.");
    }
  };

  const submitVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!verifyTarget) return;
    try {
      await apiRequest(`/api/work-orders/${verifyTarget.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          status: "verified",
          post_fix_oee_pct: Number(verifyForm.post_fix_oee_pct),
          verification_note: verifyForm.verification_note,
        }),
      });
      setVerifyTarget(null);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to verify work order.");
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-[#eef2f6]">Maintenance CMMS Workflow</h1>
          <p className="text-xs text-[#9aa7b8]">
            Closed-loop lifecycle: Open → Assigned → In Progress → Resolved (root cause required) → Verified (post-fix OEE check).
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-md border border-[#24303f] bg-[#121820] px-2.5 py-1.5 text-xs text-[#eef2f6]"
          >
            <option value="">All Statuses</option>
            <option value="open">Open</option>
            <option value="assigned">Assigned</option>
            <option value="in_progress">In Progress</option>
            <option value="resolved">Resolved</option>
            <option value="verified">Verified</option>
          </select>
          {canManageMaintenance && (
            <button
              onClick={() => setShowNew(true)}
              className="inline-flex items-center gap-1.5 rounded-md bg-teal-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-teal-500"
            >
              <Plus className="h-3.5 w-3.5" /> New Work Order
            </button>
          )}
        </div>
      </div>

      {summary && (
        <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
          <KpiCard label="Total Work Orders" value={summary.total} tone="info" subtext={`Open/Assigned: ${(summary.by_status.open || 0) + (summary.by_status.assigned || 0)}`} />
          <KpiCard label="In Progress" value={summary.by_status.in_progress || 0} tone="warn" subtext={`Overdue: ${summary.overdue_count}`} />
          <KpiCard label="Resolved / Verified" value={(summary.by_status.resolved || 0) + (summary.by_status.verified || 0)} tone="good" subtext={`Verified: ${summary.by_status.verified || 0}`} />
          <KpiCard label="Avg Resolution Downtime" value={summary.avg_downtime_per_wo_min} unit="min" tone="default" subtext={`Est. cost: ₹${summary.total_estimated_cost_inr.toLocaleString()}`} />
        </div>
      )}

      {error && <ErrorState message={error} onRetry={load} />}

      {loading ? (
        <LoadingState label="Loading work orders..." />
      ) : wos.length === 0 ? (
        <EmptyState title="No work orders found" description="Create a manual work order or convert an explainable alert." />
      ) : (
        <div className="overflow-x-auto rounded-lg border border-[#24303f] bg-[#121820]">
          <table className="w-full min-w-[900px] text-left text-xs">
            <thead className="border-b border-[#24303f] bg-[#18202b] text-[11px] uppercase tracking-wider text-[#9aa7b8]">
              <tr>
                <th className="px-4 py-3">WO #</th>
                <th className="px-3 py-3">Machine</th>
                <th className="px-3 py-3">Title & Root Cause</th>
                <th className="px-3 py-3">Priority</th>
                <th className="px-3 py-3">Status</th>
                <th className="px-3 py-3">Assignee</th>
                <th className="px-3 py-3 text-right">Pre → Post OEE</th>
                <th className="px-3 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1d2735]">
              {wos.map((w) => (
                <tr key={w.id} className="hover:bg-[#161e28]">
                  <td className="px-4 py-3 font-mono font-semibold text-teal-300">
                    {w.wo_number}
                    {w.anomaly_id && (
                      <div className="text-[10px] font-normal text-sky-400">from alert #{w.anomaly_id}</div>
                    )}
                  </td>
                  <td className="px-3 py-3 font-mono">{w.machine_code}</td>
                  <td className="px-3 py-3">
                    <div className="font-medium text-[#eef2f6]">{w.title}</div>
                    <div className="text-[11px] text-[#9aa7b8]">
                      {w.root_cause_code ? `RC: ${w.root_cause_code}` : w.wo_type.replace(/_/g, " ")}
                      {w.resolution_summary ? ` — ${w.resolution_summary.slice(0, 60)}` : ""}
                    </div>
                  </td>
                  <td className="px-3 py-3">
                    <SeverityBadge severity={w.priority} />
                  </td>
                  <td className="px-3 py-3">
                    <StatusBadge status={w.status} />
                  </td>
                  <td className="px-3 py-3 text-[#9aa7b8]">{w.assignee_name || "Unassigned"}</td>
                  <td className="px-3 py-3 text-right font-mono tabular-nums">
                    {w.pre_fix_oee_pct !== null ? `${w.pre_fix_oee_pct}%` : "—"} →{" "}
                    <span className="text-emerald-400">
                      {w.post_fix_oee_pct !== null ? `${w.post_fix_oee_pct}%` : "—"}
                    </span>
                  </td>
                  <td className="px-3 py-3 text-right">
                    {canManageMaintenance && (
                      <div className="inline-flex gap-1.5">
                        {(w.status === "open" || w.status === "assigned") && (
                          <button
                            onClick={() => quickStatus(w.id, "in_progress")}
                            className="rounded border border-sky-500/40 bg-sky-500/10 px-2 py-1 text-[11px] text-sky-300"
                          >
                            Start
                          </button>
                        )}
                        {w.status === "in_progress" && (
                          <button
                            onClick={() => setResolveTarget(w)}
                            className="rounded border border-emerald-500/40 bg-emerald-500/12 px-2 py-1 text-[11px] text-emerald-300"
                          >
                            Resolve
                          </button>
                        )}
                        {w.status === "resolved" && (
                          <button
                            onClick={() => setVerifyTarget(w)}
                            className="rounded border border-teal-500/40 bg-teal-500/15 px-2 py-1 text-[11px] text-teal-300"
                          >
                            Verify
                          </button>
                        )}
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Create WO Modal */}
      {showNew && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <form onSubmit={handleCreate} className="w-full max-w-md space-y-3 rounded-lg border border-[#334356] bg-[#121820] p-5">
            <h2 className="text-base font-semibold text-[#eef2f6]">New Maintenance Work Order</h2>
            <select value={newForm.machine_id} onChange={(e) => setNewForm({ ...newForm, machine_id: e.target.value })} className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-3 py-2 text-xs">
              {machines.map((m) => (
                <option key={m.id} value={m.id}>{m.code} — {m.name}</option>
              ))}
            </select>
            <input required placeholder="Work order title" value={newForm.title} onChange={(e) => setNewForm({ ...newForm, title: e.target.value })} className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-3 py-2 text-xs" />
            <textarea required placeholder="Problem description / inspection checklist" rows={3} value={newForm.description} onChange={(e) => setNewForm({ ...newForm, description: e.target.value })} className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-3 py-2 text-xs" />
            <div className="grid grid-cols-2 gap-2">
              <select value={newForm.wo_type} onChange={(e) => setNewForm({ ...newForm, wo_type: e.target.value })} className="rounded border border-[#24303f] bg-[#0b0f14] px-3 py-2 text-xs">
                <option value="corrective">Corrective</option>
                <option value="preventive">Preventive</option>
                <option value="condition_based">Condition Based</option>
                <option value="inspection">Inspection</option>
              </select>
              <select value={newForm.priority} onChange={(e) => setNewForm({ ...newForm, priority: e.target.value })} className="rounded border border-[#24303f] bg-[#0b0f14] px-3 py-2 text-xs">
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="critical">Critical</option>
              </select>
            </div>
            <select value={newForm.assigned_to_id} onChange={(e) => setNewForm({ ...newForm, assigned_to_id: e.target.value })} className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-3 py-2 text-xs">
              <option value="">Unassigned</option>
              {users.map((u) => (
                <option key={u.id} value={u.id}>{u.full_name} ({u.role.replace(/_/g, " ")})</option>
              ))}
            </select>
            <div className="flex justify-end gap-2 pt-1">
              <button type="button" onClick={() => setShowNew(false)} className="rounded border border-[#24303f] px-3 py-1.5 text-xs text-[#9aa7b8]">Cancel</button>
              <button type="submit" className="rounded bg-teal-600 px-3 py-1.5 text-xs font-medium text-white">Create</button>
            </div>
          </form>
        </div>
      )}

      {/* Resolve Modal */}
      {resolveTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <form onSubmit={submitResolve} className="w-full max-w-md space-y-3 rounded-lg border border-[#334356] bg-[#121820] p-5">
            <h2 className="text-base font-semibold text-[#eef2f6]">Resolve {resolveTarget.wo_number}</h2>
            <p className="text-xs text-[#9aa7b8]">Root cause code and resolution summary are mandatory to close linked alerts cleanly.</p>
            <input required placeholder="Root cause code (e.g. TOOL_WEAR, HYD_SEAL_LEAK)" value={resolveForm.root_cause_code} onChange={(e) => setResolveForm({ ...resolveForm, root_cause_code: e.target.value })} className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-3 py-2 font-mono text-xs" />
            <textarea required placeholder="Resolution summary" rows={3} value={resolveForm.resolution_summary} onChange={(e) => setResolveForm({ ...resolveForm, resolution_summary: e.target.value })} className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-3 py-2 text-xs" />
            <input placeholder="Spare parts used (optional)" value={resolveForm.spare_parts_note} onChange={(e) => setResolveForm({ ...resolveForm, spare_parts_note: e.target.value })} className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-3 py-2 text-xs" />
            <input type="number" min="0" placeholder="Repair downtime (min)" value={resolveForm.downtime_min} onChange={(e) => setResolveForm({ ...resolveForm, downtime_min: e.target.value })} className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-3 py-2 text-xs" />
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setResolveTarget(null)} className="rounded border border-[#24303f] px-3 py-1.5 text-xs text-[#9aa7b8]">Cancel</button>
              <button type="submit" className="rounded bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white">Mark Resolved</button>
            </div>
          </form>
        </div>
      )}

      {/* Verify Modal */}
      {verifyTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <form onSubmit={submitVerify} className="w-full max-w-md space-y-3 rounded-lg border border-[#334356] bg-[#121820] p-5">
            <h2 className="text-base font-semibold text-[#eef2f6]">Verify Recovery — {verifyTarget.wo_number}</h2>
            <p className="text-xs text-[#9aa7b8]">Record post-fix OEE across subsequent shift runs to verify the repair prevented recurrence.</p>
            <input required type="number" step="0.1" min="0" max="100" placeholder="Post-fix OEE %" value={verifyForm.post_fix_oee_pct} onChange={(e) => setVerifyForm({ ...verifyForm, post_fix_oee_pct: e.target.value })} className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-3 py-2 font-mono text-xs" />
            <textarea required placeholder="Verification note" rows={2} value={verifyForm.verification_note} onChange={(e) => setVerifyForm({ ...verifyForm, verification_note: e.target.value })} className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-3 py-2 text-xs" />
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setVerifyTarget(null)} className="rounded border border-[#24303f] px-3 py-1.5 text-xs text-[#9aa7b8]">Cancel</button>
              <button type="submit" className="rounded bg-teal-600 px-3 py-1.5 text-xs font-medium text-white">Confirm Verification</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
