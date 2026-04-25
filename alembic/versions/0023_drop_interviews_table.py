"""drop interviews table

Revision ID: 0023_drop_interviews_table
Revises: 0022_add_interview_fields_to_evaluations
Create Date: 2026-04-02

"""
from alembic import op
import sqlalchemy as sa

revision = '0023_drop_interviews_table'
down_revision = '0022_add_interview_fields_to_evaluations'
branch_labels = None
depends_on = None


def upgrade():
    # Drop indexes first
    op.execute("DROP INDEX IF EXISTS ix_interviews_scheduled_at")
    op.execute("DROP INDEX IF EXISTS ix_interviews_offer_id")
    op.execute("DROP INDEX IF EXISTS ix_interviews_candidature_id")
    op.execute("DROP INDEX IF EXISTS ix_interviews_interview_type")
    
    # Drop interviews table
    op.execute("DROP TABLE IF EXISTS interviews")
    
    # Drop enums that are no longer needed
    op.execute("DROP TYPE IF EXISTS interviewstatusenum")
    op.execute("DROP TYPE IF EXISTS interviewtypeenum")


def downgrade():
    # Note: This downgrade would require recreating the interviews table
    # which is complex. In practice, this migration should not be rolled back.
    pass
