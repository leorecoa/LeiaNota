import { LoaderCircle } from "lucide-react";

import { cn } from "../../lib/utils";

interface LoadingStateProps {
  label?: string;
  className?: string;
}

export function LoadingState({
  label = "Carregando",
  className,
}: LoadingStateProps) {
  return (
    <div
      className={cn(
        "flex min-h-32 items-center justify-center gap-3 rounded-md border border-line bg-surface text-sm font-semibold text-secondary",
        className,
      )}
    >
      <LoaderCircle className="h-5 w-5 animate-spin text-accent" aria-hidden="true" />
      {label}
    </div>
  );
}
