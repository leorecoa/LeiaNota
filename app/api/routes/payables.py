import csv
import io
import logging
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import (
    TenantContext,
    get_tenant_context,
    require_write_context,
)
from app.api.dependencies.rate_limit import rate_limit
from app.api.routes.ingestion import read_upload_bytes, validate_upload
from app.api.schemas.payables import (
    PayableItem,
    PayableListResponse,
    PayableStatus,
    PayableUpdateRequest,
)
from app.db.session import get_db_session
from app.repositories.payables import PayableRecord, PayableRepository
from app.services.audit import record_audit_event
from app.services.billing import record_processed_document
from app.services.parsing import DocumentParsingError, parse_file_to_documents
from app.services.payable_extraction import CORE_FIELDS, extract_payable_fields
from app.services.storage import storage_service
from app.services.upload_validation import (
    UploadContentMismatchError,
    validate_upload_content,
)

logger = logging.getLogger("rag_resover")
router = APIRouter(tags=["Accounts Payable"])


def missing_core_fields(payable: PayableRecord) -> list[str]:
    return [name for name in CORE_FIELDS if not getattr(payable, name)]


def payable_payload(payable: PayableRecord) -> dict:
    return {
        "id": str(payable.id),
        "tenant_id": payable.tenant_id,
        "source_document_id": (
            str(payable.source_document_id) if payable.source_document_id else None
        ),
        "file_name": payable.file_name,
        "content_type": payable.content_type,
        "supplier_name": payable.supplier_name,
        "supplier_document": payable.supplier_document,
        "document_number": payable.document_number,
        "amount": payable.amount,
        "due_date": payable.due_date,
        "issue_date": payable.issue_date,
        "barcode": payable.barcode,
        "status": payable.status,
        "extraction": payable.extraction,
        "missing_fields": missing_core_fields(payable),
        "reviewed_by": payable.reviewed_by,
        "reviewed_at": payable.reviewed_at,
        "created_at": payable.created_at,
        "updated_at": payable.updated_at,
    }


def parse_payable_id(payable_id: str) -> UUID:
    try:
        return UUID(payable_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conta a pagar nao encontrada.",
        ) from exc


async def get_payable_or_404(
    session: AsyncSession, tenant: TenantContext, payable_id: str
) -> PayableRecord:
    payable = await PayableRepository(session).get_payable(
        tenant_id=tenant.tenant_id,
        payable_id=parse_payable_id(payable_id),
    )
    if payable is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conta a pagar nao encontrada.",
        )
    return payable


@router.post(
    "/payables/extract",
    response_model=PayableItem,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("upload", "RATE_LIMIT_UPLOAD_PER_WINDOW"))],
)
async def extract_payable(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db_session),
    tenant: TenantContext = Depends(require_write_context),
):
    file_name, content_type = validate_upload(file)
    try:
        file_bytes = await read_upload_bytes(file)
        try:
            validate_upload_content(file_bytes, content_type)
        except UploadContentMismatchError:
            raise HTTPException(
                status_code=415,
                detail="Conteudo do arquivo nao corresponde ao tipo declarado.",
            ) from None
        try:
            documents = parse_file_to_documents(
                file_name, file_bytes, content_type, storage_path=""
            )
        except DocumentParsingError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        extraction = extract_payable_fields(
            "\n".join(document.page_content for document in documents)
        )
        duplicate = await PayableRepository(session).find_duplicate(
            tenant_id=tenant.tenant_id,
            extraction=extraction,
        )
        if duplicate is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Já existe uma conta desse fornecedor com esse documento "
                    "e valor. Confira a conta existente antes de enviar de novo."
                ),
            )
        storage_path = await storage_service.upload_file(
            file_name, file_bytes, content_type
        )
        payable = await PayableRepository(session).create_payable(
            tenant_id=tenant.tenant_id,
            file_name=file_name,
            content_type=content_type,
            storage_path=storage_path,
            extraction=extraction,
            created_by=tenant.user_id,
        )
        await record_processed_document(
            session=session, tenant_id=tenant.tenant_id
        )
        await record_audit_event(
            session=session,
            tenant=tenant,
            action="payable.create",
            resource_type="payable",
            resource_id=str(payable.id),
            metadata={
                "filename": file_name,
                "missing_fields": list(extraction.missing_fields),
            },
        )
        return payable_payload(payable)
    except HTTPException:
        raise
    except Exception:
        logger.exception("Erro ao extrair conta a pagar")
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao extrair a conta a pagar.",
        ) from None
    finally:
        await file.close()


