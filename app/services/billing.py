from datetime import date
from uuid import UUID

from fastapi import HTTPException, status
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


async def get_current_plan(*, session: AsyncSession, context) -> dict:
    """Read-only plan state for the authenticated organization.

    Without a subscription row the state is reported honestly as
    ``sem_plano``; no plan is invented and nothing is created here.
    """
    try:
        organization_id = UUID(context.tenant_id)
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Organizacao atual invalida.",
        ) from exc
    repository = BillingRepository(session)
    subscription = await repository.get_subscription(
        organization_id=organization_id
    )
    usage = await repository.get_usage(
        organization_id=organization_id, period_month=date.today()
    )
    plan = None
    if subscription is not None:
        plan = {
            "code": subscription.plan.code,
            "name": subscription.plan.name,
            "monthly_price_cents": subscription.plan.monthly_price_cents,
            "document_limit": subscription.plan.document_limit,
            "user_limit": subscription.plan.user_limit,
        }
    return {
        "status": subscription.status if subscription else "sem_plano",
        "plan": plan,
        "trial_ends_at": subscription.trial_ends_at if subscription else None,
        "current_period_start": (
            subscription.current_period_start if subscription else None
        ),
        "current_period_end": (
            subscription.current_period_end if subscription else None
        ),
        "price_locked_until": (
            subscription.price_locked_until if subscription else None
        ),
        "period_month": usage.period_month,
        "documents_processed": usage.documents_processed,
        "active_users": usage.active_users,
    }
