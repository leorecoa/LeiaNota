import { useCallback, useEffect, useState } from "react";
import type { ChangeEvent } from "react";
import { Check, Download, FileUp, ReceiptText, X } from "lucide-react";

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
import { GlassCard } from "../components/ui/GlassCard";
import { Input } from "../components/ui/Input";
import { LoadingState } from "../components/ui/LoadingState";
import { StatusBadge } from "../components/ui/StatusBadge";

const STATUS_LABEL: Record<PayableStatus, string> = {
  pending_review: "A conferir",
  approved: "Aprovada",
  rejected: "Rejeitada",
};

const STATUS_TONE = {
  pending_review: "warning",
  approved: "success",
  rejected: "danger",
} as const;

const FIELD_LABEL: Record<string, string> = {
  supplier_name: "fornecedor",
  amount: "valor",
  due_date: "vencimento",
  document_number: "número do documento",
};

function formatAmount(amount: string | null): string {
  if (!amount) return "—";
  return Number(amount).toLocaleString("pt-BR", {
    style: "currency",
    currency: "BRL",
  });
}

function formatDate(value: string | null): string {
  if (!value) return "—";
  const [year, month, day] = value.split("-");
  return `${day}/${month}/${year}`;
}

function amountToInput(amount: string | null): string {
  return amount ? amount.replace(".", ",") : "";
}

function amountFromInput(value: string): string | null {
  const cleaned = value.replace(/[R$\s]/g, "");
  if (!cleaned) return null;
  return cleaned.includes(",")
    ? cleaned.replace(/\./g, "").replace(",", ".")
    : cleaned;
}

interface Draft {
  supplier_name: string;
  supplier_document: string;
  document_number: string;
  amount: string;
  due_date: string;
  issue_date: string;
  barcode: string;
}

function draftFrom(payable: PayableItem): Draft {
  return {
    supplier_name: payable.supplier_name ?? "",
    supplier_document: payable.supplier_document ?? "",
    document_number: payable.document_number ?? "",
    amount: amountToInput(payable.amount),
    due_date: payable.due_date ?? "",
    issue_date: payable.issue_date ?? "",
    barcode: payable.barcode ?? "",
  };
}

