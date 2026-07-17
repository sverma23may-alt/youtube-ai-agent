import type { ReactNode } from "react";
import { cn } from "../../lib/utils";

type Props = {
  className?: string;
  children?: ReactNode;
  variant?: "success" | "warning" | "danger" | "info" | "default";
};

const styles: Record<string, string> = {
  success: "bg-success/20 text-success border-success/30",
  warning: "bg-warning/20 text-warning border-warning/30",
  danger: "bg-danger/20 text-danger border-danger/30",
  info: "bg-accent/20 text-accent border-accent/30",
  default: "bg-glass text-gray-300 border-glass-border",
};

export function Badge({ className, children, variant = "default" }: Props) {
  return (
    <span
      className={cn(
        "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border",
        styles[variant],
        className
      )}
    >
      {children}
    </span>
  );
}
