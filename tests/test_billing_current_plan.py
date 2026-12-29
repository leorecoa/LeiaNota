import asyncio
from datetime import datetime
from types import SimpleNamespace
from uuid import UUID

import pytest
from fastapi import HTTPException

from app.services.billing import get_current_plan
from tests.test_billing_plans import FakeResult, FakeSession, ORG_ID, subscription_row


def context(tenant_id=str(ORG_ID)):
    return SimpleNamespace(tenant_id=tenant_id)


def test_current_plan_returns_trial_plan_and_usage():
    session = FakeSession(
        [
            FakeResult([subscription_row()]),
            FakeResult([{"documents_processed": 42, "active_users": 2}]),
        ]
    )
    payload = asyncio.run(get_current_plan(session=session, context=context()))
    assert payload["status"] == "trial"
    assert payload["plan"]["code"] == "essencial"
    assert payload["plan"]["monthly_price_cents"] == 19900
    assert payload["trial_ends_at"] == datetime(2027, 1, 12)
    assert payload["documents_processed"] == 42
    assert payload["active_users"] == 2
    # Isolation: both reads are scoped to the authenticated organization.
    assert all(
        call[1]["organization_id"] == ORG_ID for call in session.calls
    )
    assert session.commits == 0


def test_current_plan_without_subscription_is_honest():
    session = FakeSession(
        [FakeResult([]), FakeResult([{"documents_processed": 0, "active_users": 1}])]
    )
    payload = asyncio.run(get_current_plan(session=session, context=context()))
    assert payload["status"] == "sem_plano"
    assert payload["plan"] is None
    assert payload["active_users"] == 1


def test_current_plan_rejects_invalid_organization():
    session = FakeSession([])
    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            get_current_plan(session=session, context=context("tenant-demo"))
        )
    assert exc.value.status_code == 400
    assert session.calls == []
