import type { ReactNode } from "react";
import { Inbox } from "lucide-react";

import { cn } from "../../lib/utils";

interface EmptyStateProps {
  title: string;
  description?: string;
  icon?: ReactNode;
  className?: string;
}

export function EmptyState({
  title,
  description,
  icon,
  className,
}: EmptyStateProps) {
  return (
    <div
      className={cn(
        "grid min-h-48 place-items-center rounded-md border border-dashed border-line-strong bg-subtle/60 p-8 text-center",
        className,
      )}
    >
      <div className="grid max-w-md gap-3 justify-items-center">
        <div className="grid h-11 w-11 place-items-center rounded-md border border-line bg-surface text-navy">
          {icon ?? <Inbox className="h-5 w-5" aria-hidden="true" />}
        </div>
        <div>
          <h3 className="text-base font-bold text-ink">{title}</h3>
          {description ? (
            <p className="mt-1 text-sm leading-6 text-muted">{description}</p>
          ) : null}
        </div>
      </div>
    </div>
  );
}
