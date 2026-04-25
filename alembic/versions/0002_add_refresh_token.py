"""Add refresh token to users table

Revision ID: 0002_add_refresh_token
Revises: 0001_initial
Create Date: 2026-02-23 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = '0002_add_refresh_token'
down_revision = '0001_initial'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('users', sa.Column('refresh_token', sa.String(), nullable=True))
    op.add_column('users', sa.Column('refresh_token_expires', sa.DateTime(), nullable=True))


def downgrade():
    op.drop_column('users', 'refresh_token_expires')
    op.drop_column('users', 'refresh_token')
