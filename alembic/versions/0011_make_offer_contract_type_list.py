"""make offer contract type list-compatible

Revision ID: 0011_make_offer_contract_type_list
Revises: 0010_add_image_to_offers
Create Date: 2026-03-08
"""

from alembic import op
import sqlalchemy as sa


revision = '0011_make_offer_contract_type_list'
down_revision = '0010_add_image_to_offers'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table('offers'):
        return

    dialect = bind.dialect.name

    if dialect == 'postgresql':
        op.execute("""
        ALTER TABLE offers
        ALTER COLUMN type_contrat TYPE TEXT
        USING type_contrat::text
        """)

        op.execute("""
        UPDATE offers
        SET type_contrat = '["' || type_contrat || '"]'
        WHERE type_contrat IS NOT NULL
          AND btrim(type_contrat) <> ''
          AND left(btrim(type_contrat), 1) <> '['
        """)

        op.execute("DROP TYPE IF EXISTS typecontratenum")
    else:
        with op.batch_alter_table('offers', schema=None) as batch_op:
            batch_op.alter_column(
                'type_contrat',
                existing_type=sa.String(),
                type_=sa.Text(),
                existing_nullable=True,
            )

        op.execute("""
        UPDATE offers
        SET type_contrat = '["' || type_contrat || '"]'
        WHERE type_contrat IS NOT NULL
          AND trim(type_contrat) <> ''
          AND substr(trim(type_contrat), 1, 1) <> '['
        """)


def downgrade():
    bind = op.get_bind()
    if bind.dialect.name == 'postgresql':
        type_enum = sa.Enum('CDI', 'CDD', 'CIVP', name='typecontratenum')
        type_enum.create(bind, checkfirst=True)
        op.execute("""
        UPDATE offers
        SET type_contrat = trim(both '"' from (type_contrat::json->>0))
        WHERE type_contrat IS NOT NULL
          AND left(btrim(type_contrat), 1) = '['
        """)
        op.execute("""
        ALTER TABLE offers
        ALTER COLUMN type_contrat TYPE typecontratenum
        USING type_contrat::typecontratenum
        """)
    else:
        op.execute("""
        UPDATE offers
        SET type_contrat = replace(replace(replace(type_contrat, '[', ''), ']', ''), '"', '')
        WHERE type_contrat IS NOT NULL
          AND substr(trim(type_contrat), 1, 1) = '['
        """)
