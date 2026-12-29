import { forwardRef } from "react";
import type { TextareaHTMLAttributes } from "react";

import { cn } from "../../lib/utils";

export const Textarea = forwardRef<
  HTMLTextAreaElement,
  TextareaHTMLAttributes<HTMLTextAreaElement>
>(({ className, ...props }, ref) => (
  <textarea
    ref={ref}
    className={cn(
      "w-full resize-none rounded-md border border-line-strong bg-surface px-3 py-3 text-sm leading-6 text-ink transition placeholder:text-muted hover:border-[#98a39c] focus:border-accent focus:shadow-[0_0_0_3px_rgba(15,118,110,0.18)] disabled:bg-subtle disabled:text-muted",
      className,
    )}
    {...props}
  />
));

Textarea.displayName = "Textarea";
