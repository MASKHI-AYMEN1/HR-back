"""add interviews table

Revision ID: 0018_add_interviews_table
Revises: 0017_add_user_id_to_candidature
Create Date: 2026-03-23

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0018_add_interviews_table'
down_revision = '0017_add_user_id_to_candidature'
branch_labels = None
depends_on = None

interview_status_enum = sa.Enum(
    'planifie', 'confirme', 'termine', 'annule',
    name='interviewstatusenum',
)


def upgrade():
    bind = op.get_bind()

    if bind.dialect.name == 'postgresql':
        # Ensure enum type exists
        bind.execute(sa.text(
            "DO $$ BEGIN "
            "CREATE TYPE interviewstatusenum AS ENUM ('planifie','confirme','termine','annule'); "
            "EXCEPTION WHEN duplicate_object THEN null; "
            "END $$;"
        ))
        # Create table only if it doesn't already exist
        bind.execute(sa.text("""
            CREATE TABLE IF NOT EXISTS interviews (
                id VARCHAR(36) PRIMARY KEY,
                candidature_id VARCHAR(36) NOT NULL REFERENCES candidatures(id),
                offer_id VARCHAR(36) NOT NULL REFERENCES offers(id),
                scheduled_at TIMESTAMP NOT NULL,
                duration_minutes INTEGER NOT NULL DEFAULT 60,
                location VARCHAR(500),
                meet_link VARCHAR(500),
                google_calendar_event_id VARCHAR(200),
                interviewer_email VARCHAR(200),
                notes TEXT,
                status interviewstatusenum NOT NULL DEFAULT 'planifie',
                convocation_sent BOOLEAN NOT NULL DEFAULT false,
                convocation_sent_at TIMESTAMP,
                reminder_sent BOOLEAN NOT NULL DEFAULT false,
                reminder_sent_at TIMESTAMP,
                created_at TIMESTAMP NOT NULL,
                created_by VARCHAR(36),
                is_deleted BOOLEAN NOT NULL DEFAULT false,
                date_deleted TIMESTAMP
            );
        """))
        bind.execute(sa.text("CREATE INDEX IF NOT EXISTS ix_interviews_candidature_id ON interviews(candidature_id);"))
        bind.execute(sa.text("CREATE INDEX IF NOT EXISTS ix_interviews_offer_id ON interviews(offer_id);"))
        bind.execute(sa.text("CREATE INDEX IF NOT EXISTS ix_interviews_scheduled_at ON interviews(scheduled_at);"))
    else:
        # SQLite fallback
        op.create_table(
            'interviews',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('candidature_id', sa.String(36), nullable=False),
            sa.Column('offer_id', sa.String(36), nullable=False),
            sa.Column('scheduled_at', sa.DateTime(), nullable=False),
            sa.Column('duration_minutes', sa.Integer(), nullable=False, server_default='60'),
            sa.Column('location', sa.String(500), nullable=True),
            sa.Column('meet_link', sa.String(500), nullable=True),
            sa.Column('google_calendar_event_id', sa.String(200), nullable=True),
            sa.Column('interviewer_email', sa.String(200), nullable=True),
            sa.Column('notes', sa.Text(), nullable=True),
            sa.Column('status', sa.String(20), nullable=False, server_default='planifie'),
            sa.Column('convocation_sent', sa.Boolean(), nullable=False, server_default='0'),
            sa.Column('convocation_sent_at', sa.DateTime(), nullable=True),
            sa.Column('reminder_sent', sa.Boolean(), nullable=False, server_default='0'),
            sa.Column('reminder_sent_at', sa.DateTime(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=False),
            sa.Column('created_by', sa.String(36), nullable=True),
            sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
            sa.Column('date_deleted', sa.DateTime(), nullable=True),
        )


def downgrade():
    op.drop_index('ix_interviews_scheduled_at', table_name='interviews')
    op.drop_index('ix_interviews_offer_id', table_name='interviews')
    op.drop_index('ix_interviews_candidature_id', table_name='interviews')
    op.drop_table('interviews')