@router.get("/payables", response_model=PayableListResponse)
async def list_payables(
    status_filter: PayableStatus | None = Query(default=None, alias="status"),
    session: AsyncSession = Depends(get_db_session),
    tenant: TenantContext = Depends(get_tenant_context),
):
    payables = await PayableRepository(session).list_payables(
        tenant_id=tenant.tenant_id,
        status=status_filter,
    )
    return {
        "payables": [payable_payload(payable) for payable in payables],
        "count": len(payables),
    }


@router.get("/payables/export.csv")
async def export_payables_csv(
    status_filter: PayableStatus | None = Query(default="approved", alias="status"),
    session: AsyncSession = Depends(get_db_session),
    tenant: TenantContext = Depends(get_tenant_context),
):
    payables = await PayableRepository(session).list_payables(
        tenant_id=tenant.tenant_id,
        status=status_filter,
    )
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";")
    writer.writerow(
        [
            "fornecedor",
            "documento_fornecedor",
            "numero_documento",
            "valor",
            "vencimento",
            "status",
            "arquivo",
        ]
    )
    for payable in payables:
        writer.writerow(
            [
                payable.supplier_name or "",
                payable.supplier_document or "",
                payable.document_number or "",
                (
                    f"{payable.amount:.2f}".replace(".", ",")
                    if payable.amount is not None
                    else ""
                ),
                payable.due_date.isoformat() if payable.due_date else "",
                payable.status,
                payable.file_name,
            ]
        )
    await record_audit_event(
        session=session,
        tenant=tenant,
        action="payable.export",
        resource_type="payable",
        metadata={"status": status_filter, "count": len(payables)},
    )
    return Response(
        content="\ufeff" + buffer.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="contas-a-pagar.csv"'
        },
    )


@router.get("/payables/{payable_id}", response_model=PayableItem)
async def get_payable(
    payable_id: str,
    session: AsyncSession = Depends(get_db_session),
    tenant: TenantContext = Depends(get_tenant_context),
):
    return payable_payload(await get_payable_or_404(session, tenant, payable_id))


@router.patch("/payables/{payable_id}", response_model=PayableItem)
async def update_payable(
    payable_id: str,
    payload: PayableUpdateRequest,
    session: AsyncSession = Depends(get_db_session),
    tenant: TenantContext = Depends(require_write_context),
):
    current = await get_payable_or_404(session, tenant, payable_id)
    if current.status != "pending_review":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Conta ja conferida nao pode ser alterada.",
        )
    changes = {
        name: (value.strip() or None if isinstance(value, str) else value)
        for name, value in payload.model_dump(exclude_unset=True).items()
    }
    updated = await PayableRepository(session).update_payable(
        tenant_id=tenant.tenant_id,
        payable_id=current.id,
        changes=changes,
    )
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Conta a pagar nao pode ser alterada neste estado.",
        )
    await record_audit_event(
        session=session,
        tenant=tenant,
        action="payable.update",
        resource_type="payable",
        resource_id=str(updated.id),
        metadata={"fields": sorted(changes)},
    )
    return payable_payload(updated)


async def review_payable(
    *,
    payable_id: str,
    new_status: str,
    session: AsyncSession,
    tenant: TenantContext,
) -> dict:
    current = await get_payable_or_404(session, tenant, payable_id)
    if current.status != "pending_review":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Conta ja conferida.",
        )
    if new_status == "approved":
        missing = missing_core_fields(current)
        if missing:
            raise HTTPException(
                status_code=422,
                detail=(
                    "Preencha os campos obrigatorios antes de aprovar: "
                    + ", ".join(missing)
                    + "."
                ),
            )
    updated = await PayableRepository(session).set_status(
        tenant_id=tenant.tenant_id,
        payable_id=current.id,
        status=new_status,
        reviewed_by=tenant.user_id,
    )
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Conta a pagar nao pode ser conferida neste estado.",
        )
    await record_audit_event(
        session=session,
        tenant=tenant,
        action=f"payable.{new_status}",
        resource_type="payable",
        resource_id=str(updated.id),
        metadata={"status": new_status},
    )
    return payable_payload(updated)


@router.post("/payables/{payable_id}/approve", response_model=PayableItem)
async def approve_payable(
    payable_id: str,
    session: AsyncSession = Depends(get_db_session),
    tenant: TenantContext = Depends(require_write_context),
):
    return await review_payable(
        payable_id=payable_id,
        new_status="approved",
        session=session,
        tenant=tenant,
    )


@router.post("/payables/{payable_id}/reject", response_model=PayableItem)
async def reject_payable(
    payable_id: str,
    session: AsyncSession = Depends(get_db_session),
    tenant: TenantContext = Depends(require_write_context),
):
    return await review_payable(
        payable_id=payable_id,
        new_status="rejected",
        session=session,
        tenant=tenant,
    )
