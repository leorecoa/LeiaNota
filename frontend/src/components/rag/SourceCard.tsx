import { BookOpenCheck } from "lucide-react";

import type { Source } from "../../lib/types";
import { compactId, formatScore, getMetadataLabel } from "../../lib/utils";
import { SurfaceCard } from "../ui/SurfaceCard";
import { StatusBadge } from "../ui/StatusBadge";

interface SourceCardProps {
  source: Source;
}

export function SourceCard({ source }: SourceCardProps) {
  const page = getMetadataLabel(source.metadata, "page");
  const paragraph = getMetadataLabel(source.metadata, "paragraph");
  const section = getMetadataLabel(source.metadata, "section");

  return (
    <SurfaceCard className="p-4">
      <div className="flex items-start gap-3">
        <div className="grid h-9 w-9 shrink-0 place-items-center rounded-md border border-success-line bg-success-soft text-success">
          <BookOpenCheck className="h-4 w-4" aria-hidden="true" />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-start justify-between gap-2">
            <div className="min-w-0">
              <h3 className="truncate text-sm font-bold text-ink">
                [{source.index}] {source.file_name}
              </h3>
              <p className="mt-1 text-xs text-muted">{compactId(source.chunk_id)}</p>
            </div>
            <StatusBadge label={`Relevância ${formatScore(source.score).replace(".", ",")}`} tone="success" />
          </div>

          <div className="mt-3 flex flex-wrap gap-2">
            {page !== "-" ? <StatusBadge label={`Página ${page}`} /> : null}
            {paragraph !== "-" ? <StatusBadge label={`Parágrafo ${paragraph}`} /> : null}
            {section !== "-" ? <StatusBadge label={section} tone="info" /> : null}
          </div>

          <p className="mt-3 line-clamp-5 text-sm leading-6 text-secondary">
            {source.excerpt}
          </p>
        </div>
      </div>
    </SurfaceCard>
  );
}
