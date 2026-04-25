"""add interview evaluation tables

Revision ID: 0020_add_interview_evaluations
Revises: 0019_add_state_machine_status
Create Date: 2026-04-01 14:00:00

"""
from alembic import op
import sqlalchemy as sa

revision = '0020_add_interview_evaluations'
down_revision = '0019_add_state_machine_status'
branch_labels = None
depends_on = None


def upgrade():
    # Create enum types (only if they don't exist)
    # Using raw SQL with IF NOT EXISTS
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE disponibiliteenum AS ENUM ('immediate', 'un_mois', 'deux_mois', 'trois_mois_plus');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE interviewdecisionenum AS ENUM ('en_attente', 'accepte', 'refuse');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)

    # Create interview_evaluations_rh table if not exists
    op.execute("""
        CREATE TABLE IF NOT EXISTS interview_evaluations_rh (
            id VARCHAR(36) PRIMARY KEY,
            candidature_id VARCHAR(36) NOT NULL UNIQUE REFERENCES candidatures(id),
            evaluator_id VARCHAR(36) NOT NULL REFERENCES users(id),
            score_communication FLOAT,
            score_experience FLOAT,
            score_formation FLOAT,
            score_motivation FLOAT,
            score_comportement FLOAT,
            disponibilite disponibiliteenum,
            commentaire TEXT,
            decision interviewdecisionenum NOT NULL DEFAULT 'en_attente',
            date_evaluation TIMESTAMP NOT NULL DEFAULT NOW(),
            date_modification TIMESTAMP,
            is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
            date_deleted TIMESTAMP
        )
    """)
    op.execute("CREATE INDEX IF NOT EXISTS ix_interview_evaluations_rh_id ON interview_evaluations_rh(id)")

    # Create interview_evaluations_technique table if not exists
    op.execute("""
        CREATE TABLE IF NOT EXISTS interview_evaluations_technique (
            id VARCHAR(36) PRIMARY KEY,
            candidature_id VARCHAR(36) NOT NULL UNIQUE REFERENCES candidatures(id),
            evaluator_id VARCHAR(36) NOT NULL REFERENCES users(id),
            points_forts TEXT,
            points_faibles TEXT,
            score_competence_technique FLOAT,
            commentaire TEXT,
            decision interviewdecisionenum NOT NULL DEFAULT 'en_attente',
            date_evaluation TIMESTAMP NOT NULL DEFAULT NOW(),
            date_modification TIMESTAMP,
            is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
            date_deleted TIMESTAMP
        )
    """)
    op.execute("CREATE INDEX IF NOT EXISTS ix_interview_evaluations_technique_id ON interview_evaluations_technique(id)")

    # Create interview_evaluations_manager table if not exists
    op.execute("""
        CREATE TABLE IF NOT EXISTS interview_evaluations_manager (
            id VARCHAR(36) PRIMARY KEY,
            candidature_id VARCHAR(36) NOT NULL UNIQUE REFERENCES candidatures(id),
            evaluator_id VARCHAR(36) NOT NULL REFERENCES users(id),
            commentaire TEXT,
            decision interviewdecisionenum NOT NULL DEFAULT 'en_attente',
            date_evaluation TIMESTAMP NOT NULL DEFAULT NOW(),
            date_modification TIMESTAMP,
            is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
            date_deleted TIMESTAMP
        )
    """)
    op.execute("CREATE INDEX IF NOT EXISTS ix_interview_evaluations_manager_id ON interview_evaluations_manager(id)")


def downgrade():
    op.execute("DROP TABLE IF EXISTS interview_evaluations_manager")
    op.execute("DROP TABLE IF EXISTS interview_evaluations_technique")
    op.execute("DROP TABLE IF EXISTS interview_evaluations_rh")
    op.execute("DROP TYPE IF EXISTS interviewdecisionenum")
    op.execute("DROP TYPE IF EXISTS disponibiliteenum")
