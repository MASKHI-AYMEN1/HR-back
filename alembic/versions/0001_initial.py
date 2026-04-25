"""Initial migration

Revision ID: 0001_initial
Revises: 
Create Date: 2026-02-18 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = '0001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'users',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('first_name', sa.String(), nullable=True),
        sa.Column('last_name', sa.String(), nullable=True),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('login', sa.String(), nullable=False),
        sa.Column('hashed_password', sa.String(), nullable=False),
        sa.Column('roles', sa.String(), nullable=False),
        sa.Column('photo', sa.String(), nullable=True),
        sa.Column('profile_id', sa.String(length=36), nullable=True),
    )

    op.create_table(
        'profiles',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('description', sa.String(), nullable=True),
    )

    op.create_table(
        'permissions',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('profile_id', sa.String(length=36), nullable=False),
        sa.Column('module', sa.String(), nullable=False),
        sa.Column('level', sa.String(), nullable=False),
    )


def downgrade():
    op.drop_table('users')
