"""Add accounts payable review table.

Revision ID: 20261228_0010
Revises: 20260604_0009
Create Date: 2026-12-28
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20261228_0010"
down_revision: str | None = "20260604_0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS payables (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id VARCHAR(128) NOT NULL,
            source_document_id UUID
                REFERENCES source_documents(id) ON DELETE SET NULL,
            file_name VARCHAR(255) NOT NULL,
            content_type VARCHAR(100) NOT NULL,
            storage_path TEXT,
            supplier_name TEXT,
            supplier_document VARCHAR(32),
            document_number VARCHAR(80),
            amount NUMERIC(14, 2),
            due_date DATE,
            issue_date DATE,
            barcode VARCHAR(64),
            status VARCHAR(30) NOT NULL DEFAULT 'pending_review',
            extraction JSONB NOT NULL DEFAULT '{}'::jsonb,
            created_by VARCHAR(255),
            reviewed_by VARCHAR(255),
            reviewed_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT payables_status_check
                CHECK (status IN ('pending_review', 'approved', 'rejected')),
            CONSTRAINT payables_amount_check
                CHECK (amount IS NULL OR amount > 0)
        )
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_payables_tenant_status
        ON payables(tenant_id, status, due_date)
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_payables_tenant_created_at
        ON payables(tenant_id, created_at DESC)
        """
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS idx_payables_tenant_created_at")
    op.execute("DROP INDEX IF EXISTS idx_payables_tenant_status")
    op.execute("DROP TABLE IF EXISTS payables")
