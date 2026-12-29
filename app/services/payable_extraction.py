"""Deterministic extraction of accounts-payable fields from document text.

The extractor reads the text already produced by the document parsers and
looks for the labelled fields Brazilian invoices (NF-e/NFS-e) and boletos
carry: supplier, amount, due date and document number. It never invents a
value: a field that is not found stays ``None`` and is reported in
``missing_fields`` so the human review screen can ask for it.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation

CORE_FIELDS = ("supplier_name", "amount", "due_date", "document_number")

_MONTHS = {
    "jan": 1,
    "fev": 2,
    "mar": 3,
    "abr": 4,
    "mai": 5,
    "jun": 6,
    "jul": 7,
    "ago": 8,
    "set": 9,
    "out": 10,
    "nov": 11,
    "dez": 12,
    "janeiro": 1,
    "fevereiro": 2,
    "marco": 3,
    "abril": 4,
    "maio": 5,
    "junho": 6,
    "julho": 7,
    "agosto": 8,
    "setembro": 9,
    "outubro": 10,
    "novembro": 11,
    "dezembro": 12,
}

_SUPPLIER_LABELS = (
    "razao social do emitente",
    "nome/razao social",
    "beneficiario final",
    "favorecido",
    "fornecedor",
    "emitente",
    "beneficiario",
    "cedente",
    "razao social",
    "prestador de servicos",
    "prestador",
    "emitido por",
)
_AMOUNT_LABELS = (
    "valor total da nota",
    "valor total do documento",
    "valor total",
    "total a pagar",
    "valor do documento",
    "valor cobrado",
    "valor liquido",
    "valor a pagar",
    "montante",
    "importancia de",
    "total a pagar",
    "a pagar",
    "total",
    "valor",
)
_DUE_LABELS = ("data de vencimento", "data do vencimento", "prazo de pagamento", "vencimento", "venc.", "pagar ate")
_ISSUE_LABELS = ("data de emissao", "emissao", "emitido em")
_DOCUMENT_LABELS = (
    "numero da nota fiscal",
    "nota fiscal eletronica",
    "nota fiscal",
    "nf-e",
    "nfs-e",
    "numero do documento",
    "nosso numero",
    "numero da fatura",
    "fatura",
    "recibo",
    "referencia",
    "documento",
)

_MONEY_RE = re.compile(
    r"(?:R\$\s*)?(\d{1,3}(?:\.\d{3})*,\d{1,2}|\d+,\d{1,2}|\d+\.\d{2})(?!\d)"
)
_DATE_NUMERIC_RE = re.compile(r"\b(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4}|\d{2})\b")
_DATE_ISO_RE = re.compile(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b")
_DATE_WORDS_RE = re.compile(
    r"\b(\d{1,2})\s+de\s+([a-z]+)\s+de\s+(\d{4})\b"
)
_CNPJ_RE = re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b")
_CPF_RE = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")
_BARCODE_RE = re.compile(r"\b(?:\d[\d. \t]{38,}\d)\b")


@dataclass(frozen=True)
class PayableExtraction:
    supplier_name: str | None = None
    supplier_document: str | None = None
    document_number: str | None = None
    amount: Decimal | None = None
    due_date: date | None = None
    issue_date: date | None = None
    barcode: str | None = None
    confidence: dict[str, float] = field(default_factory=dict)
    missing_fields: tuple[str, ...] = CORE_FIELDS
    excerpt: str = ""

    def as_metadata(self) -> dict:
        return {
            "confidence": self.confidence,
            "missing_fields": list(self.missing_fields),
            "excerpt": self.excerpt,
        }


def _fold(text: str) -> str:
    """Lowercase and strip accents, preserving character positions 1:1
    for the Latin-1 range these documents use."""
    folded = []
    for char in text:
        decomposed = unicodedata.normalize("NFKD", char)
        base = "".join(part for part in decomposed if not unicodedata.combining(part))
        folded.append((base[0] if base else char).lower())
    return "".join(folded)


def _labelled_value(folded: str, original: str, labels: tuple[str, ...]) -> str | None:
    for label in labels:
        pattern = re.compile(
            r"(?<![a-z])" + re.escape(label) + r"\s*(?:n[ºo.]?\s*)?[:\-]?\s*([^\n;|]+)"
        )
        match = pattern.search(folded)
        if match:
            value = original[match.start(1) : match.end(1)].strip(" \t:-")
            if value:
                return value
    return None


def _clean_supplier(value: str) -> str:
    value = re.split(r"\s+(?:CNPJ|CPF)\b", value, flags=re.IGNORECASE)[0]
    return " ".join(value.split()).strip(" -")[:200]


def parse_br_amount(raw: str) -> Decimal | None:
    text = raw.strip().replace("R$", "").strip()
    try:
        if "," in text:
            return Decimal(text.replace(".", "").replace(",", "."))
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", text):
            return Decimal(text.replace(".", ""))
        return Decimal(text)
    except InvalidOperation:
        return None


def _extract_amount(folded: str) -> tuple[Decimal | None, float]:
    for label in _AMOUNT_LABELS:
        pattern = re.compile(
            r"(?<![a-z])" + re.escape(label) + r"\b[^\n;|]{0,24}?"
            r"(?:r\$\s*(\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?|\d+,\d{1,2})"
            r"|(\d{1,3}(?:\.\d{3})*,\d{1,2}|\d+,\d{1,2}|\d+\.\d{2}))(?!\d)"
        )
        match = pattern.search(folded)
        if match:
            amount = parse_br_amount(match.group(1) or match.group(2))
            if amount is not None and amount > 0:
                return amount, 0.95
    candidates = [
        amount
        for amount in (parse_br_amount(m.group(1)) for m in _MONEY_RE.finditer(folded))
        if amount is not None and amount > 0
    ]
    if candidates:
        return max(candidates), 0.6
    return None, 0.0


def _parse_date_at(text: str) -> date | None:
    match = _DATE_NUMERIC_RE.search(text)
    if match:
        day, month, year = (int(part) for part in match.groups())
        if year < 100:
            year += 2000
    else:
        match = _DATE_ISO_RE.search(text)
        if match:
            year, month, day = (int(part) for part in match.groups())
        else:
            match = _DATE_WORDS_RE.search(text)
            if not match or match.group(2) not in _MONTHS:
                return None
            day = int(match.group(1))
            month = _MONTHS[match.group(2)]
            year = int(match.group(3))
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _extract_labelled_date(
    folded: str, labels: tuple[str, ...]
) -> tuple[date | None, float]:
    for label in labels:
        pattern = re.compile(r"(?<![a-z])" + re.escape(label) + r"(?![a-z])([^;|]{0,40})")
        match = pattern.search(folded)
        if match:
            parsed = _parse_date_at(match.group(1))
            if parsed is not None:
                return parsed, 0.95
    return None, 0.0


def _extract_document_number(folded: str, original: str) -> tuple[str | None, float]:
    for label in _DOCUMENT_LABELS:
        pattern = re.compile(
            r"(?<![a-z])"
            + re.escape(label)
            + r"\s*(?:nf-?e|nfs-?e)?\s*(?:numero|n[ºo.])?\s*[:\-]?\s*"
            r"([A-Za-z0-9][A-Za-z0-9./-]{0,39})"
        )
        match = pattern.search(folded)
        if match:
            value = original[match.start(1) : match.end(1)].strip(" ./-")
            # A bare word right after the label is prose, not a number.
            if value and any(char.isdigit() for char in value):
                return value, 0.9
    return None, 0.0


_SUPPLIER_CONTEXT = ("emitente", "beneficiario", "cedente", "prestador", "fornecedor")
_OTHER_PARTY_CONTEXT = ("destinatario", "pagador", "comprador", "tomador", "cliente")
_CNPJ_BARE_RE = re.compile(r"cnpj\D{0,12}(\d{14})\b")
_CPF_BARE_RE = re.compile(r"cpf\D{0,12}(\d{11})\b")


def _extract_supplier_document(folded: str, original: str) -> str | None:
    """Pick the supplier's CNPJ/CPF, not the buyer's/payer's.

    Documents list both parties; the first tax id in the text is often the
    destinatario/pagador. Score candidates by the party label that precedes
    them and accept unpunctuated ids only when labelled CNPJ/CPF.
    """
    candidates: list[tuple[int, int, str]] = []
    for pattern in (_CNPJ_RE, _CPF_RE):
        for match in pattern.finditer(original):
            candidates.append((match.start(), match.end(), match.group(0)))
    for pattern in (_CNPJ_BARE_RE, _CPF_BARE_RE):
        for match in pattern.finditer(folded):
            candidates.append(
                (match.start(1), match.end(1), original[match.start(1) : match.end(1)])
            )
    if not candidates:
        return None

    def score(candidate: tuple[int, int, str]) -> tuple[int, int]:
        start = candidate[0]
        context = folded[max(0, start - 90) : start]
        value = 0
        if any(label in context for label in _SUPPLIER_CONTEXT):
            value += 2
        if any(label in context for label in _OTHER_PARTY_CONTEXT):
            value -= 3
        return value, -start

    return max(candidates, key=score)[2]


def _extract_barcode(folded: str) -> str | None:
    for match in _BARCODE_RE.finditer(folded):
        digits = re.sub(r"\D", "", match.group(0))
        if 44 <= len(digits) <= 48:
            return digits
    return None


def extract_payable_fields(text: str) -> PayableExtraction:
    original = text or ""
    folded = _fold(original)
    confidence: dict[str, float] = {}

    supplier_raw = _labelled_value(folded, original, _SUPPLIER_LABELS)
    supplier_name = _clean_supplier(supplier_raw) if supplier_raw else None
    if supplier_name:
        confidence["supplier_name"] = 0.9

    supplier_document = _extract_supplier_document(folded, original)
    if supplier_document:
        confidence["supplier_document"] = 0.95

    amount, amount_confidence = _extract_amount(folded)
    if amount is not None:
        confidence["amount"] = amount_confidence

    due_date, due_confidence = _extract_labelled_date(folded, _DUE_LABELS)
    if due_date is not None:
        confidence["due_date"] = due_confidence

    issue_date, issue_confidence = _extract_labelled_date(folded, _ISSUE_LABELS)
    if issue_date is not None:
        confidence["issue_date"] = issue_confidence

    document_number, document_confidence = _extract_document_number(folded, original)
    if document_number:
        confidence["document_number"] = document_confidence

    barcode = _extract_barcode(folded)
    if barcode:
        confidence["barcode"] = 0.9

    values = {
        "supplier_name": supplier_name,
        "amount": amount,
        "due_date": due_date,
        "document_number": document_number,
    }
    missing = tuple(name for name in CORE_FIELDS if not values[name])
    excerpt = " ".join(original.split())[:500]

    return PayableExtraction(
        supplier_name=supplier_name or None,
        supplier_document=supplier_document,
        document_number=document_number,
        amount=amount,
        due_date=due_date,
        issue_date=issue_date,
        barcode=barcode,
        confidence=confidence,
        missing_fields=missing,
        excerpt=excerpt,
    )
