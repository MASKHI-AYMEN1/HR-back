"""Add soft delete columns to users and offers

Revision ID: 0005_add_soft_delete_fields
Revises: 0004_update_offers_fields
Create Date: 2026-03-01 01:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = '0005_add_soft_delete_fields'
down_revision = '0004_update_offers_fields'
branch_labels = None
depends_on = None


def upgrade():
    # users
    op.add_column('users', sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')))
    op.add_column('users', sa.Column('date_deleted', sa.DateTime(), nullable=True))
    op.add_column('users', sa.Column('deleted_by', sa.String(length=36), nullable=True))

    # offers
    op.add_column('offers', sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')))
    op.add_column('offers', sa.Column('date_deleted', sa.DateTime(), nullable=True))
    op.add_column('offers', sa.Column('deleted_by', sa.String(length=36), nullable=True))


def downgrade():
    op.drop_column('offers', 'deleted_by')
    op.drop_column('offers', 'date_deleted')
    op.drop_column('offers', 'is_deleted')

    op.drop_column('users', 'deleted_by')
    op.drop_column('users', 'date_deleted')
    op.drop_column('users', 'is_deleted')
