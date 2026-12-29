import json
import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.documents import normalize_metadata
from app.services.payable_extraction import PayableExtraction

PAYABLE_STATUSES = ("pending_review", "approved", "rejected")
EDITABLE_FIELDS = (
    "supplier_name",
    "supplier_document",
    "document_number",
    "amount",
    "due_date",
    "issue_date",
    "barcode",
)

_COLUMNS = """
    id, tenant_id, source_document_id, file_name, content_type, storage_path,
    supplier_name, supplier_document, document_number, amount, due_date,
    issue_date, barcode, status, extraction, created_by, reviewed_by,
    reviewed_at, created_at, updated_at
"""


@dataclass(frozen=True)
class PayableRecord:
    id: UUID
    tenant_id: str
    source_document_id: UUID | None
    file_name: str
    content_type: str
    storage_path: str | None
    supplier_name: str | None
    supplier_document: str | None
    document_number: str | None
    amount: Decimal | None
    due_date: date | None
    issue_date: date | None
    barcode: str | None
    status: str
    extraction: dict[str, Any]
    created_by: str | None
    reviewed_by: str | None
    reviewed_at: datetime | None
    created_at: datetime
    updated_at: datetime


def _digits(value: str | None) -> str:
    return re.sub(r"\D", "", value or "")


