"""add interview fields to evaluation tables

Revision ID: 0022_add_interview_fields_to_evaluations
Revises: 0021_add_interview_type
Create Date: 2026-04-02

"""
from alembic import op
import sqlalchemy as sa

revision = '0022_add_interview_fields_to_evaluations'
down_revision = '0021_add_interview_type'
branch_labels = None
depends_on = None


def upgrade():
    # Add interview scheduling fields to interview_evaluations_rh
    op.execute("""
        ALTER TABLE interview_evaluations_rh 
        ADD COLUMN IF NOT EXISTS date_entretien TIMESTAMP,
        ADD COLUMN IF NOT EXISTS duree_minutes INTEGER DEFAULT 60,
        ADD COLUMN IF NOT EXISTS lieu VARCHAR(500),
        ADD COLUMN IF NOT EXISTS meet_link VARCHAR(500),
        ADD COLUMN IF NOT EXISTS interviewer_email VARCHAR(200),
        ADD COLUMN IF NOT EXISTS notes_entretien TEXT,
        ADD COLUMN IF NOT EXISTS convocation_sent BOOLEAN NOT NULL DEFAULT FALSE,
        ADD COLUMN IF NOT EXISTS convocation_sent_at TIMESTAMP
    """)
    
    # Make evaluator_id nullable for RH evaluations
    op.execute("""
        ALTER TABLE interview_evaluations_rh 
        ALTER COLUMN evaluator_id DROP NOT NULL
    """)

    # Add interview scheduling fields to interview_evaluations_technique
    op.execute("""
        ALTER TABLE interview_evaluations_technique 
        ADD COLUMN IF NOT EXISTS date_entretien TIMESTAMP,
        ADD COLUMN IF NOT EXISTS duree_minutes INTEGER DEFAULT 60,
        ADD COLUMN IF NOT EXISTS lieu VARCHAR(500),
        ADD COLUMN IF NOT EXISTS meet_link VARCHAR(500),
        ADD COLUMN IF NOT EXISTS interviewer_email VARCHAR(200),
        ADD COLUMN IF NOT EXISTS notes_entretien TEXT,
        ADD COLUMN IF NOT EXISTS convocation_sent BOOLEAN NOT NULL DEFAULT FALSE,
        ADD COLUMN IF NOT EXISTS convocation_sent_at TIMESTAMP
    """)
    
    # Make evaluator_id nullable for Technique evaluations
    op.execute("""
        ALTER TABLE interview_evaluations_technique 
        ALTER COLUMN evaluator_id DROP NOT NULL
    """)

    # Add interview scheduling fields to interview_evaluations_manager
    op.execute("""
        ALTER TABLE interview_evaluations_manager 
        ADD COLUMN IF NOT EXISTS date_entretien TIMESTAMP,
        ADD COLUMN IF NOT EXISTS duree_minutes INTEGER DEFAULT 60,
        ADD COLUMN IF NOT EXISTS lieu VARCHAR(500),
        ADD COLUMN IF NOT EXISTS meet_link VARCHAR(500),
        ADD COLUMN IF NOT EXISTS interviewer_email VARCHAR(200),
        ADD COLUMN IF NOT EXISTS notes_entretien TEXT,
        ADD COLUMN IF NOT EXISTS convocation_sent BOOLEAN NOT NULL DEFAULT FALSE,
        ADD COLUMN IF NOT EXISTS convocation_sent_at TIMESTAMP
    """)
    
    # Make evaluator_id nullable for Manager evaluations
    op.execute("""
        ALTER TABLE interview_evaluations_manager 
        ALTER COLUMN evaluator_id DROP NOT NULL
    """)

    # Create indexes for date_entretien for calendar queries
    op.execute("CREATE INDEX IF NOT EXISTS ix_interview_evaluations_rh_date_entretien ON interview_evaluations_rh(date_entretien)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_interview_evaluations_technique_date_entretien ON interview_evaluations_technique(date_entretien)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_interview_evaluations_manager_date_entretien ON interview_evaluations_manager(date_entretien)")


def downgrade():
    # Drop indexes
    op.execute("DROP INDEX IF EXISTS ix_interview_evaluations_manager_date_entretien")
    op.execute("DROP INDEX IF EXISTS ix_interview_evaluations_technique_date_entretien")
    op.execute("DROP INDEX IF EXISTS ix_interview_evaluations_rh_date_entretien")
    
    # Drop columns from interview_evaluations_manager
    op.execute("""
        ALTER TABLE interview_evaluations_manager 
        DROP COLUMN IF EXISTS date_entretien,
        DROP COLUMN IF EXISTS duree_minutes,
        DROP COLUMN IF EXISTS lieu,
        DROP COLUMN IF EXISTS meet_link,
        DROP COLUMN IF EXISTS interviewer_email,
        DROP COLUMN IF EXISTS notes_entretien,
        DROP COLUMN IF EXISTS convocation_sent,
        DROP COLUMN IF EXISTS convocation_sent_at
    """)
    
    # Drop columns from interview_evaluations_technique
    op.execute("""
        ALTER TABLE interview_evaluations_technique 
        DROP COLUMN IF EXISTS date_entretien,
        DROP COLUMN IF EXISTS duree_minutes,
        DROP COLUMN IF EXISTS lieu,
        DROP COLUMN IF EXISTS meet_link,
        DROP COLUMN IF EXISTS interviewer_email,
        DROP COLUMN IF EXISTS notes_entretien,
        DROP COLUMN IF EXISTS convocation_sent,
        DROP COLUMN IF EXISTS convocation_sent_at
    """)
    
    # Drop columns from interview_evaluations_rh
    op.execute("""
        ALTER TABLE interview_evaluations_rh 
        DROP COLUMN IF EXISTS date_entretien,
        DROP COLUMN IF EXISTS duree_minutes,
        DROP COLUMN IF EXISTS lieu,
        DROP COLUMN IF EXISTS meet_link,
        DROP COLUMN IF EXISTS interviewer_email,
        DROP COLUMN IF EXISTS notes_entretien,
        DROP COLUMN IF EXISTS convocation_sent,
        DROP COLUMN IF EXISTS convocation_sent_at
    """)
