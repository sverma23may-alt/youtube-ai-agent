import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cn } from "../../lib/utils";

const variants = {
  default:
    "bg-accent text-white hover:bg-accent-hover shadow-lg shadow-accent/20",
  secondary:
    "bg-glass text-gray-200 hover:bg-glass-hover border border-glass-border",
  ghost: "text-gray-300 hover:bg-glass-hover",
  danger: "bg-danger/20 text-danger border border-danger/30 hover:bg-danger/30",
  outline:
    "border border-glass-border text-gray-200 hover:bg-glass-hover bg-transparent",
};

const sizes = {
  sm: "h-8 px-3 text-xs",
  md: "h-10 px-4 text-sm",
  lg: "h-12 px-6 text-base",
};

type Props = {
  className?: string;
  variant?: keyof typeof variants;
  size?: keyof typeof sizes;
  asChild?: boolean;
  disabled?: boolean;
  children?: React.ReactNode;
  onClick?: () => void;
};

export const Button = React.forwardRef<HTMLButtonElement, Props>(
  (
    {
      className,
      variant = "default",
      size = "md",
      asChild = false,
      disabled,
      children,
      onClick,
    },
    ref
  ) => {
    const Comp = asChild ? Slot : "button";
    return (
      <Comp
        ref={ref}
        className={cn(
          "inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-all duration-200 cursor-pointer disabled:opacity-40 disabled:pointer-events-none",
          variants[variant],
          sizes[size],
          className
        )}
        disabled={disabled}
        onClick={onClick}
      >
        {children}
      </Comp>
    );
  }
);

Button.displayName = "Button";
