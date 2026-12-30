from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import TenantContext, require_authenticated_context
from app.api.schemas.billing import CurrentPlanResponse, ProviderStatusResponse
from app.db.session import get_db_session
from app.services.asaas import AsaasClient
from app.services.billing import get_current_plan

router = APIRouter(prefix="/billing", tags=["Billing"])


@router.get("/current-plan", response_model=CurrentPlanResponse)
async def current_plan(
    context: TenantContext = Depends(require_authenticated_context),
    session: AsyncSession = Depends(get_db_session),
):
    return await get_current_plan(session=session, context=context)


@router.get("/provider-status", response_model=ProviderStatusResponse)
async def provider_status(
    context: TenantContext = Depends(require_authenticated_context),
):
    """Read-only billing provider state; never exposes the API key.

    The check lists at most one customer at the provider, which proves
    the key is accepted without creating any charge or record.
    """
    return await AsaasClient.from_settings().check_connection()
