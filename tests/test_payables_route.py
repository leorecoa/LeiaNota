from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal
from unittest.mock import AsyncMock, patch
from uuid import UUID, uuid4

from app.repositories.payables import PayableRecord, is_duplicate_payable

HEADERS = {"X-Tenant-ID": "tenant-a", "X-User-Roles": "member"}
NOTA = (
    "Nota Fiscal Eletronica NF-e numero 000.123.456\n"
    "Emitente: Papelaria Horizonte LTDA CNPJ 12.345.678/0001-90\n"
    "Valor total da nota: R$ 1.234,56\n"
    "Vencimento: 15/01/2027\n"
)


def make_payable(**overrides):
    values = {
        "id": UUID("33333333-3333-3333-3333-333333333333"),
        "tenant_id": "tenant-a",
        "source_document_id": None,
        "file_name": "nota.txt",
        "content_type": "text/plain",
        "storage_path": "s3://documents/nota.txt",
        "supplier_name": "Papelaria Horizonte LTDA",
        "supplier_document": "12.345.678/0001-90",
        "document_number": "000.123.456",
        "amount": Decimal("1234.56"),
        "due_date": date(2027, 1, 15),
        "issue_date": None,
        "barcode": None,
        "status": "pending_review",
        "extraction": {"confidence": {}, "missing_fields": []},
        "created_by": None,
        "reviewed_by": None,
        "reviewed_at": None,
        "created_at": datetime(2026, 12, 28, 23, 0, 0),
        "updated_at": datetime(2026, 12, 28, 23, 0, 0),
    }
    values.update(overrides)
    return PayableRecord(**values)


class FakePayableRepository:
    def __init__(self):
        self.records = {}

    async def create_payable(self, **kwargs):
        extraction = kwargs["extraction"]
        record = make_payable(
            id=uuid4(),
            tenant_id=kwargs["tenant_id"],
            file_name=kwargs["file_name"],
            content_type=kwargs["content_type"],
            storage_path=kwargs["storage_path"],
            supplier_name=extraction.supplier_name,
            supplier_document=extraction.supplier_document,
            document_number=extraction.document_number,
            amount=extraction.amount,
            due_date=extraction.due_date,
            issue_date=extraction.issue_date,
            barcode=extraction.barcode,
            extraction=extraction.as_metadata(),
        )
        self.records[(record.tenant_id, record.id)] = record
        return record

    async def find_duplicate(self, *, tenant_id, extraction):
        for (tenant, _), record in self.records.items():
            if tenant == tenant_id and is_duplicate_payable(record, extraction):
                return record
        return None

    async def list_payables(self, *, tenant_id, status=None):
        return [
            record
            for (tenant, _), record in self.records.items()
            if tenant == tenant_id and (status is None or record.status == status)
        ]

    async def get_payable(self, *, tenant_id, payable_id):
        return self.records.get((tenant_id, payable_id))

    async def update_payable(self, *, tenant_id, payable_id, changes):
        record = self.records.get((tenant_id, payable_id))
        if record is None or record.status != "pending_review":
            return None
        updated = replace(record, **changes)
        self.records[(tenant_id, payable_id)] = updated
        return updated

    async def set_status(self, *, tenant_id, payable_id, status, reviewed_by):
        record = self.records.get((tenant_id, payable_id))
        if record is None or record.status != "pending_review":
            return None
        updated = replace(record, status=status, reviewed_by=reviewed_by)
        self.records[(tenant_id, payable_id)] = updated
        return updated


def patch_all(repository):
    storage = AsyncMock()
    storage.upload_file.return_value = "s3://documents/nota.txt"
    return (
        patch(
            "app.api.routes.payables.PayableRepository",
            lambda session: repository,
        ),
        patch("app.api.routes.payables.storage_service", storage),
        patch(
            "app.api.routes.payables.record_audit_event",
            new=AsyncMock(),
        ),
    )


def extract(client, repository, headers=HEADERS, nota=NOTA):
    repo_patch, storage_patch, audit_patch = patch_all(repository)
    with repo_patch, storage_patch, audit_patch:
        return client.post(
            "/payables/extract",
            headers=headers,
            files={"file": ("nota.txt", nota.encode(), "text/plain")},
        )


def test_extract_creates_pending_payable_with_fields(client_with_fake_db):
    repository = FakePayableRepository()

    response = extract(client_with_fake_db, repository)

    assert response.status_code == 201
    payload = response.json()
    assert payload["supplier_name"] == "Papelaria Horizonte LTDA"
    assert payload["amount"] == "1234.56"
    assert payload["due_date"] == "2027-01-15"
    assert payload["document_number"] == "000.123.456"
    assert payload["status"] == "pending_review"
    assert payload["missing_fields"] == []


