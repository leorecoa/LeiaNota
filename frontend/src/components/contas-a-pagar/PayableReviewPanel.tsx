import type { ChangeEvent, Dispatch, SetStateAction } from "react";
import { Check, X } from "lucide-react";

import type { PayableItem } from "../../lib/types";
import { Button } from "../ui/Button";
import { SurfaceCard } from "../ui/SurfaceCard";
import { Input } from "../ui/Input";
import { StatusBadge } from "../ui/StatusBadge";
import {
  PAYABLE_STATUS_LABEL,
  PAYABLE_STATUS_TONE,
  type PayableDraft,
} from "./payablePresentation";

interface PayableReviewPanelProps {
  selected: PayableItem | null;
  draft: PayableDraft | null;
  isBusy: boolean;
  onDraftChange: Dispatch<SetStateAction<PayableDraft | null>>;
  onSave: () => void;
  onApprove: () => void;
  onReject: () => void;
}

export function PayableReviewPanel({
  selected,
  draft,
  isBusy,
  onDraftChange,
  onSave,
  onApprove,
  onReject,
}: PayableReviewPanelProps) {
  const field = (
    label: string,
    key: keyof PayableDraft,
    type = "text",
    placeholder = "",
  ) => (
    <label className="grid gap-1.5 text-sm font-semibold text-secondary">
      {label}
      <Input
        type={type}
        className={key === "barcode" ? "font-mono text-[11px]" : undefined}
        value={draft?.[key] ?? ""}
        placeholder={placeholder}
        disabled={!selected || selected.status !== "pending_review" || isBusy}
        onChange={(event: ChangeEvent<HTMLInputElement>) =>
          onDraftChange((current) =>
            current ? { ...current, [key]: event.target.value } : current,
          )
        }
      />
    </label>
  );

  return (
    <SurfaceCard className="self-start p-5 xl:sticky xl:top-40">
      <h2 className="text-base font-bold text-ink">Conferência</h2>
      {!selected || !draft ? (
        <p className="mt-2 text-sm leading-6 text-muted">
          Selecione uma conta da lista ou envie um documento para conferir os
          campos extraídos.
        </p>
      ) : (
        <div className="mt-4 grid gap-4">
          <div className="flex items-center justify-between gap-3 rounded-md border border-line bg-subtle px-3 py-2">
            <span className="text-xs font-bold uppercase tracking-[0.08em] text-muted">
              Status
            </span>
            <StatusBadge
              label={PAYABLE_STATUS_LABEL[selected.status]}
              tone={PAYABLE_STATUS_TONE[selected.status]}
            />
          </div>
          {field("Fornecedor", "supplier_name")}
          <div className="grid gap-4 sm:grid-cols-2">
            {field("CNPJ/CPF do fornecedor", "supplier_document")}
            {field("Número do documento", "document_number")}
            {field("Valor (R$)", "amount", "text", "1.234,56")}
            {field("Vencimento", "due_date", "date")}
            {field("Emissão", "issue_date", "date")}
          </div>
          {field("Linha digitável", "barcode")}
          {selected.status === "pending_review" ? (
            <div className="flex flex-wrap gap-2 pt-1">
              <Button variant="secondary" onClick={onSave} disabled={isBusy}>
                Salvar correções
              </Button>
              <Button
                onClick={onApprove}
                disabled={isBusy}
                icon={<Check className="h-4 w-4" aria-hidden="true" />}
              >
                Aprovar
              </Button>
              <Button
                variant="danger"
                onClick={onReject}
                disabled={isBusy}
                icon={<X className="h-4 w-4" aria-hidden="true" />}
              >
                Rejeitar
              </Button>
            </div>
          ) : (
            <p className="rounded-md border border-line bg-subtle px-3 py-2 text-sm font-semibold text-secondary">
              Conta {PAYABLE_STATUS_LABEL[selected.status].toLowerCase()} —
              campos travados para edição.
            </p>
          )}
        </div>
      )}
    </SurfaceCard>
  );
}
