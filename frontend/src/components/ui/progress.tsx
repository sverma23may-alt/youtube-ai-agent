import { cn } from "../../lib/utils";

type Props = {
  className?: string;
  value: number;
  max?: number;
  label?: boolean;
};

export function Progress({ className, value, max = 100, label = true }: Props) {
  const pct = Math.min(100, Math.max(0, (value / max) * 100));
  return (
    <div className={cn("flex items-center gap-2", className)}>
      <div className="flex-1 h-2 rounded-full bg-white/10 overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-500"
          style={{
            width: `${pct}%`,
            background:
              pct >= 100
                ? "linear-gradient(90deg, #34d399, #10b981)"
                : "linear-gradient(90deg, #818cf8, #6366f1)",
          }}
        />
      </div>
      {label && (
        <span className="text-xs text-muted min-w-[3ch] text-right">
          {Math.round(pct)}%
        </span>
      )}
    </div>
  );
}
