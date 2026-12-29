"""Tenant data export: everything the organization owns, as JSON.

The export is the tenant's own backup/portability copy (LGPD portability):
organization, members, document metadata, payables and audit events, all
scoped to the caller's tenant. Secrets never leave: password hashes, API
key hashes and internal storage paths are excluded by construction (the
queries name their columns instead of selecting whole rows).
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import TenantContext
from app.services.audit import record_audit_event
from app.services.organizations import ensure_manager

_QUERIES: dict[str, str] = {
    "organization": """
        SELECT id::text AS id, name, created_at, updated_at
        FROM organizations
        WHERE id::text = :tenant_id
    """,
    "members": """
        SELECT u.id::text AS user_id, u.email, u.full_name, m.role,
               m.created_at AS member_since
        FROM organization_memberships m
        JOIN users u ON u.id = m.user_id
        WHERE m.organization_id::text = :tenant_id
        ORDER BY m.created_at
    """,
    "documents": """
        SELECT sd.id::text AS id, sd.file_name, sd.content_type,
               sd.file_size, sd.metadata, sd.created_at,
               COUNT(dc.id)::int AS chunks_count
        FROM source_documents sd
        LEFT JOIN document_chunks dc
            ON dc.source_document_id = sd.id AND dc.tenant_id = :tenant_id
        WHERE sd.tenant_id = :tenant_id
        GROUP BY sd.id, sd.file_name, sd.content_type, sd.file_size,
                 sd.metadata, sd.created_at
        ORDER BY sd.created_at
    """,
    "payables": """
        SELECT id::text AS id, source_document_id::text AS source_document_id,
               file_name, content_type, supplier_name, supplier_document,
               document_number, amount, due_date, issue_date, barcode,
               status, extraction, created_at, updated_at, reviewed_at
        FROM payables
        WHERE tenant_id = :tenant_id
        ORDER BY created_at
    """,
    "audit_events": """
        SELECT id::text AS id, actor_user_id, actor_roles, action,
               resource_type, resource_id, metadata, created_at
        FROM audit_events
        WHERE tenant_id = :tenant_id
        ORDER BY created_at
    """,
}


async def export_tenant_data(
    *,
    session: AsyncSession,
    context: TenantContext,
) -> dict[str, Any]:
    ensure_manager(context)
    payload: dict[str, Any] = {
        "exported_at": datetime.now(UTC).isoformat(),
        "tenant_id": context.tenant_id,
        "format_version": 1,
    }
    for key, query in _QUERIES.items():
        result = await session.execute(text(query), {"tenant_id": context.tenant_id})
        rows = [dict(row) for row in result.mappings().all()]
        payload[key] = rows[0] if key == "organization" and rows else rows
    await record_audit_event(
        session=session,
        tenant=context,
        action="organization.export",
        resource_type="organization",
        resource_id=context.tenant_id,
        metadata={
            "documents": len(payload["documents"]),
            "payables": len(payload["payables"]),
        },
    )
    return payload
