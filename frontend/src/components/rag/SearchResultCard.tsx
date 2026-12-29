import { FileText } from "lucide-react";

import type { SearchResult } from "../../lib/types";
import { compactId, formatScore, getMetadataLabel } from "../../lib/utils";
import { SurfaceCard } from "../ui/SurfaceCard";
import { StatusBadge } from "../ui/StatusBadge";

interface SearchResultCardProps {
  result: SearchResult;
}

export function SearchResultCard({ result }: SearchResultCardProps) {
  const page = getMetadataLabel(result.metadata, "page");
  const paragraph = getMetadataLabel(result.metadata, "paragraph");
  const source = getMetadataLabel(result.metadata, "source");
  const contentType = getMetadataLabel(result.metadata, "content_type");

  return (
    <SurfaceCard className="p-4 transition hover:border-line-strong hover:bg-subtle">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex min-w-0 gap-3">
          <div className="grid h-10 w-10 shrink-0 place-items-center rounded-md border border-line bg-navy-soft text-navy">
            <FileText className="h-5 w-5" aria-hidden="true" />
          </div>
          <div className="min-w-0">
            <h3 className="truncate text-sm font-bold text-ink">{result.file_name}</h3>
            <p className="mt-1 text-xs text-muted">
              {compactId(result.document_id)} / {compactId(result.chunk_id)}
            </p>
          </div>
        </div>
        <StatusBadge label={`Relevância ${formatScore(result.score).replace(".", ",")}`} tone="info" />
      </div>

      <p className="mt-4 whitespace-pre-wrap text-sm leading-6 text-secondary">
        {result.content}
      </p>

      <div className="mt-4 flex flex-wrap gap-2">
        {source !== "-" ? <StatusBadge label={`Origem: ${source}`} /> : null}
        {contentType !== "-" ? (
          <StatusBadge label={`Tipo: ${contentType}`} />
        ) : null}
        {page !== "-" ? <StatusBadge label={`Página ${page}`} tone="success" /> : null}
        {paragraph !== "-" ? (
          <StatusBadge label={`Parágrafo ${paragraph}`} tone="success" />
        ) : null}
      </div>
    </SurfaceCard>
  );
}
