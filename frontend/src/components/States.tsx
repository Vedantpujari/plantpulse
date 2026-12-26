import React from "react";
import { AlertTriangle, Inbox } from "lucide-react";

export const LoadingState: React.FC<{ label?: string }> = ({
  label = "Loading PlantPulse analytics...",
}) => (
  <div className="insight-card flex min-h-[260px] flex-col items-center justify-center gap-4 rounded-[20px] p-8">
    <div className="skeleton-shimmer h-3 w-48 rounded-full" />
    <div className="grid w-full max-w-md grid-cols-3 gap-3">
      <div className="skeleton-shimmer h-16 rounded-xl" />
      <div className="skeleton-shimmer h-16 rounded-xl" />
      <div className="skeleton-shimmer h-16 rounded-xl" />
    </div>
    <span className="text-xs text-[#7E7E8C]">{label}</span>
  </div>
);

export const ErrorState: React.FC<{ message: string; onRetry?: () => void }> = ({
  message,
  onRetry,
}) => (
  <div className="insight-card flex min-h-[220px] flex-col items-center justify-center gap-3 rounded-[20px] border border-[#E34A27]/40 p-8 text-center">
    <AlertTriangle className="h-6 w-6 text-[#FF7E61]" />
    <p className="max-w-md text-sm text-[#FFD2C7]">{message}</p>
    {onRetry && (
      <button
        onClick={onRetry}
        className="rounded-full border border-[#E34A27]/50 bg-[#E34A27]/20 px-4 py-1.5 text-xs font-semibold text-white hover:bg-[#E34A27]/35"
      >
        Retry
      </button>
    )}
  </div>
);

export const EmptyState: React.FC<{
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ title, description, action }) => (
  <div className="insight-card flex min-h-[220px] flex-col items-center justify-center gap-2 rounded-[20px] border-dashed p-8 text-center">
    <Inbox className="h-6 w-6 text-[#A18CFF]" />
    <p className="text-sm font-medium text-white">{title}</p>
    <p className="max-w-md text-xs text-[#8C8C99]">{description}</p>
    {action && <div className="mt-2">{action}</div>}
  </div>
);
