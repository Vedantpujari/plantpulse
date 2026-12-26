import React from "react";
import { FlaskConical, FileSpreadsheet, Radio } from "lucide-react";

const STATUS_STYLES: Record<string, string> = {
  running: "bg-[#94EB36]/18 text-[#A9F454] border-[#94EB36]/40",
  idle: "bg-[#A18CFF]/16 text-[#C7B9FF] border-[#A18CFF]/35",
  breakdown: "bg-[#E34A27]/20 text-[#FF7E61] border-[#E34A27]/45",
  maintenance: "bg-[#7B5CFF]/20 text-[#BFB0FF] border-[#7B5CFF]/40",
  offline: "bg-white/8 text-[#9B9BA8] border-white/15",
  open: "bg-[#A18CFF]/16 text-[#C7B9FF] border-[#A18CFF]/35",
  assigned: "bg-[#7B5CFF]/20 text-[#BFB0FF] border-[#7B5CFF]/40",
  in_progress: "bg-[#8B6BFF]/22 text-[#D5C9FF] border-[#8B6BFF]/45",
  acknowledged: "bg-[#A18CFF]/18 text-[#D0C4FF] border-[#A18CFF]/40",
  work_order_created: "bg-[#8B6BFF]/22 text-[#D5C9FF] border-[#8B6BFF]/45",
  resolved: "bg-[#94EB36]/18 text-[#A9F454] border-[#94EB36]/40",
  verified: "bg-[#94EB36]/22 text-[#B6F76D] border-[#94EB36]/50",
  dismissed: "bg-white/8 text-[#8D8D99] border-white/14",
  completed: "bg-[#94EB36]/18 text-[#A9F454] border-[#94EB36]/40",
  partial: "bg-[#D8C28C]/18 text-[#EAD7A7] border-[#D8C28C]/38",
  failed: "bg-[#E34A27]/20 text-[#FF7E61] border-[#E34A27]/45",
};

const SEVERITY_STYLES: Record<string, string> = {
  critical: "bg-[#E34A27]/25 text-[#FF886D] border-[#E34A27]/55",
  high: "bg-[#E34A27]/18 text-[#FF7E61] border-[#E34A27]/40",
  medium: "bg-[#A18CFF]/18 text-[#CBBFFF] border-[#A18CFF]/40",
  low: "bg-white/8 text-[#B4B4C2] border-white/15",
};

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const cls = STATUS_STYLES[status] || "bg-white/8 text-[#B4B4C2] border-white/15";
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[10px] font-medium uppercase tracking-wider ${cls}`}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {status.replace(/_/g, " ")}
    </span>
  );
};

export const SeverityBadge: React.FC<{ severity: string }> = ({ severity }) => {
  const cls = SEVERITY_STYLES[severity] || SEVERITY_STYLES.low;
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider ${cls}`}>
      {severity}
    </span>
  );
};

export const SimulatedBadge: React.FC<{ compact?: boolean }> = ({ compact }) => (
  <span
    title="Demo/simulated data — not live factory telemetry"
    className="inline-flex items-center gap-1 rounded-full border border-[#A18CFF]/35 bg-[#7B5CFF]/15 px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-[#CEC2FF]"
  >
    <FlaskConical className="h-3 w-3" />
    {compact ? "SIM" : "SIMULATED"}
  </span>
);

export const SourceBadge: React.FC<{ source: string }> = ({ source }) => {
  if (source === "manual_csv") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-white/12 bg-white/6 px-2 py-0.5 text-[10px] font-medium text-[#C2C2CF]">
        <FileSpreadsheet className="h-3 w-3 text-[#CBBFFF]" />
        CSV LOG
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full border border-[#8B6BFF]/35 bg-[#7B5CFF]/14 px-2 py-0.5 text-[10px] font-medium text-[#C7B9FF]">
      <Radio className="h-3 w-3" />
      {source === "api_gateway" ? "API FEED" : "SIM STREAM"}
    </span>
  );
};

export const RoleBadge: React.FC<{ role: string }> = ({ role }) => (
  <span className="inline-flex items-center rounded-full border border-[#A18CFF]/35 bg-[#7B5CFF]/18 px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-[#DCD3FF]">
    {role.replace(/_/g, " ")}
  </span>
);
