"""Add status to offers table.

Revision ID: 0013_add_status_to_offers
Revises: 0012_change_age_to_date_naissance
Create Date: 2026-03-10
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = "0013_add_status_to_offers"
down_revision = "0012_change_age_to_date_naissance"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add status column with default 'ouverte'
    op.add_column(
        "offers",
        sa.Column(
            "status",
            sa.String(length=32),
            nullable=False,
            server_default="ouverte",
        ),
    )


def downgrade() -> None:
    op.drop_column("offers", "status")
