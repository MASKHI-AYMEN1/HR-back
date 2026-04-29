"""add is_closed to interview evaluations

Revision ID: 0025_interview_is_closed
Revises: 0024_remove_interview_date
Create Date: 2026-04-04

"""
from alembic import op
import sqlalchemy as sa

revision = '0025_interview_is_closed'
down_revision = '0024_remove_interview_date'
branch_labels = None
depends_on = None


def upgrade():
    # Add is_closed column to interview_evaluations_rh
    op.add_column('interview_evaluations_rh', 
                  sa.Column('is_closed', sa.Boolean(), nullable=False, server_default='false'))
    
    # Add is_closed column to interview_evaluations_technique
    op.add_column('interview_evaluations_technique', 
                  sa.Column('is_closed', sa.Boolean(), nullable=False, server_default='false'))
    
    # Add is_closed column to interview_evaluations_manager
    op.add_column('interview_evaluations_manager', 
                  sa.Column('is_closed', sa.Boolean(), nullable=False, server_default='false'))
    
    # Update existing records: set is_closed=true where decision is 'accepte' or 'refuse'
    op.execute("""
        UPDATE interview_evaluations_rh 
        SET is_closed = true 
        WHERE decision IN ('accepte', 'refuse')
    """)
    
    op.execute("""
        UPDATE interview_evaluations_technique 
        SET is_closed = true 
        WHERE decision IN ('accepte', 'refuse')
    """)
    
    op.execute("""
        UPDATE interview_evaluations_manager 
        SET is_closed = true 
        WHERE decision IN ('accepte', 'refuse')
    """)


def downgrade():
    # Remove is_closed columns from all three tables
    op.drop_column('interview_evaluations_rh', 'is_closed')
    op.drop_column('interview_evaluations_technique', 'is_closed')
    op.drop_column('interview_evaluations_manager', 'is_closed')
