from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import TenantContext, require_authenticated_context
from app.api.schemas.billing import CurrentPlanResponse
from app.db.session import get_db_session
from app.services.billing import get_current_plan

router = APIRouter(prefix="/billing", tags=["Billing"])


@router.get("/current-plan", response_model=CurrentPlanResponse)
async def current_plan(
    context: TenantContext = Depends(require_authenticated_context),
    session: AsyncSession = Depends(get_db_session),
):
    return await get_current_plan(session=session, context=context)
