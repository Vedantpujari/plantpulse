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
import { apiRequest } from "../api/client";
import type { EnergyAnalytics } from "../types";
import { ChartCard } from "../components/ChartCard";
import { KpiCard } from "../components/KpiCard";
import { EmptyState, ErrorState, LoadingState } from "../components/States";

export const EnergyPage: React.FC = () => {
  const [data, setData] = useState<EnergyAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    apiRequest<EnergyAnalytics>("/api/analytics/energy")
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load energy analytics."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  if (loading && !data) return <LoadingState label="Computing specific energy intensity..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!data || !data.has_data) {
    return <EmptyState title="No energy meter readings" description="Import energy reading CSV logs to analyze kWh/unit and idle waste." />;
  }

  const s = data.summary;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-lg font-semibold text-[#eef2f6]">Energy Efficiency</h1>
        <p className="text-xs text-[#9aa7b8]">
          Specific Energy Consumption (kWh/good unit) and idle power waste aligned to MSME audit/M&V visibility (BEE/ADEETIE context).
        </p>
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          label="Total Energy"
          value={s.total_kwh.toLocaleString()}
          unit="kWh"
          tone="info"
          subtext={`Est. ₹${s.estimated_cost_inr.toLocaleString()} @ ₹${data.tariff_inr_per_kwh}/kWh`}
        />
        <KpiCard
          label="kWh / Good Unit"
          value={s.kwh_per_good_unit.toFixed(3)}
          unit="kWh/u"
          tone="default"
          formula="Total Energy (kWh) / Good Units Produced"
        />
        <KpiCard
          label="Idle Energy Waste"
          value={s.idle_share_pct.toFixed(1)}
          unit="%"
          tone={s.idle_share_pct >= 18 ? "bad" : "warn"}
          subtext={`${s.idle_kwh.toLocaleString()} kWh (est. ₹${s.estimated_idle_waste_inr.toLocaleString()})`}
          formula="Idle Energy (kWh) / Total Energy (kWh) × 100"
        />
        <KpiCard
          label="Avg Power Factor"
          value={s.avg_power_factor.toFixed(3)}
          tone={s.avg_power_factor >= 0.9 ? "good" : "warn"}
          subtext={`Peak recorded load: ${s.peak_power_kw} kW`}
        />
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <ChartCard title="Running vs Idle Energy by Machine" subtitle="Highlights idle-state kWh leakage per asset" isSimulated={data.is_simulated}>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.by_machine}>
                <CartesianGrid stroke="rgba(255,255,255,0.05)" strokeDasharray="3 3" />
                <XAxis dataKey="machine_code" tick={{ fill: "#C4C4D2", fontSize: 11 }} />
                <YAxis tick={{ fill: "#9B9BA8", fontSize: 11 }} unit=" kWh" />
                <Tooltip contentStyle={{ backgroundColor: "#14141A", color: "#FFFFFF", border: "1px solid rgba(255,255,255,0.14)", borderRadius: 12, fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="running_kwh" stackId="a" name="Running kWh" fill="#7B5CFF" />
                <Bar dataKey="idle_kwh" stackId="a" name="Idle kWh" fill="#E34A27" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Daily Running vs Idle Energy" subtitle="Plant-wide kWh trend over operating days" isSimulated={data.is_simulated}>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.daily_trend}>
                <CartesianGrid stroke="rgba(255,255,255,0.05)" strokeDasharray="3 3" />
                <XAxis dataKey="date" tick={{ fill: "#9B9BA8", fontSize: 11 }} tickFormatter={(v) => String(v).slice(5)} />
                <YAxis tick={{ fill: "#9B9BA8", fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: "#14141A", color: "#FFFFFF", border: "1px solid rgba(255,255,255,0.14)", borderRadius: 12, fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="running_kwh" stackId="b" name="Running kWh" fill="#9B85FF" />
                <Bar dataKey="idle_kwh" stackId="b" name="Idle kWh" fill="#E34A27" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      <div className="overflow-x-auto rounded-lg border border-[#24303f] bg-[#121820] p-4">
        <h3 className="mb-3 text-sm font-semibold text-[#eef2f6]">Machine Energy Intensity Ranking</h3>
        <table className="w-full min-w-[700px] text-left text-xs">
          <thead className="border-b border-[#24303f] text-[11px] uppercase text-[#9aa7b8]">
            <tr>
              <th className="py-2">Machine</th>
              <th className="py-2 text-right">Total kWh</th>
              <th className="py-2 text-right">Idle kWh</th>
              <th className="py-2 text-right">Idle Share</th>
              <th className="py-2 text-right">kWh / Good Unit</th>
              <th className="py-2 text-right">Power Factor</th>
              <th className="py-2 text-right">Est. Cost (INR)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1d2735] font-mono tabular-nums">
            {data.by_machine.map((m) => (
              <tr key={m.machine_id}>
                <td className="py-2.5 font-sans">
                  <span className="font-mono font-semibold text-[#eef2f6]">{m.machine_code}</span>{" "}
                  <span className="text-[#9aa7b8]">{m.machine_name}</span>
                </td>
                <td className="py-2.5 text-right">{m.total_kwh.toLocaleString()}</td>
                <td className="py-2.5 text-right text-amber-400">{m.idle_kwh.toLocaleString()}</td>
                <td className={`py-2.5 text-right ${m.idle_share_pct >= 20 ? "font-semibold text-red-400" : ""}`}>
                  {m.idle_share_pct.toFixed(1)}%
                </td>
                <td className="py-2.5 text-right text-sky-300">{m.kwh_per_good_unit.toFixed(3)}</td>
                <td className="py-2.5 text-right">{m.avg_power_factor.toFixed(3)}</td>
                <td className="py-2.5 text-right">₹{m.estimated_cost_inr.toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
