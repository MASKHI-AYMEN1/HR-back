"""Add google_event_id to interview evaluations

Revision ID: 0026_add_google_event_id
Revises: 0025_add_is_closed_to_interview_evaluations
Create Date: 2026-04-05 14:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0026_add_google_event_id'
down_revision = '0025_add_is_closed_to_interview_evaluations'
branch_labels = None
depends_on = None


def upgrade():
    # Add google_event_id column to all three interview evaluation tables
    op.add_column('interview_evaluations_rh', 
                  sa.Column('google_event_id', sa.String(500), nullable=True))
    op.add_column('interview_evaluations_technique', 
                  sa.Column('google_event_id', sa.String(500), nullable=True))
    op.add_column('interview_evaluations_manager', 
                  sa.Column('google_event_id', sa.String(500), nullable=True))


def downgrade():
    # Remove google_event_id column from all three interview evaluation tables
    op.drop_column('interview_evaluations_manager', 'google_event_id')
    op.drop_column('interview_evaluations_technique', 'google_event_id')
    op.drop_column('interview_evaluations_rh', 'google_event_id')
