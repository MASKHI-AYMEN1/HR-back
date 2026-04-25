"""add is_closed to offers

Revision ID: 0007_add_is_closed_to_offers
Revises: 0006_add_candidature_and_attachment
Create Date: 2025-01-01 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = '0007_add_is_closed_to_offers'
down_revision = '0006_add_candidature_and_attachment'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'offers',
        sa.Column('is_closed', sa.Boolean(), nullable=False, server_default=sa.text('false'))
    )


def downgrade():
    op.drop_column('offers', 'is_closed')
