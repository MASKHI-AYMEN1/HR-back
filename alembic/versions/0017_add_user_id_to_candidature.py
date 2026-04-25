"""add user_id to candidature

Revision ID: 0017_add_user_id_to_candidature
Revises: 0016_update_profile_permissions
Create Date: 2026-03-15

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0017_add_user_id_to_candidature'
down_revision = '0016_update_profile_permissions'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'candidatures',
        sa.Column('user_id', sa.String(36), nullable=True)
    )
    op.create_index('ix_candidatures_user_id', 'candidatures', ['user_id'])


def downgrade():
    op.drop_index('ix_candidatures_user_id', table_name='candidatures')
    op.drop_column('candidatures', 'user_id')
