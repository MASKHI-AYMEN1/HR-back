"""Add status and interview_date to candidatures table.

Revision ID: 0008_add_status_to_candidature
Revises: 0007_add_is_closed_to_offers
Create Date: 2024-01-01
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = "0008_add_status_to_candidature"
down_revision = "0007_add_is_closed_to_offers"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add status column with default 'en_cours'
    op.add_column(
        "candidatures",
        sa.Column(
            "status",
            sa.String(length=32),
            nullable=False,
            server_default="en_cours",
        ),
    )
    # Add interview_date column (nullable)
    op.add_column(
        "candidatures",
        sa.Column("interview_date", sa.DateTime(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("candidatures", "interview_date")
    op.drop_column("candidatures", "status")
