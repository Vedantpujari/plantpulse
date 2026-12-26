import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { apiRequest } from "../api/client";
import type { Machine } from "../types";
import { SimulatedBadge, SourceBadge, StatusBadge } from "../components/Badges";
import { EmptyState, ErrorState, LoadingState } from "../components/States";

export const MachinesPage: React.FC = () => {
  const [machines, setMachines] = useState<Machine[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    apiRequest<Machine[]>("/api/machines")
      .then(setMachines)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load machines."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <LoadingState label="Loading machine registry..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (machines.length === 0) {
    return (
      <EmptyState
        title="No machines registered"
        description="Seed demo assets from Import & Reports to explore PlantPulse."
      />
    );
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-lg font-semibold text-[#eef2f6]">Machine Registry</h1>
        <p className="text-xs text-[#9aa7b8]">
          Asset metadata, onboarding source mode, rated power, and configurable explainable anomaly thresholds.
        </p>
      </div>

      <div className="overflow-x-auto rounded-lg border border-[#24303f] bg-[#121820]">
        <table className="w-full min-w-[820px] text-left text-xs">
          <thead className="border-b border-[#24303f] bg-[#18202b] text-[11px] uppercase tracking-wider text-[#9aa7b8]">
            <tr>
              <th className="px-4 py-3">Machine</th>
              <th className="px-3 py-3">Line</th>
              <th className="px-3 py-3">Status</th>
              <th className="px-3 py-3">Data Mode</th>
              <th className="px-3 py-3 text-right">Ideal Cycle</th>
              <th className="px-3 py-3 text-right">Rated kW</th>
              <th className="px-3 py-3 text-right">OEE Target</th>
              <th className="px-3 py-3 text-right">Defect Limit</th>
              <th className="px-3 py-3 text-right">kWh/u Limit</th>
              <th className="px-3 py-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1d2735]">
            {machines.map((m) => (
              <tr key={m.id} className="hover:bg-[#161e28]">
                <td className="px-4 py-3">
                  <div className="flex items-center gap-2">
                    <span className="font-mono font-semibold text-[#eef2f6]">{m.code}</span>
                    {m.is_simulated && <SimulatedBadge compact />}
                  </div>
                  <div className="text-[#9aa7b8]">{m.name}</div>
                </td>
                <td className="px-3 py-3 font-mono text-[#9aa7b8]">{m.line_code}</td>
                <td className="px-3 py-3">
                  <StatusBadge status={m.status} />
                </td>
                <td className="px-3 py-3">
                  <SourceBadge source={m.data_source_type} />
                </td>
                <td className="px-3 py-3 text-right font-mono tabular-nums">{m.ideal_cycle_time_sec}s</td>
                <td className="px-3 py-3 text-right font-mono tabular-nums">{m.rated_power_kw} kW</td>
                <td className="px-3 py-3 text-right font-mono tabular-nums text-teal-300">
                  {m.oee_target_pct}%
                </td>
                <td className="px-3 py-3 text-right font-mono tabular-nums text-amber-300">
                  {m.defect_rate_threshold_pct}%
                </td>
                <td className="px-3 py-3 text-right font-mono tabular-nums text-sky-300">
                  {m.energy_kwh_unit_threshold}
                </td>
                <td className="px-3 py-3 text-right">
                  <Link
                    to={`/machines/${m.id}`}
                    className="inline-flex items-center gap-1 rounded border border-[#24303f] bg-[#18202b] px-2.5 py-1 font-medium text-teal-300 hover:border-teal-500/40"
                  >
                    Inspect <ArrowRight className="h-3 w-3" />
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
