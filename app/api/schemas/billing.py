from datetime import date, datetime

from pydantic import BaseModel


class PlanResponse(BaseModel):
    code: str
    name: str
    monthly_price_cents: int
    document_limit: int
    user_limit: int


class CurrentPlanResponse(BaseModel):
    status: str
    plan: PlanResponse | None
    trial_ends_at: datetime | None
    current_period_start: datetime | None
    current_period_end: datetime | None
    price_locked_until: datetime | None
    period_month: date
    documents_processed: int
    active_users: int


class ProviderStatusResponse(BaseModel):
    provider: str
    configured: bool
    environment: str | None
    authenticated: bool
    detail: str
