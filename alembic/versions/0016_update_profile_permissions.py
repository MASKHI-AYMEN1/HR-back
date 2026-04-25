"""update profile permissions

Revision ID: 0016_update_profile_permissions
Revises: 0015_update_candidature_status_enum
Create Date: 2026-03-10

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0016_update_profile_permissions'
down_revision = '0015_update_candidature_status_enum'
branch_labels = None
depends_on = None


def upgrade():
    # Create enum type for permission levels
    # First check if enum exists
    connection = op.get_bind()
    result = connection.execute(sa.text("SELECT 1 FROM pg_type WHERE typname = 'permissionlevel'"))
    if not result.scalar():
        permission_level_enum = sa.Enum('read', 'write', 'admin', name='permissionlevel')
        permission_level_enum.create(connection, checkfirst=True)
    
    # Update permission level column type if needed
    # This will work if the column is currently a string
    try:
        connection.execute(sa.text("ALTER TABLE permissions ALTER COLUMN level TYPE permissionlevel USING level::text::permissionlevel"))
    except Exception as e:
        # If conversion fails, level might already be enum type
        print(f"Note: Could not convert level column: {e}")


def downgrade():
    # Revert permission level to string
    connection = op.get_bind()
    try:
        connection.execute(sa.text("ALTER TABLE permissions ALTER COLUMN level TYPE VARCHAR USING level::text"))
    except Exception as e:
        print(f"Note: Could not revert level column: {e}")
    
    # Drop enum type
    try:
        connection.execute(sa.text("DROP TYPE IF EXISTS permissionlevel"))
    except Exception as e:
        print(f"Note: Could not drop enum: {e}")
