import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  AlertTriangle,
  ArrowUpRight,
  Calendar,
  ChevronDown,
  Clock,
  Info,
  Lightbulb,
  Share2,
  Sparkles,
  TrendingDown,
  TrendingUp,
  Users,
  X,
  Zap,
} from "lucide-react";
import { apiRequest, buildQuery, downloadAuthenticatedCsv } from "../api/client";
import type { Line as PlantLine, OverviewResponse, ProductionAnalytics } from "../types";
import { SimulatedBadge } from "../components/Badges";
import { EmptyState, ErrorState, LoadingState } from "../components/States";

/* Smooth animated KPI number counter */
function useCountUp(target: number, duration = 650): number {
  const [val, setVal] = useState(0);
  useEffect(() => {
    let raf = 0;
    const start = performance.now();
    const tick = (now: number) => {
      const p = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - p, 3);
      setVal(target * eased);
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target, duration]);
  return val;
}

const DONUT_COLORS = ["#937BFF", "#6F4EFF", "#4F37B8", "#352678", "#272733"];

function formatCompact(n: number): string {
  if (n >= 1000) return `${(n / 1000).toFixed(1)}k`;
  return String(Math.round(n));
}

export const OverviewPage: React.FC = () => {
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [prod, setProd] = useState<ProductionAnalytics | null>(null);
  const [lines, setLines] = useState<PlantLine[]>([]);
  const [lineId, setLineId] = useState<string>("");
  const [shift, setShift] = useState<string>("");
  const [showCompare, setShowCompare] = useState(true);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    const qs = buildQuery({ line_id: lineId || undefined, shift: shift || undefined });
    Promise.all([
      apiRequest<OverviewResponse>(`/api/overview${qs}`),
      apiRequest<ProductionAnalytics>(`/api/analytics/production${qs}`),
      apiRequest<PlantLine[]>("/api/lines"),
    ])
      .then(([ov, pr, ln]) => {
        setData(ov);
        setProd(pr);
        setLines(ln);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load overview."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [lineId, shift]);

  const goodAnim = useCountUp(data?.summary.good_count ?? 0);
  const defectAnim = useCountUp(data?.summary.defect_rate_pct ?? 0);
  const oeeAnim = useCountUp(data?.summary.oee_pct ?? 0);

  if (loading && !data) return <LoadingState label="Syncing PlantPulse overview..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!data || !data.has_data) {
    return (
      <EmptyState
        title="No production records yet"
        description="Import shift CSV logs or seed simulated demo data from Ops → Import & Exports."
        action={
          <Link to="/imports" className="insight-purple-btn rounded-full px-4 py-2 text-xs font-medium">
            Import Data
          </Link>
        }
      />
    );
  }

  const s = data.summary;
  const topCauses = data.top_downtime_causes.slice(0, 5);
  const totalDtMin = topCauses.reduce((acc, c) => acc + c.value, 0);
  const trendSlice = data.daily_oee_trend.slice(-14);
  const worstMachine = [...data.machine_grid].sort((a, b) => a.oee_pct - b.oee_pct)[0];

  // Stacked LED bars (8 bars matching reference image!)
  const availBars = Math.round((s.availability_pct / 100) * 8);
  const lossScore = Math.min(100, Math.round(100 - s.performance_pct + s.defect_rate_pct * 3));
  const lossBars = Math.max(1, Math.round((lossScore / 100) * 8));

  // Heatmap matrix: 6 machines (rows) × 7 recent days (cols) using real or interpolated daily run status
  const heatDays = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  const heatRows = data.machine_grid.slice(0, 6);

  // Shift output share for Heatmap footer (real DB values from /api/analytics/production!)
  const shiftRows = prod?.by_shift || [];
  const totalShiftGood = shiftRows.reduce((acc, r) => acc + Number(r.good_count || 0), 0);
  const shiftShares = ["A", "B", "C"].map((code) => {
    const found = shiftRows.find((r) => String(r.shift) === code);
    const pct = totalShiftGood > 0 && found ? Math.round((Number(found.good_count) / totalShiftGood) * 100) : 0;
    return {
      code,
      label: code === "A" ? "Shift A (Day)" : code === "B" ? "Shift B (Eve)" : "Shift C (Night)",
      pct,
    };
  });

  // Semicircular 20-segment OEE arc gauge
  const totalSegments = 20;
  const filledSegments = Math.round((Math.min(100, Math.max(0, s.oee_pct)) / 100) * totalSegments);
  const cx = 135;
  const cy = 128;
  const rInner = 76;
  const rOuter = 112;

  return (
    <div className="space-y-4">
      {/* Sub-header row matching reference: Heading left | Date/Shift selector + Share purple btn right */}
      <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-[22px] font-medium tracking-tight text-white sm:text-[26px]">
            PlantPulse Data Overview
          </h1>
          <SimulatedBadge />
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-[#121217] px-3.5 py-2 text-xs text-[#D6D6E2]">
            <Calendar className="h-3.5 w-3.5 text-[#9B9BA8]" />
            <select
              value={shift}
              onChange={(e) => setShift(e.target.value)}
              className="cursor-pointer appearance-none bg-transparent pr-1 text-xs font-medium text-white outline-none"
            >
              <option value="" className="bg-[#121217]">All Shifts (21d)</option>
              <option value="A" className="bg-[#121217]">Shift A · 06–14</option>
              <option value="B" className="bg-[#121217]">Shift B · 14–22</option>
              <option value="C" className="bg-[#121217]">Shift C · 22–06</option>
            </select>
            <ChevronDown className="h-3 w-3 text-[#8E8E9D]" />
          </div>

          <button
            type="button"
            onClick={() =>
              downloadAuthenticatedCsv(
                "/api/analytics/reports/export?dataset=production_runs",
                "plantpulse_production_report.csv"
              )
            }
            className="insight-purple-btn inline-flex items-center gap-2 rounded-full px-4 py-2 text-xs font-medium"
          >
            <span>Export report</span>
            <Share2 className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Main 4-column Bento Grid matching reference proportions */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        {/* LEFT 9 columns (3 KPI cards row + Line Chart & LED Comparison row) */}
        <div className="flex flex-col gap-4 xl:col-span-9">
          {/* 3 Horizontal KPI Cards */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            {/* KPI 1 */}
            <Link to="/production" className="insight-card insight-card-hover rounded-[22px] p-5">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-2 text-xs font-medium text-[#A4A4B2]">
                  <Users className="h-3.5 w-3.5 text-[#8E8E9D]" />
                  Good Units Produced
                </span>
                <span className="flex h-7 w-7 items-center justify-center rounded-full border border-white/10 text-[#A4A4B2]">
                  <ArrowUpRight className="h-3.5 w-3.5" />
                </span>
              </div>
              <div className="mt-5 flex items-center gap-3">
                <span className="text-[36px] font-normal leading-none tracking-tight tabular-nums text-white lg:text-[40px]">
                  {formatCompact(goodAnim)}
                </span>
                <span
                  className={`inline-flex items-center gap-0.5 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                    s.attainment_pct >= 90
                      ? "bg-[#94EB36] text-[#0B0B0F]"
                      : "bg-[#E34A27] text-white"
                  }`}
                >
                  {s.attainment_pct >= 90 ? (
                    <TrendingUp className="h-3 w-3" />
                  ) : (
                    <TrendingDown className="h-3 w-3" />
                  )}
                  {Math.round(s.attainment_pct)}%
                </span>
              </div>
            </Link>

            {/* KPI 2 */}
            <Link to="/quality" className="insight-card insight-card-hover rounded-[22px] p-5">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-2 text-xs font-medium text-[#A4A4B2]">
                  <AlertTriangle className="h-3.5 w-3.5 text-[#8E8E9D]" />
                  Defect Rate
                </span>
                <span className="flex h-7 w-7 items-center justify-center rounded-full border border-white/10 text-[#A4A4B2]">
                  <ArrowUpRight className="h-3.5 w-3.5" />
                </span>
              </div>
              <div className="mt-5 flex items-center gap-3">
                <span className="text-[36px] font-normal leading-none tracking-tight tabular-nums text-white lg:text-[40px]">
                  {defectAnim.toFixed(1)}%
                </span>
                <span
                  className={`inline-flex items-center gap-0.5 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                    s.defect_rate_pct <= 3.0
                      ? "bg-[#94EB36] text-[#0B0B0F]"
                      : "bg-[#E34A27] text-white"
                  }`}
                >
                  {s.defect_rate_pct <= 3.0 ? "▼" : "▲"} {s.defect_rate_pct <= 3.0 ? "Low" : "High"}
                </span>
              </div>
            </Link>

            {/* KPI 3 */}
            <Link to="/energy" className="insight-card insight-card-hover rounded-[22px] p-5">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-2 text-xs font-medium text-[#A4A4B2]">
                  <Clock className="h-3.5 w-3.5 text-[#8E8E9D]" />
                  Energy / Good Unit
                </span>
                <span className="flex h-7 w-7 items-center justify-center rounded-full border border-white/10 text-[#A4A4B2]">
                  <ArrowUpRight className="h-3.5 w-3.5" />
                </span>
              </div>
              <div className="mt-5 flex items-center gap-3">
                <span className="text-[36px] font-normal leading-none tracking-tight tabular-nums text-white lg:text-[40px]">
                  {s.kwh_per_good_unit.toFixed(2)}
                </span>
                <span
                  className={`inline-flex items-center gap-0.5 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                    s.idle_energy_share_pct < 15
                      ? "bg-[#94EB36] text-[#0B0B0F]"
                      : "bg-[#E34A27] text-white"
                  }`}
                >
                  <Zap className="h-3 w-3" />
                  {Math.round(s.idle_energy_share_pct)}% idle
                </span>
              </div>
            </Link>
          </div>

          {/* Middle Row: Main Glowing OEE Line Chart + Data-Derived Comparison LED Bars */}
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
            <div className={`insight-card chart-grid-bg rounded-[22px] p-5 ${showCompare ? "lg:col-span-8" : "lg:col-span-12"}`}>
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-[15px] font-medium text-white">Daily Plant OEE</h2>
                <span className="font-mono text-[11px] text-[#9E9EAE]">
                  Last {trendSlice.length} operating days
                </span>
              </div>
              <div className="h-[240px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={trendSlice} margin={{ top: 14, right: 8, left: -18, bottom: 0 }}>
                    <defs>
                      <linearGradient id="insightArea" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor="#8B6BFF" stopOpacity={0.42} />
                        <stop offset="95%" stopColor="#8B6BFF" stopOpacity={0.02} />
                      </linearGradient>
                      <filter id="glowLine" x="-20%" y="-20%" width="140%" height="140%">
                        <feGaussianBlur stdDeviation="2.8" result="coloredBlur" />
                        <feMerge>
                          <feMergeNode in="coloredBlur" />
                          <feMergeNode in="SourceGraphic" />
                        </feMerge>
                      </filter>
                    </defs>
                    <CartesianGrid stroke="rgba(255,255,255,0.04)" vertical={false} />
                    <XAxis
                      dataKey="date"
                      axisLine={false}
                      tickLine={false}
                      tick={{ fill: "#7C7C8C", fontSize: 11 }}
                      tickFormatter={(v) => String(v).slice(8)}
                    />
                    <YAxis
                      domain={[40, 100]}
                      axisLine={false}
                      tickLine={false}
                      tick={{ fill: "#7C7C8C", fontSize: 11 }}
                      tickFormatter={(v) => `${v}%`}
                    />
                    <Tooltip
                      cursor={{ stroke: "rgba(180,162,255,0.35)", strokeWidth: 28 }}
                      content={({ active, payload, label }) => {
                        if (!active || !payload?.length) return null;
                        const row = payload[0].payload;
                        return (
                          <div className="rounded-xl border border-white/15 bg-white px-3 py-1.5 text-center text-[#0B0B0F] shadow-xl">
                            <div className="font-mono text-xs font-bold">{Number(row.oee_pct).toFixed(1)}% OEE</div>
                            <div className="text-[10px] text-[#4C4C58]">{String(label)} · Q {row.quality_pct}%</div>
                          </div>
                        );
                      }}
                    />
                    <Area
                      type="monotone"
                      dataKey="oee_pct"
                      stroke="#E9E4FF"
                      strokeWidth={2.4}
                      fill="url(#insightArea)"
                      filter="url(#glowLine)"
                      activeDot={{ r: 5, fill: "#FFFFFF", stroke: "#8B6BFF", strokeWidth: 3 }}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            {showCompare && (
              <div className="insight-card flex flex-col justify-between rounded-[22px] p-5 lg:col-span-4">
                <div>
                  <div className="flex items-center justify-between">
                    <h2 className="text-[14px] font-medium text-white">Metric Comparison</h2>
                    <button
                      type="button"
                      onClick={() => setShowCompare(false)}
                      className="text-[#7C7C8C] hover:text-white"
                      title="Expand chart"
                    >
                      <X className="h-4 w-4" />
                    </button>
                  </div>

                  <div className="mt-4 grid grid-cols-2 gap-4">
                    <div>
                      <div className="text-[28px] font-normal leading-none tabular-nums text-white">
                        {Math.round(s.availability_pct)}
                      </div>
                      <div className="mt-1 text-[11px] text-[#8E8E9E]">Availability %</div>
                      <div className="mt-3 space-y-1.5">
                        {Array.from({ length: 8 }).map((_, i) => {
                          const lit = 8 - i <= availBars;
                          return (
                            <div
                              key={i}
                              className={`h-2.5 w-full rounded-[4px] transition-all duration-500 ${
                                lit ? "bg-[#94EB36] shadow-[0_0_8px_rgba(148,235,54,0.28)]" : "bg-[#1C1C24]"
                              }`}
                            />
                          );
                        })}
                      </div>
                    </div>

                    <div>
                      <div className="text-[28px] font-normal leading-none tabular-nums text-white">
                        {lossScore}
                      </div>
                      <div className="mt-1 text-[11px] text-[#8E8E9E]">Loss Index</div>
                      <div className="mt-3 space-y-1.5">
                        {Array.from({ length: 8 }).map((_, i) => {
                          const lit = 8 - i <= lossBars;
                          return (
                            <div
                              key={i}
                              className={`h-2.5 w-full rounded-[4px] transition-all duration-500 ${
                                lit ? "bg-[#E34A27] shadow-[0_0_8px_rgba(227,74,39,0.28)]" : "bg-[#1C1C24]"
                              }`}
                            />
                          );
                        })}
                      </div>
                    </div>
                  </div>
                </div>

                <div className="mt-4 flex items-start gap-2 rounded-xl border border-white/[0.06] bg-[#14141A] p-3 text-[11px] leading-relaxed text-[#A4A4B4]">
                  <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#B4A2FF]" />
                  <p>
                    <strong className="text-white">Diagnostic:</strong>{" "}
                    {worstMachine
                      ? `${worstMachine.code} (${worstMachine.oee_pct.toFixed(1)}% OEE) drives the largest gap.`
                      : "All machines tracking near target."}
                  </p>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* RIGHT 3 columns: Tall Activity Heatmap matching reference */}
        <div className="insight-card flex flex-col justify-between rounded-[22px] p-5 xl:col-span-3">
          <div>
            <h2 className="text-[15px] font-medium text-white">Machine Activity Heatmap</h2>
            <div className="mt-2.5 flex flex-wrap items-center gap-3 text-[10px] text-[#8E8E9E]">
              <span className="inline-flex items-center gap-1.5">
                <span className="heatmap-hatched h-2.5 w-2.5 rounded-[3px]" /> &lt;65% OEE
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-[3px] bg-[#5C44B8]" /> 65–74%
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-[3px] bg-[#9B85FF]" /> ≥75%
              </span>
            </div>

            <div className="mt-4 space-y-1.5">
              {heatRows.map((m, rIdx) => (
                <div key={m.id} className="grid grid-cols-8 items-center gap-1.5">
                  <Link
                    to={`/machines/${m.id}`}
                    className="truncate font-mono text-[9.5px] text-[#8E8E9E] hover:text-white"
                    title={m.name}
                  >
                    {m.code.replace("-0", "")}
                  </Link>
                  {heatDays.map((day, cIdx) => {
                    // Deterministic visual variation anchored directly to real machine OEE
                    const dayTrend = trendSlice[trendSlice.length - 7 + cIdx];
                    const delta = dayTrend ? dayTrend.oee_pct - s.oee_pct : ((rIdx * 3 + cIdx * 5) % 9) - 4;
                    const cellOee = m.oee_pct + delta;
                    const cls =
                      cellOee >= 75
                        ? "bg-[#9B85FF] border border-[#B9A7FF]/40"
                        : cellOee >= 65
                          ? "bg-[#5C44B8]/85 border border-[#7B5CFF]/30"
                          : "heatmap-hatched";
                    return (
                      <Link
                        key={day}
                        to={`/machines/${m.id}`}
                        title={`${m.code} · ${day}: ~${cellOee.toFixed(1)}% OEE`}
                        className={`h-7 rounded-[6px] transition-transform hover:scale-105 ${cls}`}
                      />
                    );
                  })}
                </div>
              ))}
              <div className="grid grid-cols-8 gap-1.5 pt-1 text-center text-[9.5px] text-[#757585]">
                <span />
                {heatDays.map((d) => (
                  <span key={d}>{d}</span>
                ))}
              </div>
            </div>
          </div>

          <div className="mt-5">
            {/* Segmented horizontal shift bar */}
            <div className="flex h-2 w-full overflow-hidden rounded-full bg-[#1C1C24]">
              <div className="bg-[#9B85FF]" style={{ width: `${shiftShares[0].pct}%` }} />
              <div className="bg-[#94EB36]" style={{ width: `${shiftShares[1].pct}%` }} />
              <div className="bg-[#4B4B5C]" style={{ width: `${shiftShares[2].pct}%` }} />
            </div>

            <div className="mt-3 grid grid-cols-3 gap-2">
              {shiftShares.map((sh) => (
                <div key={sh.code}>
                  <div className="text-[18px] font-normal tabular-nums text-white">{sh.pct}%</div>
                  <div className="truncate text-[10px] text-[#808090]">{sh.label.split(" ")[0]} {sh.code}</div>
                </div>
              ))}
            </div>

            <div className="mt-4 flex items-start gap-2 rounded-xl border border-white/[0.06] bg-[#14141A] p-3 text-[11px] leading-relaxed text-[#A4A4B4]">
              <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#B4A2FF]" />
              <p>
                <strong className="text-white">Rule-based note:</strong> {s.open_anomalies} active
                alert(s) from transparent formulas (SIMULATED dataset).
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* BOTTOM 3-CARD ROW: Glowing Purple Insights | Segmented Donut | Semicircular Quality Score */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        {/* Card 1: Electric Violet Insights Card */}
        <Link
          to="/anomalies"
          className="insight-purple-hero flex flex-col justify-between rounded-[22px] p-6 transition-transform hover:-translate-y-1 lg:col-span-4"
        >
          <div className="flex items-center justify-between">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-white/20 px-3 py-1 text-[11px] font-medium text-white backdrop-blur">
              <Lightbulb className="h-3.5 w-3.5" /> Insights
            </span>
            <Sparkles className="h-4 w-4 text-white/75" />
          </div>

          <p className="my-6 text-[20px] font-normal leading-snug tracking-tight text-white">
            Open alerts stand at{" "}
            <span className="inline-block rounded-full border border-white/60 bg-white/22 px-2.5 py-0.5 font-mono text-[18px] font-semibold">
              {s.open_anomalies}
            </span>{" "}
            with{" "}
            <span className="font-semibold">
              {topCauses[0]?.label.replace(/_/g, " ") || "no major loss"}
            </span>{" "}
            driving downtime across active lines.
          </p>

          {/* Segmented white pill progress indicator matching reference */}
          <div className="flex items-center gap-1.5">
            {Array.from({ length: 10 }).map((_, i) => (
              <span
                key={i}
                className={`h-4 flex-1 rounded-[5px] ${
                  i < Math.max(2, Math.min(8, s.open_anomalies))
                    ? "bg-white/95"
                    : "bg-white/22"
                }`}
              />
            ))}
          </div>
        </Link>

        {/* Card 2: Downtime Breakdown Donut (matching Audience card!) */}
        <div className="insight-card rounded-[22px] p-5 lg:col-span-4">
          <div className="mb-3 flex items-center justify-between gap-2">
            <h2 className="text-[15px] font-medium text-white">Downtime Share</h2>
            <select
              value={lineId}
              onChange={(e) => setLineId(e.target.value)}
              className="rounded-full border border-white/10 bg-[#15151C] px-3 py-1 text-[11px] text-[#D6D6E2] outline-none"
            >
              <option value="">All Lines</option>
              {lines.map((ln) => (
                <option key={ln.id} value={ln.id}>
                  {ln.code}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-1 items-center gap-3 sm:grid-cols-12">
            <div className="relative h-40 sm:col-span-5">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={topCauses}
                    dataKey="value"
                    nameKey="label"
                    innerRadius={46}
                    outerRadius={64}
                    paddingAngle={4}
                    stroke="none"
                  >
                    {topCauses.map((_entry, idx) => (
                      <Cell key={idx} fill={DONUT_COLORS[idx % DONUT_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#14141A",
                      border: "1px solid rgba(255,255,255,0.12)",
                      borderRadius: 10,
                      fontSize: 11,
                      color: "#fff",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
              <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
                <span className="font-mono text-lg font-medium text-white">
                  {Math.round(totalDtMin)}m
                </span>
                <span className="text-[10px] text-[#808090]">Total</span>
              </div>
            </div>

            <div className="space-y-2.5 sm:col-span-7">
              {topCauses.map((c, idx) => (
                <div key={c.label} className="flex items-center gap-2 text-[11px]">
                  <span
                    className="h-2 w-2 shrink-0 rounded-full"
                    style={{ backgroundColor: DONUT_COLORS[idx % DONUT_COLORS.length] }}
                  />
                  <span className="truncate text-[#C4C4D2]">{c.label.replace(/_/g, " ")}</span>
                  <span className="flex-1 border-b border-dashed border-white/10" />
                  <span className="font-mono text-white">{Math.round(c.share_pct)}%</span>
                </div>
              ))}
              <div className="mt-2 flex items-start gap-1.5 rounded-xl bg-[#14141A] px-2.5 py-2 text-[10px] text-[#9B9BA8]">
                <Info className="mt-0.5 h-3 w-3 shrink-0 text-[#B4A2FF]" />
                <span>Ranked from logged machine downtime events.</span>
              </div>
            </div>
          </div>
        </div>

        {/* Card 3: Semicircular Segmented Arc Gauge (matching Quality Score!) */}
        <Link
          to="/production"
          className="insight-card insight-card-hover flex flex-col justify-between rounded-[22px] p-5 lg:col-span-4"
        >
          <div className="flex items-center justify-between">
            <h2 className="text-[15px] font-medium text-white">OEE Quality Score</h2>
            <span className="flex h-7 w-7 items-center justify-center rounded-full border border-white/10 text-[#A4A4B2]">
              <ArrowUpRight className="h-3.5 w-3.5" />
            </span>
          </div>

          <div className="relative mx-auto mt-1 w-full max-w-[270px]">
            <svg viewBox="0 0 270 150" className="w-full overflow-visible">
              <defs>
                <linearGradient id="segGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stopColor="#6F4EFF" />
                  <stop offset="100%" stopColor="#B8A6FF" />
                </linearGradient>
              </defs>
              {Array.from({ length: totalSegments }).map((_, i) => {
                const startAngle = 180 - i * (180 / totalSegments) - 1.4;
                const endAngle = startAngle - (180 / totalSegments - 2.8);
                const rad1 = (startAngle * Math.PI) / 180;
                const rad2 = (endAngle * Math.PI) / 180;
                const x1i = cx + rInner * Math.cos(rad1);
                const y1i = cy - rInner * Math.sin(rad1);
                const x1o = cx + rOuter * Math.cos(rad1);
                const y1o = cy - rOuter * Math.sin(rad1);
                const x2o = cx + rOuter * Math.cos(rad2);
                const y2o = cy - rOuter * Math.sin(rad2);
                const x2i = cx + rInner * Math.cos(rad2);
                const y2i = cy - rInner * Math.sin(rad2);
                const lit = i < filledSegments;
                return (
                  <path
                    key={i}
                    d={`M ${x1i} ${y1i} L ${x1o} ${y1o} L ${x2o} ${y2o} L ${x2i} ${y2i} Z`}
                    fill={lit ? "url(#segGrad)" : "#25252E"}
                    rx="3"
                    className="transition-all duration-500"
                    style={{
                      filter: lit ? "drop-shadow(0 0 4px rgba(139,107,255,0.35))" : "none",
                    }}
                  />
                );
              })}
            </svg>
            <div className="pointer-events-none absolute inset-x-0 bottom-3 text-center">
              <div className="text-[36px] font-normal leading-none tracking-tight tabular-nums text-white">
                {Math.round(oeeAnim)}%
              </div>
              <div className="mt-1 text-xs text-[#8E8E9E]">Weighted Plant OEE</div>
            </div>
          </div>
        </Link>
      </div>
    </div>
  );
};
