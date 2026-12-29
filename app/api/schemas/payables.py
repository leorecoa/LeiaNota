from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

PayableStatus = Literal["pending_review", "approved", "rejected"]


class PayableItem(BaseModel):
    id: str
    tenant_id: str
    source_document_id: str | None
    file_name: str
    content_type: str
    supplier_name: str | None
    supplier_document: str | None
    document_number: str | None
    amount: Decimal | None
    due_date: date | None
    issue_date: date | None
    barcode: str | None
    status: PayableStatus
    extraction: dict
    missing_fields: list[str]
    reviewed_by: str | None
    reviewed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class PayableListResponse(BaseModel):
    payables: list[PayableItem]
    count: int


class PayableUpdateRequest(BaseModel):
    supplier_name: str | None = Field(default=None, max_length=200)
    supplier_document: str | None = Field(default=None, max_length=32)
    document_number: str | None = Field(default=None, max_length=80)
    amount: Decimal | None = Field(default=None, gt=0)
    due_date: date | None = None
    issue_date: date | None = None
    barcode: str | None = Field(default=None, max_length=64)
