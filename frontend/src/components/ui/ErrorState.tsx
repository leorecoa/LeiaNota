import { AlertTriangle } from "lucide-react";

import { cn } from "../../lib/utils";

interface ErrorStateProps {
  title?: string;
  message: string;
  className?: string;
}

export function ErrorState({
  title = "Erro",
  message,
  className,
}: ErrorStateProps) {
  return (
    <div
      className={cn(
        "flex gap-3 rounded-md border border-danger-line bg-danger-soft p-4 text-sm text-danger",
        className,
      )}
    >
      <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-danger" aria-hidden="true" />
      <div>
        <p className="font-bold text-danger">{title}</p>
        <p className="mt-1 leading-6 text-danger">{message}</p>
      </div>
    </div>
  );
}
