"""Add candidature and attachment tables

Revision ID: 0006_add_candidature_and_attachment
Revises: 0005_add_soft_delete_fields
Create Date: 2026-03-02 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = '0006_add_candidature_and_attachment'
down_revision = '0005_add_soft_delete_fields'
branch_labels = None
depends_on = None


def upgrade():
    # candidature table
    op.create_table(
        'candidatures',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('offer_id', sa.String(length=36), sa.ForeignKey('offers.id'), nullable=False),
        sa.Column('first_name', sa.String(), nullable=False),
        sa.Column('last_name', sa.String(), nullable=False),
        sa.Column('phone', sa.String(), nullable=True),
        sa.Column('email', sa.String(), nullable=True),
        sa.Column('age', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('date_deleted', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(length=36), nullable=True),
    )

    # attachments table
    op.create_table(
        'attachments',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('candidature_id', sa.String(length=36), sa.ForeignKey('candidatures.id'), nullable=False),
        sa.Column('file_name', sa.String(), nullable=False),
        sa.Column('file_url', sa.String(), nullable=False),
        sa.Column('file_type', sa.String(), nullable=False),
        sa.Column('uploaded_at', sa.DateTime(), nullable=False),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('date_deleted', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(length=36), nullable=True),
    )


def downgrade():
    op.drop_table('attachments')
    op.drop_table('candidatures')
