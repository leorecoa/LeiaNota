import asyncio
from datetime import date, datetime
from pathlib import Path
from uuid import UUID

from app.repositories.billing import BillingRepository
from app.services.billing import record_processed_document

MIGRATION = (
    Path(__file__).resolve().parents[1]
    / "migrations"
    / "versions"
    / "20261229_0011_add_billing_plans.py"
)
ORG_ID = UUID("11111111-1111-1111-1111-111111111111")


def test_migration_seeds_approved_plans_and_limits():
    text = MIGRATION.read_text(encoding="utf-8")
    assert "('piloto', 'Piloto', 14900, 300, 3, false)" in text
    assert "('essencial', 'Essencial', 19900, 300, 3, true)" in text
    assert "('profissional', 'Profissional', 39900, 1000, 10, true)" in text
    assert "'trial', 'active', 'grace', 'blocked', 'canceled'" in text
    assert "INTERVAL '14 days'" in text
    assert "organization_usage_months" in text
    assert 'down_revision: str | None = "20261228_0010"' in text


class FakeResult:
    def __init__(self, rows=None, scalar=None):
        self._rows = rows or []
        self._scalar = scalar

    def mappings(self):
        return self

    def all(self):
        return self._rows

    def first(self):
        return self._rows[0] if self._rows else None

    def one(self):
        return self._rows[0]

    def scalar_one(self):
        return self._scalar


class FakeSession:
    def __init__(self, results):
        self.results = list(results)
        self.calls = []
        self.commits = 0

    async def execute(self, statement, params=None):
        self.calls.append((str(statement), params or {}))
        return self.results.pop(0)

    async def commit(self):
        self.commits += 1


def subscription_row():
    return {
        "id": UUID("22222222-2222-2222-2222-222222222222"),
        "organization_id": ORG_ID,
        "status": "trial",
        "trial_ends_at": datetime(2027, 1, 12),
        "current_period_start": None,
        "current_period_end": None,
        "price_locked_until": None,
        "created_at": datetime(2026, 12, 29),
        "plan_code": "essencial",
        "plan_name": "Essencial",
        "monthly_price_cents": 19900,
        "document_limit": 300,
        "user_limit": 3,
        "is_public": True,
    }


def test_ensure_trial_subscription_is_idempotent_insert():
    session = FakeSession([FakeResult(), FakeResult([subscription_row()])])
    subscription = asyncio.run(
        BillingRepository(session).ensure_trial_subscription(
            organization_id=ORG_ID
        )
    )
    assert subscription.status == "trial"
    assert subscription.plan.code == "essencial"
    assert subscription.plan.document_limit == 300
    insert_sql, params = session.calls[0]
    assert "ON CONFLICT (organization_id) DO NOTHING" in insert_sql
    assert params == {
        "organization_id": ORG_ID,
        "plan_code": "essencial",
        "trial_days": 14,
    }
    assert session.commits == 1


def test_increment_document_usage_normalizes_month():
    session = FakeSession([FakeResult(scalar=7)])
    total = asyncio.run(
        BillingRepository(session).increment_document_usage(
            organization_id=ORG_ID, period_month=date(2026, 12, 29)
        )
    )
    assert total == 7
    assert session.calls[0][1]["period_month"] == date(2026, 12, 1)


def test_get_usage_counts_documents_and_members():
    session = FakeSession(
        [FakeResult([{"documents_processed": 42, "active_users": 2}])]
    )
    usage = asyncio.run(
        BillingRepository(session).get_usage(
            organization_id=ORG_ID, period_month=date(2026, 12, 15)
        )
    )
    assert usage.documents_processed == 42
    assert usage.active_users == 2
    assert usage.period_month == date(2026, 12, 1)


def test_record_processed_document_skips_non_organization_tenant():
    session = FakeSession([])
    result = asyncio.run(
        record_processed_document(session=session, tenant_id="tenant-a")
    )
    assert result is None
    assert session.calls == []
