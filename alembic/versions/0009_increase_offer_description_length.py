"""increase offer description length to 10000

Revision ID: 0009_increase_offer_description_length
Revises: 0008_add_status_to_candidature
Create Date: 2026-03-07
"""
from alembic import op
import sqlalchemy as sa


revision = '0009_increase_offer_description_length'
down_revision = '0008_add_status_to_candidature'
branch_labels = None
depends_on = None


def upgrade():
    # Use batch mode to support both SQLite and PostgreSQL
    with op.batch_alter_table('offers', schema=None) as batch_op:
        batch_op.alter_column('description',
                              existing_type=sa.VARCHAR(length=2400),
                              type_=sa.String(length=10000),
                              existing_nullable=True)


def downgrade():
    with op.batch_alter_table('offers', schema=None) as batch_op:
        batch_op.alter_column('description',
                              existing_type=sa.String(length=10000),
                              type_=sa.VARCHAR(length=2400),
                              existing_nullable=True)
