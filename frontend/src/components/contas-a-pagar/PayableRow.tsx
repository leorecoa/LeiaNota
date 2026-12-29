import type { PayableItem } from "../../lib/types";
import { StatusBadge } from "../ui/StatusBadge";
import {
  formatPayableAmount,
  formatPayableDate,
  PAYABLE_FIELD_LABEL,
  PAYABLE_STATUS_LABEL,
  PAYABLE_STATUS_TONE,
} from "./payablePresentation";

interface PayableRowProps {
  payable: PayableItem;
  selected: boolean;
  onSelect: (payable: PayableItem) => void;
}

export function PayableRow({ payable, selected, onSelect }: PayableRowProps) {
  return (
    <button
      type="button"
      onClick={() => onSelect(payable)}
      aria-pressed={selected}
      className={`grid w-full gap-2 border-b border-l-4 border-line px-5 py-4 text-left transition last:border-b-0 md:grid-cols-[minmax(0,1.5fr)_6.75rem_7.25rem_6.5rem] md:items-center md:gap-4 ${
        selected
          ? "border-l-accent bg-selected"
          : "border-l-transparent bg-surface hover:bg-subtle"
      }`}
    >
      <span className="min-w-0">
        <span className="block break-words font-semibold leading-6 text-ink">
          {payable.supplier_name || "Fornecedor não identificado"}
        </span>
        <span className="mt-1 block truncate text-xs leading-5 text-muted">
          Documento {payable.document_number || "—"} · {payable.file_name}
        </span>
        {payable.missing_fields.length > 0 ? (
          <span className="mt-1 block text-xs font-semibold text-warning">
            Falta preencher:{" "}
            {payable.missing_fields
              .map((name) => PAYABLE_FIELD_LABEL[name] ?? name)
              .join(", ")}
          </span>
        ) : null}
      </span>
      <span className="text-sm text-secondary">
        <span className="font-semibold text-muted md:hidden">Vence </span>
        {formatPayableDate(payable.due_date)}
      </span>
      <span className="text-base font-bold text-ink md:text-right">
        {formatPayableAmount(payable.amount)}
      </span>
      <span>
        <StatusBadge
          label={PAYABLE_STATUS_LABEL[payable.status]}
          tone={PAYABLE_STATUS_TONE[payable.status]}
        />
      </span>
    </button>
  );
}