def test_review_flow_correct_approve_list_and_export(client_with_fake_db):
    repository = FakePayableRepository()
    created = extract(client_with_fake_db, repository).json()
    payable_id = created["id"]
    repo_patch, storage_patch, audit_patch = patch_all(repository)

    with repo_patch, storage_patch, audit_patch:
        corrected = client_with_fake_db.patch(
            f"/payables/{payable_id}",
            headers=HEADERS,
            json={"amount": "1300.00", "supplier_name": "Papelaria Horizonte SA"},
        )
        approved = client_with_fake_db.post(
            f"/payables/{payable_id}/approve", headers=HEADERS
        )
        listed = client_with_fake_db.get(
            "/payables?status=approved", headers=HEADERS
        )
        exported = client_with_fake_db.get("/payables/export.csv", headers=HEADERS)
        locked = client_with_fake_db.patch(
            f"/payables/{payable_id}",
            headers=HEADERS,
            json={"amount": "1.00"},
        )

    assert corrected.status_code == 200
    assert corrected.json()["amount"] == "1300.00"
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert listed.json()["count"] == 1
    assert exported.status_code == 200
    assert "Papelaria Horizonte SA" in exported.text
    assert "1300,00" in exported.text
    assert locked.status_code == 409


def test_approve_requires_core_fields(client_with_fake_db):
    repository = FakePayableRepository()
    record = make_payable(amount=None, due_date=None)
    repository.records[("tenant-a", record.id)] = record
    repo_patch, storage_patch, audit_patch = patch_all(repository)

    with repo_patch, storage_patch, audit_patch:
        response = client_with_fake_db.post(
            f"/payables/{record.id}/approve", headers=HEADERS
        )

    assert response.status_code == 422
    assert "amount" in response.json()["detail"]


def test_other_tenant_cannot_read_payable(client_with_fake_db):
    repository = FakePayableRepository()
    created = extract(client_with_fake_db, repository).json()
    repo_patch, storage_patch, audit_patch = patch_all(repository)

    with repo_patch, storage_patch, audit_patch:
        response = client_with_fake_db.get(
            f"/payables/{created['id']}",
            headers={"X-Tenant-ID": "tenant-b", "X-User-Roles": "member"},
        )
        listed = client_with_fake_db.get(
            "/payables",
            headers={"X-Tenant-ID": "tenant-b", "X-User-Roles": "member"},
        )

    assert response.status_code == 404
    assert listed.json()["count"] == 0


def test_reject_marks_status(client_with_fake_db):
    repository = FakePayableRepository()
    created = extract(client_with_fake_db, repository).json()
    repo_patch, storage_patch, audit_patch = patch_all(repository)

    with repo_patch, storage_patch, audit_patch:
        response = client_with_fake_db.post(
            f"/payables/{created['id']}/reject", headers=HEADERS
        )

    assert response.status_code == 200
    assert response.json()["status"] == "rejected"


def test_extract_duplicate_pending_is_blocked(client_with_fake_db):
    repository = FakePayableRepository()
    first = extract(client_with_fake_db, repository)
    second = extract(client_with_fake_db, repository)

    assert first.status_code == 201
    assert second.status_code == 409
    assert "Já existe uma conta desse fornecedor" in second.json()["detail"]
    assert len(repository.records) == 1


def test_extract_duplicate_approved_is_blocked(client_with_fake_db):
    repository = FakePayableRepository()
    created = extract(client_with_fake_db, repository).json()
    repo_patch, storage_patch, audit_patch = patch_all(repository)
    with repo_patch, storage_patch, audit_patch:
        approved = client_with_fake_db.post(
            f"/payables/{created['id']}/approve", headers=HEADERS
        )
    second = extract(client_with_fake_db, repository)

    assert approved.status_code == 200
    assert second.status_code == 409
    assert len(repository.records) == 1


def test_extract_after_rejection_is_allowed(client_with_fake_db):
    repository = FakePayableRepository()
    created = extract(client_with_fake_db, repository).json()
    repo_patch, storage_patch, audit_patch = patch_all(repository)
    with repo_patch, storage_patch, audit_patch:
        rejected = client_with_fake_db.post(
            f"/payables/{created['id']}/reject", headers=HEADERS
        )
    second = extract(client_with_fake_db, repository)

    assert rejected.status_code == 200
    assert second.status_code == 201
    assert len(repository.records) == 2


def test_extract_different_document_or_amount_is_allowed(client_with_fake_db):
    repository = FakePayableRepository()
    first = extract(client_with_fake_db, repository)
    other_document = extract(
        client_with_fake_db,
        repository,
        nota=NOTA.replace("000.123.456", "000.123.457"),
    )
    other_amount = extract(
        client_with_fake_db,
        repository,
        nota=NOTA.replace("R$ 1.234,56", "R$ 1.234,57"),
    )

    assert first.status_code == 201
    assert other_document.status_code == 201
    assert other_amount.status_code == 201
    assert len(repository.records) == 3


def test_extract_same_document_in_other_tenant_is_allowed(client_with_fake_db):
    repository = FakePayableRepository()
    first = extract(client_with_fake_db, repository)
    other_tenant = extract(
        client_with_fake_db,
        repository,
        headers={"X-Tenant-ID": "tenant-b", "X-User-Roles": "member"},
    )

    assert first.status_code == 201
    assert other_tenant.status_code == 201
    assert len(repository.records) == 2
