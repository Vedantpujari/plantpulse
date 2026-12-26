import React from "react";
import { SimulatedBadge } from "./Badges";

interface ChartCardProps {
  title: string;
  subtitle?: string;
  isSimulated?: boolean;
  rightSlot?: React.ReactNode;
  children: React.ReactNode;
}

export const ChartCard: React.FC<ChartCardProps> = ({
  title,
  subtitle,
  isSimulated,
  rightSlot,
  children,
}) => (
  <div className="insight-card rounded-[20px] p-5">
    <div className="mb-4 flex flex-wrap items-start justify-between gap-2">
      <div>
        <h3 className="text-[15px] font-medium tracking-tight text-white">{title}</h3>
        {subtitle && <p className="mt-0.5 text-xs text-[#7E7E8C]">{subtitle}</p>}
      </div>
      <div className="flex items-center gap-2">
        {isSimulated && <SimulatedBadge compact />}
        {rightSlot}
      </div>
    </div>
    {children}
  </div>
);
