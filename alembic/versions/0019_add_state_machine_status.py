"""add state machine status to candidature

Revision ID: 0019_add_state_machine_status
Revises: 0018_add_interviews_table
Create Date: 2026-04-01 12:00:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0019_add_state_machine_status'
down_revision = '0018_add_interviews_table'
branch_labels = None
depends_on = None


def upgrade():
    """
    Add new status values for candidature state machine.
    
    New workflow:
    - en_attente (existing)
    - evaluation_rh (new)
    - evaluation_technique (new)
    - evaluation_manager (new)
    - refuse (new)
    - refuse_evaluation_rh (new)
    - refuse_evaluation_technique (new)
    - refuse_evaluation_manager (new)
    - accepte (new)
    
    Old statuses (kept for compatibility):
    - accepter (existing)
    - refuser (existing)
    - entretien (existing)
    """
    # Add new enum values to existing candidaturestatusenum type
    op.execute("ALTER TYPE candidaturestatusenum ADD VALUE IF NOT EXISTS 'evaluation_rh'")
    op.execute("ALTER TYPE candidaturestatusenum ADD VALUE IF NOT EXISTS 'evaluation_technique'")
    op.execute("ALTER TYPE candidaturestatusenum ADD VALUE IF NOT EXISTS 'evaluation_manager'")
    op.execute("ALTER TYPE candidaturestatusenum ADD VALUE IF NOT EXISTS 'refuse'")
    op.execute("ALTER TYPE candidaturestatusenum ADD VALUE IF NOT EXISTS 'refuse_evaluation_rh'")
    op.execute("ALTER TYPE candidaturestatusenum ADD VALUE IF NOT EXISTS 'refuse_evaluation_technique'")
    op.execute("ALTER TYPE candidaturestatusenum ADD VALUE IF NOT EXISTS 'refuse_evaluation_manager'")
    op.execute("ALTER TYPE candidaturestatusenum ADD VALUE IF NOT EXISTS 'accepte'")


def downgrade():
    """
    Note: PostgreSQL does not support removing values from enum types.
    To properly downgrade, you would need to:
    1. Create a new enum type without the new values
    2. Alter the column to use the new type
    3. Drop the old enum type
    4. Rename the new enum type
    
    This is complex and risky in production, so we don't implement it here.
    """
    pass
