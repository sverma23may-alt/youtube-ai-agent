import { cn } from "../../lib/utils";
import type { ReactNode } from "react";

type CardProps = {
  className?: string;
  children?: ReactNode;
  onClick?: () => void;
};

export function Card({ className, children, onClick }: CardProps) {
  return (
    <div
      className={cn(
        "glass rounded-xl p-5 transition-all duration-200",
        onClick && "cursor-pointer hover:bg-glass-hover",
        className
      )}
      onClick={onClick}
    >
      {children}
    </div>
  );
}

export function CardHeader({ className, children }: CardProps) {
  return (
    <div className={cn("flex items-center justify-between mb-3", className)}>
      {children}
    </div>
  );
}

export function CardTitle({ className, children }: CardProps) {
  return (
    <h3 className={cn("text-base font-semibold text-white", className)}>
      {children}
    </h3>
  );
}

export function CardContent({ className, children }: CardProps) {
  return <div className={cn("", className)}>{children}</div>;
}
