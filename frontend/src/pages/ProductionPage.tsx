import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest, buildQuery } from "../api/client";
import type { ProductionAnalytics } from "../types";
import { ChartCard } from "../components/ChartCard";
import { KpiCard } from "../components/KpiCard";
import { EmptyState, ErrorState, LoadingState } from "../components/States";

export const ProductionPage: React.FC = () => {
  const [data, setData] = useState<ProductionAnalytics | null>(null);
  const [shift, setShift] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    apiRequest<ProductionAnalytics>(`/api/analytics/production${buildQuery({ shift: shift || undefined })}`)
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load production analytics."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [shift]);

  if (loading && !data) return <LoadingState label="Analyzing OEE & downtime losses..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!data || !data.has_data) {
    return <EmptyState title="No production records" description="Import shift CSV logs to compute OEE analytics." />;
  }

  const t = data.totals;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-[#eef2f6]">Production & OEE Performance</h1>
          <p className="text-xs text-[#9aa7b8]">
            Availability, Performance, Quality breakdown across machines, shifts, and downtime Pareto.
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
        <KpiCard label="Availability" value={(t.availability_pct ?? 0).toFixed(1)} unit="%" tone="info" formula="Operating Time / Planned Production Time" />
        <KpiCard label="Performance" value={(t.performance_pct ?? 0).toFixed(1)} unit="%" tone="warn" formula="(Ideal Cycle Time × Total Count) / Operating Time" />
        <KpiCard label="Quality" value={(t.quality_pct ?? 0).toFixed(1)} unit="%" tone="good" formula="Good Count / Total Count" />
        <KpiCard label="Aggregate OEE" value={(t.oee_pct ?? 0).toFixed(1)} unit="%" tone="info" subtext={`Downtime: ${(t.downtime_min ?? 0).toLocaleString()} min`} formula="A × P × Q" />
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <ChartCard title="OEE Components by Machine" subtitle="Sorted lowest-to-highest OEE for bottleneck focus" isSimulated={data.is_simulated}>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.by_machine}>
                <CartesianGrid stroke="rgba(255,255,255,0.05)" strokeDasharray="3 3" />
                <XAxis dataKey="machine_code" tick={{ fill: "#9B9BA8", fontSize: 11 }} />
                <YAxis domain={[0, 105]} tick={{ fill: "#9B9BA8", fontSize: 11 }} unit="%" />
                <Tooltip contentStyle={{ backgroundColor: "#14141A", color: "#FFFFFF", border: "1px solid rgba(255,255,255,0.14)", borderRadius: 12, fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="availability_pct" name="Avail %" fill="#7B5CFF" radius={[4, 4, 0, 0]} />
                <Bar dataKey="performance_pct" name="Perf %" fill="#A18CFF" radius={[4, 4, 0, 0]} />
                <Bar dataKey="quality_pct" name="Qual %" fill="#94EB36" radius={[4, 4, 0, 0]} />
                <Bar dataKey="oee_pct" name="OEE %" fill="#E5DFFF" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Downtime Pareto by Reason Code" subtitle="Total minutes lost in selected period" isSimulated={data.is_simulated}>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.downtime_pareto} layout="vertical" margin={{ left: 14 }}>
                <CartesianGrid stroke="rgba(255,255,255,0.05)" strokeDasharray="3 3" />
                <XAxis type="number" tick={{ fill: "#9B9BA8", fontSize: 11 }} unit="m" />
                <YAxis type="category" dataKey="label" width={115} tick={{ fill: "#C4C4D2", fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: "#14141A", color: "#FFFFFF", border: "1px solid rgba(255,255,255,0.14)", borderRadius: 12, fontSize: 12 }} />
                <Bar dataKey="value" name="Minutes" fill="#8B6BFF" radius={[0, 8, 8, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      <div className="overflow-x-auto rounded-lg border border-[#24303f] bg-[#121820] p-4">
        <h3 className="mb-3 text-sm font-semibold text-[#eef2f6]">Shift Comparison Table</h3>
        <table className="w-full min-w-[640px] text-left text-xs">
          <thead className="border-b border-[#24303f] text-[11px] uppercase text-[#9aa7b8]">
            <tr>
              <th className="py-2">Shift</th>
              <th className="py-2 text-right">Planned (min)</th>
              <th className="py-2 text-right">Operating (min)</th>
              <th className="py-2 text-right">Good Units</th>
              <th className="py-2 text-right">Target Units</th>
              <th className="py-2 text-right">Attainment %</th>
              <th className="py-2 text-right">OEE %</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1d2735] font-mono tabular-nums">
            {data.by_shift.map((s) => (
              <tr key={String(s.shift)}>
                <td className="py-2.5 font-sans font-semibold">Shift {String(s.shift)}</td>
                <td className="py-2.5 text-right">{Number(s.planned_time_min).toLocaleString()}</td>
                <td className="py-2.5 text-right">{Number(s.operating_time_min).toLocaleString()}</td>
                <td className="py-2.5 text-right">{Number(s.good_count).toLocaleString()}</td>
                <td className="py-2.5 text-right text-[#9aa7b8]">{Number(s.target_count).toLocaleString()}</td>
                <td className="py-2.5 text-right">{Number(s.attainment_pct).toFixed(1)}%</td>
                <td className="py-2.5 text-right font-semibold text-teal-300">{Number(s.oee_pct).toFixed(1)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
