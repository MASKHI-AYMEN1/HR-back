"""add interview type column

Revision ID: 0021_add_interview_type
Revises: 0020_add_interview_evaluations
Create Date: 2026-04-02

"""
from alembic import op
import sqlalchemy as sa

revision = '0021_add_interview_type'
down_revision = '0020_add_interview_evaluations'
branch_labels = None
depends_on = None


def upgrade():
    # Create enum type for interview type
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE interviewtypeenum AS ENUM ('rh', 'technique', 'manager');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)

    # Add interview_type column to interviews table
    op.execute("""
        ALTER TABLE interviews 
        ADD COLUMN IF NOT EXISTS interview_type interviewtypeenum NOT NULL DEFAULT 'rh'
    """)

    # Create index on interview_type for filtering
    op.execute("CREATE INDEX IF NOT EXISTS ix_interviews_interview_type ON interviews(interview_type)")


def downgrade():
    op.execute("DROP INDEX IF EXISTS ix_interviews_interview_type")
    op.execute("ALTER TABLE interviews DROP COLUMN IF EXISTS interview_type")
    op.execute("DROP TYPE IF EXISTS interviewtypeenum")
