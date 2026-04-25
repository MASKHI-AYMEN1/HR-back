"""remove interview_date from candidature

Revision ID: 0024_remove_interview_date_from_candidature
Revises: 0023_drop_interviews_table
Create Date: 2026-04-02

"""
from alembic import op
import sqlalchemy as sa

revision = '0024_remove_interview_date_from_candidature'
down_revision = '0023_drop_interviews_table'
branch_labels = None
depends_on = None


def upgrade():
    # Remove interview_date column from candidatures table
    op.drop_column('candidatures', 'interview_date')


def downgrade():
    # Add interview_date column back
    op.add_column('candidatures', sa.Column('interview_date', sa.DateTime(), nullable=True))
