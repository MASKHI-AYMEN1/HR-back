"""add image to offers

Revision ID: 0010_add_image_to_offers
Revises: 0009_increase_offer_description_length
Create Date: 2026-03-07
"""
from alembic import op
import sqlalchemy as sa


revision = '0010_add_image_to_offers'
down_revision = '0009_increase_offer_description_length'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('offers', schema=None) as batch_op:
        batch_op.add_column(sa.Column('image', sa.Text(), nullable=True))


def downgrade():
    with op.batch_alter_table('offers', schema=None) as batch_op:
        batch_op.drop_column('image')
