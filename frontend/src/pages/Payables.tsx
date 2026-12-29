import { useCallback, useEffect, useState } from "react";
import { Download, FileUp, ReceiptText } from "lucide-react";

import {
  approvePayable,
  exportPayablesCsv,
  extractPayable,
  listPayables,
  rejectPayable,
  updatePayable,
} from "../lib/api";
import type {
  ApiRequestOptions,
  PayableItem,
  PayableStatus,
} from "../lib/types";
import { Button } from "../components/ui/Button";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorState } from "../components/ui/ErrorState";
import { SurfaceCard } from "../components/ui/SurfaceCard";
import { LoadingState } from "../components/ui/LoadingState";
import { PayableReviewPanel } from "../components/contas-a-pagar/PayableReviewPanel";
import { PayableRow } from "../components/contas-a-pagar/PayableRow";
import {
  payableDraftFrom,
  type PayableDraft,
} from "../components/contas-a-pagar/payablePresentation";

function amountFromInput(value: string): string | null {
  const cleaned = value.replace(/[R$\s]/g, "");
  if (!cleaned) return null;
  return cleaned.includes(",")
    ? cleaned.replace(/\./g, "").replace(",", ".")
    : cleaned;
}

export function Payables({ tenantId, apiToken }: ApiRequestOptions) {
  const options = { tenantId, apiToken };
  const [payables, setPayables] = useState<PayableItem[]>([]);
  const [statusFilter, setStatusFilter] = useState<PayableStatus | "">("");
  const [selected, setSelected] = useState<PayableItem | null>(null);
  const [draft, setDraft] = useState<PayableDraft | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isBusy, setIsBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setIsLoading(true);
    try {
      const response = await listPayables(statusFilter, options);
      setPayables(response.payables);
      setError(null);
    } catch (caught) {
      setError(
        caught instanceof Error ? caught.message : "Não foi possível listar.",
      );
    } finally {
      setIsLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter, tenantId, apiToken]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const select = (payable: PayableItem) => {
    setSelected(payable);
    setDraft(payableDraftFrom(payable));
    setNotice(null);
  };

  const run = async (action: () => Promise<PayableItem>, message: string) => {
    setIsBusy(true);
    setActionError(null);
    setNotice(null);
    try {
      const updated = await action();
      select(updated);
      setNotice(message);
      await refresh();
    } catch (caught) {
      setActionError(
        caught instanceof Error ? caught.message : "Ação não concluída.",
      );
    } finally {
      setIsBusy(false);
    }
  };

  const handleExtract = () => {
    if (!file) return;
    void run(async () => {
      const created = await extractPayable(file, options);
      setFile(null);
      return created;
    }, "Conta extraída. Confira os campos antes de aprovar.");
  };

  const handleSave = () => {
    if (!selected || !draft) return;
    void run(
      () =>
        updatePayable(
          selected.id,
          {
            supplier_name: draft.supplier_name || null,
            supplier_document: draft.supplier_document || null,
            document_number: draft.document_number || null,
            amount: amountFromInput(draft.amount),
            due_date: draft.due_date || null,
            issue_date: draft.issue_date || null,
            barcode: draft.barcode || null,
          },
          options,
        ),
      "Correções salvas.",
    );
  };

  const handleExport = async () => {
    setIsBusy(true);
    try {
      const blob = await exportPayablesCsv(statusFilter, options);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "contas-a-pagar.csv";
      link.click();
      URL.revokeObjectURL(url);
    } catch (caught) {
      setActionError(
        caught instanceof Error ? caught.message : "Exportação falhou.",
      );
    } finally {
      setIsBusy(false);
    }
  };

  return (
    <div className="grid gap-5">
      <SurfaceCard className="p-5">
        <h2 className="text-base font-bold text-ink">
          Enviar nota ou boleto
        </h2>
        <p className="mt-1 text-sm leading-6 text-muted">
          O LeiaNota extrai fornecedor, valor, vencimento e número do
          documento. Você confere e corrige antes de aprovar.
        </p>
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <label className="flex min-h-11 w-full max-w-md cursor-pointer items-center gap-3 rounded-md border border-line-strong bg-surface px-3 text-sm text-secondary transition hover:border-[#98a39c]">
            <input
              type="file"
              accept=".pdf,.txt,.md,.json,.html,.docx"
              className="peer sr-only"
              aria-label="Arquivo da nota ou boleto"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
            />
            <span className="shrink-0 rounded border border-line bg-subtle px-2 py-1 font-semibold text-ink peer-focus-visible:outline peer-focus-visible:outline-2 peer-focus-visible:outline-accent">
              Escolher arquivo
            </span>
            <span className="min-w-0 truncate">
              {file?.name ?? "Nenhum arquivo escolhido"}
            </span>
          </label>
          <Button
            onClick={handleExtract}
            disabled={!file || isBusy}
            icon={<FileUp className="h-4 w-4" aria-hidden="true" />}
          >
            Extrair conta
          </Button>
        </div>
      </SurfaceCard>

      {actionError ? <ErrorState message={actionError} /> : null}
      {error && payables.length > 0 ? <ErrorState message={error} /> : null}
      {notice ? (
        <p className="rounded-md border border-success-line bg-success-soft p-4 text-sm font-semibold text-success">
          {notice}
        </p>
      ) : null}

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(340px,420px)]">
        <SurfaceCard className="overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line p-5">
            <div>
              <h2 className="text-base font-bold text-ink">Contas a pagar</h2>
              <p className="mt-1 text-sm text-muted">Selecione uma conta para conferir os campos extraídos.</p>
            </div>
            <div className="flex flex-wrap gap-2">
              <select
                aria-label="Filtrar por status"
                value={statusFilter}
                onChange={(event) =>
                  setStatusFilter(event.target.value as PayableStatus | "")
                }
                className="h-11 rounded-md border border-line-strong bg-surface px-3 text-sm font-semibold text-ink"
              >
                <option value="">Todas</option>
                <option value="pending_review">A conferir</option>
                <option value="approved">Aprovadas</option>
                <option value="rejected">Rejeitadas</option>
              </select>
              <Button
                variant="secondary"
                onClick={() => void handleExport()}
                disabled={isBusy}
                icon={<Download className="h-4 w-4" aria-hidden="true" />}
              >
                Exportar CSV
              </Button>
            </div>
          </div>

          <div className="hidden grid-cols-[minmax(0,1.5fr)_6.75rem_7.25rem_6.5rem] gap-4 border-b border-line bg-subtle px-5 py-2 text-xs font-bold uppercase tracking-[0.08em] text-muted md:grid">
            <span>Fornecedor</span>
            <span>Vencimento</span>
            <span className="text-right">Valor</span>
            <span>Status</span>
          </div>
          <div>
            {isLoading ? (
              <div className="p-5">
                <LoadingState label="Carregando contas" />
              </div>
            ) : error && payables.length === 0 ? (
              <div className="p-5">
                <ErrorState message="A lista não foi carregada. Use Atualizar ou tente novamente em instantes." />
              </div>
            ) : payables.length === 0 ? (
              <div className="p-5">
                <EmptyState
                  title="Nenhuma conta aqui"
                  description="Envie uma nota ou boleto para extrair a primeira conta a pagar."
                  icon={<ReceiptText className="h-5 w-5" aria-hidden="true" />}
                />
              </div>
            ) : (
              payables.map((payable) => (
                <PayableRow
                  key={payable.id}
                  payable={payable}
                  selected={selected?.id === payable.id}
                  onSelect={select}
                />
              ))
            )}
          </div>
        </SurfaceCard>

        <PayableReviewPanel
          selected={selected}
          draft={draft}
          isBusy={isBusy}
          onDraftChange={setDraft}
          onSave={handleSave}
          onApprove={() => {
            if (!selected) return;
            void run(
              () => approvePayable(selected.id, options),
              "Conta aprovada.",
            );
          }}
          onReject={() => {
            if (!selected) return;
            void run(
              () => rejectPayable(selected.id, options),
              "Conta rejeitada.",
            );
          }}
        />
      </div>
    </div>
  );
}
