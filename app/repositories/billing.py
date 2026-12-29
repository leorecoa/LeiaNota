from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

TRIAL_DAYS = 14
TRIAL_PLAN_CODE = "essencial"


@dataclass(frozen=True)
class BillingPlanRecord:
    code: str
    name: str
    monthly_price_cents: int
    document_limit: int
    user_limit: int
    is_public: bool


@dataclass(frozen=True)
class SubscriptionRecord:
    id: UUID
    organization_id: UUID
    plan: BillingPlanRecord
    status: str
    trial_ends_at: datetime | None
    current_period_start: datetime | None
    current_period_end: datetime | None
    price_locked_until: datetime | None
    created_at: datetime


@dataclass(frozen=True)
class UsageRecord:
    organization_id: UUID
    period_month: date
    documents_processed: int
    active_users: int


_SUBSCRIPTION_SELECT = """
    SELECT
        s.id,
        s.organization_id,
        s.status,
        s.trial_ends_at,
        s.current_period_start,
        s.current_period_end,
        s.price_locked_until,
        s.created_at,
        p.code AS plan_code,
        p.name AS plan_name,
        p.monthly_price_cents,
        p.document_limit,
        p.user_limit,
        p.is_public
    FROM organization_subscriptions s
    JOIN billing_plans p ON p.code = s.plan_code
"""


class BillingRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    @staticmethod
    def _plan_from_row(row) -> BillingPlanRecord:
        return BillingPlanRecord(
            code=row["code"] if "code" in row else row["plan_code"],
            name=row["name"] if "name" in row else row["plan_name"],
            monthly_price_cents=int(row["monthly_price_cents"]),
            document_limit=int(row["document_limit"]),
            user_limit=int(row["user_limit"]),
            is_public=bool(row["is_public"]),
        )

    @classmethod
    def _subscription_from_row(cls, row) -> SubscriptionRecord:
        return SubscriptionRecord(
            id=row["id"],
            organization_id=row["organization_id"],
            plan=cls._plan_from_row(row),
            status=row["status"],
            trial_ends_at=row["trial_ends_at"],
            current_period_start=row["current_period_start"],
            current_period_end=row["current_period_end"],
            price_locked_until=row["price_locked_until"],
            created_at=row["created_at"],
        )

    async def list_plans(self) -> list[BillingPlanRecord]:
        result = await self.session.execute(
            text(
                """
                SELECT
                    code, name, monthly_price_cents, document_limit,
                    user_limit, is_public
                FROM billing_plans
                ORDER BY monthly_price_cents
                """
            )
        )
        return [self._plan_from_row(row) for row in result.mappings().all()]

    async def get_subscription(
        self, *, organization_id: UUID
    ) -> SubscriptionRecord | None:
        result = await self.session.execute(
            text(
                _SUBSCRIPTION_SELECT
                + " WHERE s.organization_id = :organization_id"
            ),
            {"organization_id": organization_id},
        )
        row = result.mappings().first()
        return self._subscription_from_row(row) if row else None

    async def ensure_trial_subscription(
        self, *, organization_id: UUID
    ) -> SubscriptionRecord:
        await self.session.execute(
            text(
                """
                INSERT INTO organization_subscriptions (
                    organization_id, plan_code, status, trial_ends_at
                )
                VALUES (
                    :organization_id,
                    :plan_code,
                    'trial',
                    CURRENT_TIMESTAMP + (:trial_days * INTERVAL '1 day')
                )
                ON CONFLICT (organization_id) DO NOTHING
                """
            ),
            {
                "organization_id": organization_id,
                "plan_code": TRIAL_PLAN_CODE,
                "trial_days": TRIAL_DAYS,
            },
        )
        await self.session.commit()
        subscription = await self.get_subscription(
            organization_id=organization_id
        )
        if subscription is None:  # pragma: no cover - insert guarantees a row
            raise RuntimeError("Assinatura da organizacao nao encontrada.")
        return subscription

    async def increment_document_usage(
        self, *, organization_id: UUID, period_month: date
    ) -> int:
        result = await self.session.execute(
            text(
                """
                INSERT INTO organization_usage_months (
                    organization_id, period_month, documents_processed
                )
                VALUES (:organization_id, :period_month, 1)
                ON CONFLICT (organization_id, period_month) DO UPDATE
                SET
                    documents_processed =
                        organization_usage_months.documents_processed + 1,
                    updated_at = CURRENT_TIMESTAMP
                RETURNING documents_processed
                """
            ),
            {
                "organization_id": organization_id,
                "period_month": period_month.replace(day=1),
            },
        )
        await self.session.commit()
        return int(result.scalar_one())

    async def get_usage(
        self, *, organization_id: UUID, period_month: date
    ) -> UsageRecord:
        month = period_month.replace(day=1)
        result = await self.session.execute(
            text(
                """
                SELECT
                    COALESCE(
                        (
                            SELECT documents_processed
                            FROM organization_usage_months
                            WHERE organization_id = :organization_id
                              AND period_month = :period_month
                        ),
                        0
                    ) AS documents_processed,
                    (
                        SELECT COUNT(*)
                        FROM organization_memberships
                        WHERE organization_id = :organization_id
                    ) AS active_users
                """
            ),
            {"organization_id": organization_id, "period_month": month},
        )
        row = result.mappings().one()
        return UsageRecord(
            organization_id=organization_id,
            period_month=month,
            documents_processed=int(row["documents_processed"]),
            active_users=int(row["active_users"]),
        )
