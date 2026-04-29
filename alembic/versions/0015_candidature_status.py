"""update candidature status enum

Revision ID: 0015_candidature_status
Revises: 0014_add_candidature_evaluations
Create Date: 2026-03-10

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0015_candidature_status'
down_revision = '0014_add_candidature_evaluations'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create enum type first if doesn't exist
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE candidaturestatusenum AS ENUM ('accepter', 'refuser', 'entretien', 'en_attente');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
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
        WHERE status = 'en_cours' OR status NOT IN ('accepter', 'refuser', 'entretien', 'en_attente')
    """)
    
   # Drop the default temporarily
    op.execute("ALTER TABLE candidatures ALTER COLUMN status DROP DEFAULT")
    
    # Convert the column type from varchar to enum
    op.execute("""
        ALTER TABLE candidatures 
        ALTER COLUMN status TYPE candidaturestatusenum USING status::candidaturestatusenum
    """)
    
    # Re-add the default value
    op.execute("""
        ALTER TABLE candidatures 
        ALTER COLUMN status SET DEFAULT 'en_attente'::candidaturestatusenum
    """)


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