def _normalize_name(value: str | None) -> str:
    decomposed = unicodedata.normalize("NFKD", value or "")
    plain = "".join(char for char in decomposed if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", plain.lower()).strip()


def _normalize_document_number(value: str | None) -> str:
    normalized = re.sub(r"[^A-Z0-9]", "", (value or "").upper())
    if normalized.isdigit():
        normalized = normalized.lstrip("0") or "0"
    return normalized


def _same_supplier(existing: PayableRecord, extraction: PayableExtraction) -> bool:
    existing_document = _digits(existing.supplier_document)
    new_document = _digits(extraction.supplier_document)
    if existing_document and new_document:
        return existing_document == new_document
    existing_name = _normalize_name(existing.supplier_name)
    new_name = _normalize_name(extraction.supplier_name)
    return bool(existing_name) and existing_name == new_name


def is_duplicate_payable(
    existing: PayableRecord, extraction: PayableExtraction
) -> bool:
    """Mesma conta: fornecedor, numero do documento e valor iguais.

    Sem numero de documento ou sem valor nao ha prova de duplicidade e o
    envio segue para a conferencia humana, que decide com os campos na tela.
    """
    if existing.status == "rejected":
        return False
    document_number = _normalize_document_number(extraction.document_number)
    if not document_number or extraction.amount is None:
        return False
    if _normalize_document_number(existing.document_number) != document_number:
        return False
    if existing.amount is None or existing.amount != extraction.amount:
        return False
    return _same_supplier(existing, extraction)


class PayableRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    @staticmethod
    def _from_row(row) -> PayableRecord:
        return PayableRecord(
            id=row["id"],
            tenant_id=row["tenant_id"],
            source_document_id=row["source_document_id"],
            file_name=row["file_name"],
            content_type=row["content_type"],
            storage_path=row["storage_path"],
            supplier_name=row["supplier_name"],
            supplier_document=row["supplier_document"],
            document_number=row["document_number"],
            amount=row["amount"],
            due_date=row["due_date"],
            issue_date=row["issue_date"],
            barcode=row["barcode"],
            status=row["status"],
            extraction=normalize_metadata(row["extraction"]),
            created_by=row["created_by"],
            reviewed_by=row["reviewed_by"],
            reviewed_at=row["reviewed_at"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    async def create_payable(
        self,
        *,
        tenant_id: str,
        file_name: str,
        content_type: str,
        storage_path: str | None,
        extraction: PayableExtraction,
        created_by: str | None,
    ) -> PayableRecord:
        result = await self.session.execute(
            text(
                f"""
                INSERT INTO payables (
                    tenant_id, file_name, content_type, storage_path,
                    supplier_name, supplier_document, document_number,
                    amount, due_date, issue_date, barcode, extraction,
                    created_by
                ) VALUES (
                    :tenant_id, :file_name, :content_type, :storage_path,
                    :supplier_name, :supplier_document, :document_number,
                    :amount, :due_date, :issue_date, :barcode,
                    CAST(:extraction AS jsonb), :created_by
                )
                RETURNING {_COLUMNS}
                """
            ),
            {
                "tenant_id": tenant_id,
                "file_name": file_name,
                "content_type": content_type,
                "storage_path": storage_path,
                "supplier_name": extraction.supplier_name,
                "supplier_document": extraction.supplier_document,
                "document_number": extraction.document_number,
                "amount": extraction.amount,
                "due_date": extraction.due_date,
                "issue_date": extraction.issue_date,
                "barcode": extraction.barcode,
                "extraction": json.dumps(extraction.as_metadata()),
                "created_by": created_by,
            },
        )
        await self.session.commit()
        return self._from_row(result.mappings().one())

    async def find_duplicate(
        self, *, tenant_id: str, extraction: PayableExtraction
    ) -> PayableRecord | None:
        if not extraction.document_number or extraction.amount is None:
            return None
        result = await self.session.execute(
            text(
                f"""
                SELECT {_COLUMNS} FROM payables
                WHERE tenant_id = :tenant_id
                  AND status <> 'rejected'
                  AND amount = :amount
                ORDER BY created_at DESC
                """
            ),
            {"tenant_id": tenant_id, "amount": extraction.amount},
        )
        for row in result.mappings().all():
            existing = self._from_row(row)
            if is_duplicate_payable(existing, extraction):
                return existing
        return None

    async def list_payables(
        self, *, tenant_id: str, status: str | None = None
    ) -> list[PayableRecord]:
        result = await self.session.execute(
            text(
                f"""
                SELECT {_COLUMNS} FROM payables
                WHERE tenant_id = :tenant_id
                  AND (CAST(:status AS text) IS NULL
                       OR status = CAST(:status AS text))
                ORDER BY due_date NULLS LAST, created_at DESC
                """
            ),
            {"tenant_id": tenant_id, "status": status},
        )
        return [self._from_row(row) for row in result.mappings().all()]

    async def get_payable(
        self, *, tenant_id: str, payable_id: UUID
    ) -> PayableRecord | None:
        result = await self.session.execute(
            text(
                f"""
                SELECT {_COLUMNS} FROM payables
                WHERE id = :payable_id AND tenant_id = :tenant_id
                """
            ),
            {"tenant_id": tenant_id, "payable_id": payable_id},
        )
        row = result.mappings().first()
        return self._from_row(row) if row else None

    async def update_payable(
        self,
        *,
        tenant_id: str,
        payable_id: UUID,
        changes: dict[str, Any],
    ) -> PayableRecord | None:
        assignments = ", ".join(
            f"{name} = :{name}" for name in EDITABLE_FIELDS if name in changes
        )
        if not assignments:
            return await self.get_payable(tenant_id=tenant_id, payable_id=payable_id)
        result = await self.session.execute(
            text(
                f"""
                UPDATE payables
                SET {assignments}, updated_at = CURRENT_TIMESTAMP
                WHERE id = :payable_id AND tenant_id = :tenant_id
                  AND status = 'pending_review'
                RETURNING {_COLUMNS}
                """
            ),
            {"tenant_id": tenant_id, "payable_id": payable_id, **changes},
        )
        await self.session.commit()
        row = result.mappings().first()
        return self._from_row(row) if row else None

    async def set_status(
        self,
        *,
        tenant_id: str,
        payable_id: UUID,
        status: str,
        reviewed_by: str | None,
    ) -> PayableRecord | None:
        result = await self.session.execute(
            text(
                f"""
                UPDATE payables
                SET status = :status, reviewed_by = :reviewed_by,
                    reviewed_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = :payable_id AND tenant_id = :tenant_id
                  AND status = 'pending_review'
                RETURNING {_COLUMNS}
                """
            ),
            {
                "tenant_id": tenant_id,
                "payable_id": payable_id,
                "status": status,
                "reviewed_by": reviewed_by,
            },
        )
        await self.session.commit()
        row = result.mappings().first()
        return self._from_row(row) if row else None
