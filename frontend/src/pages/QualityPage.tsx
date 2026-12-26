import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest, buildQuery } from "../api/client";
import type { QualityAnalytics } from "../types";
import { ChartCard } from "../components/ChartCard";
import { KpiCard } from "../components/KpiCard";
import { EmptyState, ErrorState, LoadingState } from "../components/States";

export const QualityPage: React.FC = () => {
  const [data, setData] = useState<QualityAnalytics | null>(null);
  const [shift, setShift] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    apiRequest<QualityAnalytics>(`/api/analytics/quality${buildQuery({ shift: shift || undefined })}`)
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load quality analytics."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [shift]);

  if (loading && !data) return <LoadingState label="Aggregating defect & scrap analytics..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!data || !data.has_data) {
    return <EmptyState title="No quality records" description="Import defect logs or shift runs to view defect Pareto." />;
  }

  const s = data.summary;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-[#eef2f6]">Quality & Defect Analytics</h1>
          <p className="text-xs text-[#9aa7b8]">
            First Pass Yield, scrap/rework trends, defect code Pareto, and shift quality drift.
          </p>
        </div>
        <select
          value={shift}
          onChange={(e) => setShift(e.target.value)}
          className="rounded-md border border-[#24303f] bg-[#121820] px-2.5 py-1.5 text-xs text-[#eef2f6]"
        >
          <option value="">All Shifts</option>
          <option value="A">Shift A</option>
          <option value="B">Shift B</option>
          <option value="C">Shift C</option>
        </select>
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="First Pass Yield" value={s.fpy_pct.toFixed(2)} unit="%" tone={s.fpy_pct >= 96 ? "good" : "warn"} formula="(Total - Reject - Rework) / Total × 100" />
        <KpiCard label="Defect Rate" value={s.defect_rate_pct.toFixed(2)} unit="%" tone={s.defect_rate_pct <= 3 ? "good" : "bad"} formula="(Reject + Rework) / Total × 100" />
        <KpiCard label="Total Rejects (Scrap)" value={s.total_reject.toLocaleString()} unit="pcs" tone="bad" subtext={`Logged scrap events: ${s.scrap_logged_qty.toLocaleString()}`} />
        <KpiCard label="Total Rework" value={s.total_rework.toLocaleString()} unit="pcs" tone="warn" subtext={`Total produced: ${s.total_produced.toLocaleString()}`} />
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <ChartCard title="Defect Pareto by Code" subtitle="Ranked quantity across inspection logs" isSimulated={data.is_simulated}>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.defect_pareto} layout="vertical" margin={{ left: 16 }}>
                <CartesianGrid stroke="rgba(255,255,255,0.05)" strokeDasharray="3 3" />
                <XAxis type="number" tick={{ fill: "#9B9BA8", fontSize: 11 }} />
                <YAxis type="category" dataKey="label" width={115} tick={{ fill: "#C4C4D2", fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: "#14141A", color: "#FFFFFF", border: "1px solid rgba(255,255,255,0.14)", borderRadius: 12, fontSize: 12 }} />
                <Bar dataKey="value" name="Qty (pcs)" fill="#E34A27" radius={[0, 8, 8, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Daily Defect Rate Trend" subtitle="Percentage of rejected + reworked parts" isSimulated={data.is_simulated}>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.daily_trend}>
                <CartesianGrid stroke="rgba(255,255,255,0.05)" strokeDasharray="3 3" />
                <XAxis dataKey="date" tick={{ fill: "#9B9BA8", fontSize: 11 }} tickFormatter={(v) => String(v).slice(5)} />
                <YAxis tick={{ fill: "#9B9BA8", fontSize: 11 }} unit="%" />
                <Tooltip contentStyle={{ backgroundColor: "#14141A", color: "#FFFFFF", border: "1px solid rgba(255,255,255,0.14)", borderRadius: 12, fontSize: 12 }} />
                <Line type="monotone" dataKey="defect_rate_pct" name="Defect Rate %" stroke="#E34A27" strokeWidth={2.4} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      <div className="overflow-x-auto rounded-lg border border-[#24303f] bg-[#121820] p-4">
        <h3 className="mb-3 text-sm font-semibold text-[#eef2f6]">Quality Breakdown by Machine</h3>
        <table className="w-full min-w-[640px] text-left text-xs">
          <thead className="border-b border-[#24303f] text-[11px] uppercase text-[#9aa7b8]">
            <tr>
              <th className="py-2">Machine</th>
              <th className="py-2 text-right">Produced</th>
              <th className="py-2 text-right">Reject</th>
              <th className="py-2 text-right">Rework</th>
              <th className="py-2 text-right">Defect Rate %</th>
              <th className="py-2 text-right">FPY %</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1d2735] font-mono tabular-nums">
            {data.by_machine.map((m) => (
              <tr key={m.machine_id}>
                <td className="py-2.5 font-sans">
                  <span className="font-mono font-semibold text-[#eef2f6]">{m.machine_code}</span>{" "}
                  <span className="text-[#9aa7b8]">{m.machine_name}</span>
                </td>
                <td className="py-2.5 text-right">{m.total_count.toLocaleString()}</td>
                <td className="py-2.5 text-right text-red-400">{m.reject_count.toLocaleString()}</td>
                <td className="py-2.5 text-right text-amber-400">{m.rework_count.toLocaleString()}</td>
                <td className={`py-2.5 text-right font-semibold ${m.defect_rate_pct > 3.5 ? "text-red-400" : "text-[#eef2f6]"}`}>
                  {m.defect_rate_pct.toFixed(2)}%
                </td>
                <td className="py-2.5 text-right text-emerald-400">{m.fpy_pct.toFixed(2)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
