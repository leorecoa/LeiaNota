import type { HTMLAttributes } from "react";

import { cn } from "../../lib/utils";

interface SurfaceCardProps extends HTMLAttributes<HTMLDivElement> {
  elevated?: boolean;
}

export function SurfaceCard({
  className,
  elevated = false,
  ...props
}: SurfaceCardProps) {
  return (
    <div
      className={cn(
        "surface-card",
        elevated && "shadow-card",
        className,
      )}
      {...props}
    />
  );
}
