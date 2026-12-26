import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowLeft, SlidersHorizontal } from "lucide-react";
import { apiRequest } from "../api/client";
import type { Machine } from "../types";
import { useAuth } from "../context/AuthContext";
import { SeverityBadge, SimulatedBadge, SourceBadge, StatusBadge } from "../components/Badges";
import { ChartCard } from "../components/ChartCard";
import { KpiCard } from "../components/KpiCard";
import { ErrorState, LoadingState } from "../components/States";

interface DetailPayload {
  machine: Machine;
  production: { has_data: boolean; totals: Record<string, number>; daily_trend: Array<Record<string, number | string>> };
  quality: { has_data: boolean; summary: Record<string, number> };
  energy: { has_data: boolean; summary: Record<string, number> };
  recent_runs: Array<Record<string, number | string | boolean>>;
  anomalies: Array<Record<string, unknown>>;
  work_orders: Array<Record<string, string | number | null>>;
}

export const MachineDetailPage: React.FC = () => {
  const { id } = useParams();
  const { canManageMaintenance } = useAuth();
  const [data, setData] = useState<DetailPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saveMsg, setSaveMsg] = useState<string | null>(null);
  const [form, setForm] = useState({
    status: "running",
    oee_target_pct: "75",
    defect_rate_threshold_pct: "3.5",
    energy_kwh_unit_threshold: "1.0",
    minor_stop_threshold_count: "4",
  });

  const load = () => {
    setLoading(true);
    setError(null);
    apiRequest<DetailPayload>(`/api/machines/${id}/detail`)
      .then((res) => {
        setData(res);
        setForm({
          status: res.machine.status,
          oee_target_pct: String(res.machine.oee_target_pct),
          defect_rate_threshold_pct: String(res.machine.defect_rate_threshold_pct),
          energy_kwh_unit_threshold: String(res.machine.energy_kwh_unit_threshold),
          minor_stop_threshold_count: String(res.machine.minor_stop_threshold_count),
        });
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load machine detail."))
      .finally(() => setLoading(false));
  };

  const handleSaveThresholds = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSaveMsg(null);
    try {
      await apiRequest(`/api/machines/${id}`, {
        method: "PATCH",
        body: JSON.stringify({
          status: form.status,
          oee_target_pct: Number(form.oee_target_pct),
          defect_rate_threshold_pct: Number(form.defect_rate_threshold_pct),
          energy_kwh_unit_threshold: Number(form.energy_kwh_unit_threshold),
          minor_stop_threshold_count: Number(form.minor_stop_threshold_count),
        }),
      });
      setSaveMsg("Saved machine status & anomaly thresholds.");
      setEditing(false);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update thresholds.");
    } finally {
      setSaving(false);
    }
  };

  useEffect(() => {
    load();
  }, [id]);

  if (loading) return <LoadingState label="Loading machine telemetry & history..." />;
  if (error || !data) return <ErrorState message={error || "Machine not found."} onRetry={load} />;

  const m = data.machine;
  const pt = data.production.totals || {};

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <Link to="/machines" className="mb-1.5 inline-flex items-center gap-1 text-xs text-teal-400 hover:text-teal-300">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Machines
          </Link>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="font-mono text-xl font-semibold text-[#eef2f6]">{m.code}</h1>
            <StatusBadge status={m.status} />
            <SourceBadge source={m.data_source_type} />
            {m.is_simulated && <SimulatedBadge />}
          </div>
          <p className="mt-0.5 text-xs text-[#9aa7b8]">
            {m.name} · {m.machine_type} · {m.line_code} · Installed {m.install_year} · Rated {m.rated_power_kw} kW
          </p>
        </div>
        {canManageMaintenance && (
          <button
            onClick={() => {
              setEditing((v) => !v);
              setSaveMsg(null);
            }}
            className="inline-flex items-center gap-1.5 rounded-md border border-[#334356] bg-[#121820] px-3 py-1.5 text-xs font-medium text-[#eef2f6] hover:border-teal-500/40"
          >
            <SlidersHorizontal className="h-3.5 w-3.5 text-teal-400" />
            {editing ? "Close Editor" : "Edit Status & Thresholds"}
          </button>
        )}
      </div>

      {saveMsg && (
        <div className="rounded-md border border-teal-500/30 bg-teal-500/10 px-3.5 py-2 text-xs text-teal-200">
          {saveMsg}
        </div>
      )}

      {editing && (
        <form
          onSubmit={handleSaveThresholds}
          className="grid grid-cols-1 gap-3 rounded-lg border border-teal-500/30 bg-[#121820] p-4 sm:grid-cols-3 lg:grid-cols-6"
        >
          <div>
            <label className="mb-1 block text-[11px] uppercase text-[#9aa7b8]">Status</label>
            <select
              value={form.status}
              onChange={(e) => setForm({ ...form, status: e.target.value })}
              className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-2.5 py-1.5 text-xs text-[#eef2f6]"
            >
              <option value="running">running</option>
              <option value="idle">idle</option>
              <option value="breakdown">breakdown</option>
              <option value="maintenance">maintenance</option>
              <option value="offline">offline</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-[11px] uppercase text-[#9aa7b8]">OEE Target (%)</label>
            <input type="number" step="0.5" min="10" max="100" value={form.oee_target_pct} onChange={(e) => setForm({ ...form, oee_target_pct: e.target.value })} className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-2.5 py-1.5 font-mono text-xs" />
          </div>
          <div>
            <label className="mb-1 block text-[11px] uppercase text-[#9aa7b8]">Defect Limit (%)</label>
            <input type="number" step="0.1" min="0.1" max="50" value={form.defect_rate_threshold_pct} onChange={(e) => setForm({ ...form, defect_rate_threshold_pct: e.target.value })} className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-2.5 py-1.5 font-mono text-xs" />
          </div>
          <div>
            <label className="mb-1 block text-[11px] uppercase text-[#9aa7b8]">kWh/Unit Limit</label>
            <input type="number" step="0.05" min="0.01" max="100" value={form.energy_kwh_unit_threshold} onChange={(e) => setForm({ ...form, energy_kwh_unit_threshold: e.target.value })} className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-2.5 py-1.5 font-mono text-xs" />
          </div>
          <div>
            <label className="mb-1 block text-[11px] uppercase text-[#9aa7b8]">Minor Stops Limit</label>
            <input type="number" min="1" max="50" value={form.minor_stop_threshold_count} onChange={(e) => setForm({ ...form, minor_stop_threshold_count: e.target.value })} className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-2.5 py-1.5 font-mono text-xs" />
          </div>
          <div className="flex items-end">
            <button type="submit" disabled={saving} className="w-full rounded bg-teal-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-teal-500 disabled:opacity-60">
              {saving ? "Saving..." : "Save"}
            </button>
          </div>
        </form>
      )}

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          label="OEE (21d)"
          value={(pt.oee_pct ?? 0).toFixed(1)}
          unit="%"
          tone={(pt.oee_pct ?? 0) >= m.oee_target_pct ? "good" : "warn"}
          subtext={`Target: ${m.oee_target_pct}%`}
        />
        <KpiCard
          label="Defect Rate"
          value={(data.quality.summary?.defect_rate_pct ?? 0).toFixed(2)}
          unit="%"
          tone={(data.quality.summary?.defect_rate_pct ?? 0) <= m.defect_rate_threshold_pct ? "good" : "bad"}
          subtext={`Threshold: ${m.defect_rate_threshold_pct}% · FPY ${(data.quality.summary?.fpy_pct ?? 0).toFixed(1)}%`}
        />
        <KpiCard
          label="Energy / Good Unit"
          value={(data.energy.summary?.kwh_per_good_unit ?? 0).toFixed(3)}
          unit="kWh/u"
          tone="info"
          subtext={`Idle share: ${data.energy.summary?.idle_share_pct ?? 0}%`}
        />
        <KpiCard
          label="Open Alerts / WOs"
          value={`${data.anomalies.filter((a) => a.status === "open").length} / ${data.work_orders.filter((w) => w.status !== "verified").length}`}
          tone="default"
          subtext={`Ideal cycle: ${m.ideal_cycle_time_sec}s`}
        />
      </div>

      <ChartCard title="Daily OEE Trend" subtitle="Machine-level A / P / Q performance" isSimulated={m.is_simulated}>
        <div className="h-60 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data.production.daily_trend}>
              <CartesianGrid stroke="rgba(255,255,255,0.05)" strokeDasharray="3 3" />
              <XAxis dataKey="date" tick={{ fill: "#9B9BA8", fontSize: 11 }} tickFormatter={(v) => String(v).slice(5)} />
              <YAxis domain={[30, 105]} tick={{ fill: "#9B9BA8", fontSize: 11 }} unit="%" />
              <Tooltip contentStyle={{ backgroundColor: "#14141A", color: "#FFFFFF", border: "1px solid rgba(255,255,255,0.14)", borderRadius: 12, fontSize: 12 }} />
              <Line type="monotone" dataKey="oee_pct" name="OEE %" stroke="#E5DFFF" strokeWidth={2.5} dot={false} />
              <Line type="monotone" dataKey="availability_pct" name="Avail %" stroke="#8B6BFF" strokeWidth={1.8} dot={false} />
              <Line type="monotone" dataKey="quality_pct" name="Qual %" stroke="#94EB36" strokeWidth={1.8} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <div className="rounded-lg border border-[#24303f] bg-[#121820] p-4">
          <h3 className="mb-3 text-sm font-semibold text-[#eef2f6]">Linked Anomalies</h3>
          {data.anomalies.length === 0 ? (
            <p className="text-xs text-[#6e7d91]">No anomalies triggered for this machine.</p>
          ) : (
            <div className="space-y-2.5">
              {data.anomalies.map((a) => (
                <div key={String(a.id)} className="rounded border border-[#24303f] bg-[#161e28] p-3 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-semibold text-[#eef2f6]">{String(a.metric_name)}</span>
                    <div className="flex gap-1.5">
                      <SeverityBadge severity={String(a.severity)} />
                      <StatusBadge status={String(a.status)} />
                    </div>
                  </div>
                  <p className="mt-1.5 text-[#9aa7b8]">{String(a.explanation)}</p>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-lg border border-[#24303f] bg-[#121820] p-4">
          <h3 className="mb-3 text-sm font-semibold text-[#eef2f6]">Maintenance Work Orders</h3>
          {data.work_orders.length === 0 ? (
            <p className="text-xs text-[#6e7d91]">No work orders logged for this machine.</p>
          ) : (
            <div className="space-y-2.5">
              {data.work_orders.map((w) => (
                <div key={String(w.id)} className="rounded border border-[#24303f] bg-[#161e28] p-3 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono font-semibold text-teal-300">{String(w.wo_number)}</span>
                    <StatusBadge status={String(w.status)} />
                  </div>
                  <p className="mt-1 font-medium text-[#eef2f6]">{String(w.title)}</p>
                  <p className="mt-0.5 text-[#9aa7b8]">
                    Root cause: {w.root_cause_code || "Pending"} · Downtime: {w.downtime_min ?? 0} min
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="overflow-x-auto rounded-lg border border-[#24303f] bg-[#121820] p-4">
        <h3 className="mb-3 text-sm font-semibold text-[#eef2f6]">Recent Shift Runs</h3>
        <table className="w-full min-w-[680px] text-left text-xs">
          <thead className="border-b border-[#24303f] text-[11px] uppercase text-[#9aa7b8]">
            <tr>
              <th className="py-2">Date</th>
              <th className="py-2">Shift</th>
              <th className="py-2">Part</th>
              <th className="py-2 text-right">Good / Total</th>
              <th className="py-2 text-right">Avail %</th>
              <th className="py-2 text-right">Perf %</th>
              <th className="py-2 text-right">Qual %</th>
              <th className="py-2 text-right">OEE %</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1d2735] font-mono tabular-nums">
            {data.recent_runs.map((r) => (
              <tr key={String(r.id)}>
                <td className="py-2">{String(r.run_date)}</td>
                <td className="py-2">{String(r.shift)}</td>
                <td className="py-2 text-[#9aa7b8]">{String(r.part_code)}</td>
                <td className="py-2 text-right">
                  {String(r.good_count)} / {String(r.total_count)}
                </td>
                <td className="py-2 text-right text-sky-300">{Number(r.availability_pct).toFixed(1)}%</td>
                <td className="py-2 text-right text-amber-300">{Number(r.performance_pct).toFixed(1)}%</td>
                <td className="py-2 text-right text-emerald-300">{Number(r.quality_pct).toFixed(1)}%</td>
                <td className="py-2 text-right font-semibold text-teal-300">{Number(r.oee_pct).toFixed(1)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
