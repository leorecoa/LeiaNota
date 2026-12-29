import type { PayableItem, PayableStatus } from "../../lib/types";

export const PAYABLE_STATUS_LABEL: Record<PayableStatus, string> = {
  pending_review: "A conferir",
  approved: "Aprovada",
  rejected: "Rejeitada",
};

export const PAYABLE_STATUS_TONE = {
  pending_review: "warning",
  approved: "success",
  rejected: "danger",
} as const;

export const PAYABLE_FIELD_LABEL: Record<string, string> = {
  supplier_name: "fornecedor",
  amount: "valor",
  due_date: "vencimento",
  document_number: "número do documento",
};

export interface PayableDraft {
  supplier_name: string;
  supplier_document: string;
  document_number: string;
  amount: string;
  due_date: string;
  issue_date: string;
  barcode: string;
}

function amountToInput(amount: string | null): string {
  return amount ? amount.replace(".", ",") : "";
}

export function payableDraftFrom(payable: PayableItem): PayableDraft {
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

export function formatPayableAmount(amount: string | null): string {
  if (!amount) return "—";
  return Number(amount).toLocaleString("pt-BR", {
    style: "currency",
    currency: "BRL",
  });
}

export function formatPayableDate(value: string | null): string {
  if (!value) return "—";
  const [year, month, day] = value.split("-");
  return `${day}/${month}/${year}`;
}
