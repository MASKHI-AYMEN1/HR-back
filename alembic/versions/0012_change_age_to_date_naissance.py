"""change age to date_naissance

Revision ID: 0012_change_age_to_date_naissance
Revises: 0011_make_offer_contract_type_list
Create Date: 2026-03-09 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0012_change_age_to_date_naissance'
down_revision = '0011_make_offer_contract_type_list'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add new column date_naissance
    op.add_column('candidatures', sa.Column('date_naissance', sa.Date(), nullable=True))
    
    # Drop old age column
    op.drop_column('candidatures', 'age')


def downgrade() -> None:
    # Add back age column
    op.add_column('candidatures', sa.Column('age', sa.Integer(), nullable=True))
    
    # Drop date_naissance column
    op.drop_column('candidatures', 'date_naissance')
