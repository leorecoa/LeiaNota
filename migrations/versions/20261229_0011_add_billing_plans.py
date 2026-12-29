"""Add billing plans, organization subscriptions and monthly usage.

Revision ID: 20261229_0011
Revises: 20261228_0010
Create Date: 2026-12-29
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20261229_0011"
down_revision: str | None = "20261228_0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS billing_plans (
            code VARCHAR(40) PRIMARY KEY,
            name VARCHAR(80) NOT NULL,
            monthly_price_cents INTEGER NOT NULL,
            document_limit INTEGER NOT NULL,
            user_limit INTEGER NOT NULL,
            is_public BOOLEAN NOT NULL DEFAULT true,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT billing_plans_price_check
                CHECK (monthly_price_cents >= 0),
            CONSTRAINT billing_plans_document_limit_check
                CHECK (document_limit > 0),
            CONSTRAINT billing_plans_user_limit_check
                CHECK (user_limit > 0)
        )
        """
    )
    op.execute(
        """
        INSERT INTO billing_plans (
            code, name, monthly_price_cents, document_limit, user_limit,
            is_public
        )
        VALUES
            ('piloto', 'Piloto', 14900, 300, 3, false),
            ('essencial', 'Essencial', 19900, 300, 3, true),
            ('profissional', 'Profissional', 39900, 1000, 10, true)
        ON CONFLICT (code) DO NOTHING
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS organization_subscriptions (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id UUID NOT NULL UNIQUE
                REFERENCES organizations(id) ON DELETE CASCADE,
            plan_code VARCHAR(40) NOT NULL
                REFERENCES billing_plans(code),
            status VARCHAR(30) NOT NULL DEFAULT 'trial',
            trial_ends_at TIMESTAMP,
            current_period_start TIMESTAMP,
            current_period_end TIMESTAMP,
            price_locked_until TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT organization_subscriptions_status_check
                CHECK (status IN (
                    'trial', 'active', 'grace', 'blocked', 'canceled'
                ))
        )
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_organization_subscriptions_status
        ON organization_subscriptions(status)
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS organization_usage_months (
            organization_id UUID NOT NULL
                REFERENCES organizations(id) ON DELETE CASCADE,
            period_month DATE NOT NULL,
            documents_processed INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (organization_id, period_month),
            CONSTRAINT organization_usage_months_documents_check
                CHECK (documents_processed >= 0)
        )
        """
    )
    # Existing organizations start on the Essencial trial. No charge is
    # created here; billing activation is a later, separately approved step.
    op.execute(
        """
        INSERT INTO organization_subscriptions (
            organization_id, plan_code, status, trial_ends_at
        )
        SELECT
            id,
            'essencial',
            'trial',
            CURRENT_TIMESTAMP + INTERVAL '14 days'
        FROM organizations
        ON CONFLICT (organization_id) DO NOTHING
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS organization_usage_months")
    op.execute(
        "DROP INDEX IF EXISTS idx_organization_subscriptions_status"
    )
    op.execute("DROP TABLE IF EXISTS organization_subscriptions")
    op.execute("DROP TABLE IF EXISTS billing_plans")
