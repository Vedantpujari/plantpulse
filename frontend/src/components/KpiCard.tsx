import React from "react";
import { Info } from "lucide-react";

interface KpiCardProps {
  label: string;
  value: string | number;
  unit?: string;
  subtext?: string;
  formula?: string;
  tone?: "default" | "good" | "warn" | "bad" | "info";
}

const BADGE_CLASS: Record<string, string> = {
  default: "bg-white/10 text-[#E6E6EE]",
  good: "bg-[#94EB36] text-[#0B0B0F]",
  warn: "bg-[#D8C28C] text-[#141418]",
  bad: "bg-[#E34A27] text-white",
  info: "bg-[#8B6BFF] text-white",
};

export const KpiCard: React.FC<KpiCardProps> = ({
  label,
  value,
  unit,
  subtext,
  formula,
  tone = "default",
}) => (
  <div className="insight-card insight-card-hover rounded-[20px] p-5">
    <div className="flex items-center justify-between gap-2">
      <span className="text-xs font-medium text-[#9B9BA8]">{label}</span>
      {formula && (
        <span
          className="flex h-6 w-6 cursor-help items-center justify-center rounded-full border border-white/10 text-[#9B9BA8] transition-colors hover:border-[#A18CFF]/40 hover:text-white"
          title={formula}
        >
          <Info className="h-3 w-3" />
        </span>
      )}
    </div>
    <div className="mt-4 flex flex-wrap items-center gap-2.5">
      <span className="text-[32px] font-normal leading-none tracking-tight tabular-nums text-white">
        {value}
      </span>
      {unit && (
        <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${BADGE_CLASS[tone]}`}>
          {unit}
        </span>
      )}
    </div>
    {subtext && <p className="mt-2.5 text-[11px] text-[#808090]">{subtext}</p>}
  </div>
);
