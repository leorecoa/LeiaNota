from datetime import date
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.billing import BillingRepository


async def start_trial_for_organization(
    *, session: AsyncSession, organization_id: UUID
) -> None:
    """Every new organization starts on the Essencial trial, uncharged."""
    await BillingRepository(session).ensure_trial_subscription(
        organization_id=organization_id
    )


async def record_processed_document(
    *, session: AsyncSession, tenant_id: str, today: date | None = None
) -> int | None:
    """Count one processed document against the monthly plan limit.

    Anonymous/demo tenants are not organizations and have no plan, so they
    are not counted. Enforcement (warning and soft block) arrives with the
    trial/grace step; this only records usage.
    """
    try:
        organization_id = UUID(tenant_id)
    except (TypeError, ValueError):
        return None
    return await BillingRepository(session).increment_document_usage(
        organization_id=organization_id,
        period_month=today or date.today(),
    )
