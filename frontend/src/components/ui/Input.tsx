import { forwardRef } from "react";
import type { InputHTMLAttributes } from "react";

import { cn } from "../../lib/utils";

export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement>>(
  ({ className, type = "text", ...props }, ref) => (
    <input
      ref={ref}
      type={type}
      className={cn(
        "h-11 w-full rounded-md border border-line-strong bg-surface px-3 text-sm text-ink transition placeholder:text-muted hover:border-[#98a39c] focus:border-accent focus:shadow-[0_0_0_3px_rgba(15,118,110,0.18)] disabled:bg-subtle disabled:text-muted",
        className,
      )}
      {...props}
    />
  ),
);

Input.displayName = "Input";
