"""update candidature status enum

Revision ID: 0015_update_candidature_status_enum
Revises: 0014_add_candidature_evaluations
Create Date: 2026-03-10

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0015_update_candidature_status_enum'
down_revision = '0014_add_candidature_evaluations'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # PostgreSQL requires special handling for enum types
    # First, we need to add the new values to the enum
    op.execute("ALTER TYPE candidaturestatusenum ADD VALUE IF NOT EXISTS 'accepter'")
    op.execute("ALTER TYPE candidaturestatusenum ADD VALUE IF NOT EXISTS 'refuser'")
    op.execute("ALTER TYPE candidaturestatusenum ADD VALUE IF NOT EXISTS 'entretien'")
    op.execute("ALTER TYPE candidaturestatusenum ADD VALUE IF NOT EXISTS 'en_attente'")
    
    # Update existing data to map old values to new ones
    op.execute("""
        UPDATE candidatures 
        SET status = 'accepter' 
        WHERE status = 'accepte'
    """)
    
    op.execute("""
        UPDATE candidatures 
        SET status = 'refuser' 
        WHERE status = 'refuse'
    """)
    
    op.execute("""
        UPDATE candidatures 
        SET status = 'en_attente' 
        WHERE status = 'en_cours'
    """)
    
    # Change default value
    op.alter_column('candidatures', 'status',
                    server_default='en_attente',
                    existing_type=sa.Enum('accepter', 'refuser', 'entretien', 'en_attente', name='candidaturestatusenum'),
                    existing_nullable=False)


def downgrade() -> None:
    # Revert data changes
    op.execute("""
        UPDATE candidatures 
        SET status = 'accepte' 
        WHERE status = 'accepter'
    """)
    
    op.execute("""
        UPDATE candidatures 
        SET status = 'refuse' 
        WHERE status = 'refuser'
    """)
    
    op.execute("""
        UPDATE candidatures 
        SET status = 'en_cours' 
        WHERE status = 'en_attente'
    """)
    
    # Revert default value
    op.alter_column('candidatures', 'status',
                    server_default='en_cours',
                    existing_type=sa.Enum('en_cours', 'accepte', 'refuse', name='candidaturestatusenum'),
                    existing_nullable=False)
