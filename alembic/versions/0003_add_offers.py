"""Add offers table

Revision ID: 0003_add_offers
Revises: 0002_add_refresh_token
Create Date: 2026-03-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = '0003_add_offers'
down_revision = '0002_add_refresh_token'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table('offers'):
        op.create_table(
            'offers',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('title', sa.String(), nullable=False),
            sa.Column('date_creation', sa.DateTime(), nullable=False),
            sa.Column('date_deadline', sa.DateTime(), nullable=True),
            sa.Column('description', sa.String(), nullable=True),
            sa.Column('salary', sa.Float(), nullable=True),
            sa.Column('niveau', sa.String(), nullable=True),
            sa.Column('experience_domain', sa.String(), nullable=True),
            sa.Column('type_contrat', sa.String(), nullable=True),
        )
    else:
        # table already exists, skip creation
        pass


def downgrade():
    op.drop_table('offers')