export function Payables({ tenantId, apiToken }: ApiRequestOptions) {
  const options = { tenantId, apiToken };
  const [payables, setPayables] = useState<PayableItem[]>([]);
  const [statusFilter, setStatusFilter] = useState<PayableStatus | "">("");
  const [selected, setSelected] = useState<PayableItem | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isBusy, setIsBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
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
    setDraft(draftFrom(payable));
    setNotice(null);
  };

  const run = async (action: () => Promise<PayableItem>, message: string) => {
    setIsBusy(true);
    setError(null);
    try {
      const updated = await action();
      select(updated);
      setNotice(message);
      await refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Ação não concluída.");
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
      setError(caught instanceof Error ? caught.message : "Exportação falhou.");
    } finally {
      setIsBusy(false);
    }
  };

  const field = (
    label: string,
    key: keyof Draft,
    type = "text",
    placeholder = "",
  ) => (
    <label className="grid gap-1.5 text-sm font-bold text-slate-300">
      {label}
      <Input
        type={type}
        value={draft?.[key] ?? ""}
        placeholder={placeholder}
        disabled={!selected || selected.status !== "pending_review" || isBusy}
        onChange={(event: ChangeEvent<HTMLInputElement>) =>
          setDraft((current) =>
            current ? { ...current, [key]: event.target.value } : current,
          )
        }
      />
    </label>
  );

  return (
    <div className="grid gap-5">
      <GlassCard className="p-5">
        <h2 className="text-base font-black text-white">
          Enviar nota ou boleto
        </h2>
        <p className="mt-1 text-sm leading-6 text-slate-400">
          O LeiaNota extrai fornecedor, valor, vencimento e número do
          documento. Você confere e corrige antes de aprovar.
        </p>
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <Input
            type="file"
            accept=".pdf,.txt,.md,.json,.html,.docx"
            className="max-w-md"
            aria-label="Arquivo da nota ou boleto"
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          />
          <Button
            onClick={handleExtract}
            disabled={!file || isBusy}
            icon={<FileUp className="h-4 w-4" aria-hidden="true" />}
          >
            Extrair conta
          </Button>
        </div>
      </GlassCard>

      {error ? <ErrorState message={error} /> : null}
      {notice ? (
        <p className="rounded-lg border border-emerald-300/25 bg-emerald-400/10 p-4 text-sm font-bold text-emerald-100">
          {notice}
        </p>
      ) : null}

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(340px,460px)]">
        <GlassCard className="p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-base font-black text-white">Contas a pagar</h2>
            <div className="flex flex-wrap gap-2">
              <select
                aria-label="Filtrar por status"
                value={statusFilter}
                onChange={(event) =>
                  setStatusFilter(event.target.value as PayableStatus | "")
                }
                className="h-11 rounded-md border border-white/10 bg-white/[0.07] px-3 text-sm font-bold text-slate-100"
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

          <div className="mt-4 grid gap-3">
            {isLoading ? (
              <LoadingState label="Carregando contas" />
            ) : payables.length === 0 ? (
              <EmptyState
                title="Nenhuma conta aqui"
                description="Envie uma nota ou boleto para extrair a primeira conta a pagar."
                icon={<ReceiptText className="h-5 w-5" aria-hidden="true" />}
              />
            ) : (
              payables.map((payable) => (
                <button
                  key={payable.id}
                  type="button"
                  onClick={() => select(payable)}
                  className={`rounded-lg border p-4 text-left transition ${
                    selected?.id === payable.id
                      ? "border-cyan-300/40 bg-cyan-300/10"
                      : "border-white/10 bg-white/[0.04] hover:bg-white/[0.07]"
                  }`}
                >
                  <span className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-black text-white">
                      {payable.supplier_name || "Fornecedor não identificado"}
                    </span>
                    <StatusBadge
                      label={STATUS_LABEL[payable.status]}
                      tone={STATUS_TONE[payable.status]}
                    />
                  </span>
                  <span className="mt-2 block text-sm text-slate-400">
                    {formatAmount(payable.amount)} · vence{" "}
                    {formatDate(payable.due_date)} · documento{" "}
                    {payable.document_number || "—"} · {payable.file_name}
                  </span>
                  {payable.missing_fields.length > 0 ? (
                    <span className="mt-1 block text-sm font-bold text-amber-200">
                      Falta preencher:{" "}
                      {payable.missing_fields
                        .map((name) => FIELD_LABEL[name] ?? name)
                        .join(", ")}
                    </span>
                  ) : null}
                </button>
              ))
            )}
          </div>
        </GlassCard>

        <GlassCard className="p-5">
          <h2 className="text-base font-black text-white">Conferência</h2>
          {!selected || !draft ? (
            <p className="mt-2 text-sm leading-6 text-slate-400">
              Selecione uma conta da lista ou envie um documento para conferir
              os campos extraídos.
            </p>
          ) : (
            <div className="mt-4 grid gap-3">
              {field("Fornecedor", "supplier_name")}
              {field("CNPJ/CPF do fornecedor", "supplier_document")}
              {field("Número do documento", "document_number")}
              {field("Valor (R$)", "amount", "text", "1.234,56")}
              {field("Vencimento", "due_date", "date")}
              {field("Emissão", "issue_date", "date")}
              {field("Linha digitável", "barcode")}
              {selected.status === "pending_review" ? (
                <div className="flex flex-wrap gap-2 pt-1">
                  <Button variant="secondary" onClick={handleSave} disabled={isBusy}>
                    Salvar correções
                  </Button>
                  <Button
                    onClick={() =>
                      void run(
                        () => approvePayable(selected.id, options),
                        "Conta aprovada.",
                      )
                    }
                    disabled={isBusy}
                    icon={<Check className="h-4 w-4" aria-hidden="true" />}
                  >
                    Aprovar
                  </Button>
                  <Button
                    variant="danger"
                    onClick={() =>
                      void run(
                        () => rejectPayable(selected.id, options),
                        "Conta rejeitada.",
                      )
                    }
                    disabled={isBusy}
                    icon={<X className="h-4 w-4" aria-hidden="true" />}
                  >
                    Rejeitar
                  </Button>
                </div>
              ) : (
                <p className="text-sm font-bold text-slate-300">
                  Conta {STATUS_LABEL[selected.status].toLowerCase()} — campos
                  travados para edição.
                </p>
              )}
            </div>
          )}
        </GlassCard>
      </div>
    </div>
  );
}
