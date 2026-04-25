"""Update offers description length and contract enum

Revision ID: 0004_update_offers_fields
Revises: 0003_add_offers
Create Date: 2026-03-01 00:30:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = '0004_update_offers_fields'
down_revision = '0003_add_offers'
branch_labels = None
depends_on = None


def upgrade():
    # increase description length
    op.alter_column('offers', 'description', existing_type=sa.String(), type_=sa.String(length=1000), nullable=True)

    # create enum type for type_contrat and alter column using cast
    type_enum = sa.Enum('CDI', 'CDD', 'CIVP', name='typecontratenum')
    type_enum.create(op.get_bind(), checkfirst=True)
    # when converting existing string values we need explicit USING
    op.execute(
        """
        ALTER TABLE offers
        ALTER COLUMN type_contrat
        TYPE typecontratenum
        USING type_contrat::typecontratenum
        """
    )


def downgrade():
    op.alter_column('offers', 'description', existing_type=sa.String(length=1000), type_=sa.String(), nullable=True)
    op.alter_column('offers', 'type_contrat', existing_type=sa.Enum('CDI', 'CDD', 'CIVP', name='typecontratenum'), type_=sa.String(), nullable=True)
    type_enum = sa.Enum('CDI', 'CDD', 'CIVP', name='typecontratenum')
    type_enum.drop(op.get_bind(), checkfirst=True)
