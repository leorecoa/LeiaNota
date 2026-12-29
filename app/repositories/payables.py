import json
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
