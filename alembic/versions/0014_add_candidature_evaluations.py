"""Add candidature_evaluations table.

Revision ID: 0014_add_candidature_evaluations
Revises: 0013_add_status_to_offers
Create Date: 2026-03-10
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = "0014_add_candidature_evaluations"
down_revision = "0013_add_status_to_offers"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "candidature_evaluations",
        sa.Column("id", sa.String(36), primary_key=True, index=True),
        sa.Column("candidature_id", sa.String(36), sa.ForeignKey("candidatures.id"), nullable=False),
        sa.Column("evaluator_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        
        # Scores par critère (sur 5)
        sa.Column("score_competences_techniques", sa.Float(), nullable=True),
        sa.Column("score_soft_skills", sa.Float(), nullable=True),
        sa.Column("score_experience", sa.Float(), nullable=True),
        sa.Column("score_formation", sa.Float(), nullable=True),
        sa.Column("score_motivation", sa.Float(), nullable=True),
        sa.Column("score_adequation_poste", sa.Float(), nullable=True),
        
        # Note globale
        sa.Column("score_global", sa.Float(), nullable=True),
        
        # Commentaires
        sa.Column("commentaires", sa.Text(), nullable=True),
        sa.Column("points_forts", sa.Text(), nullable=True),
        sa.Column("points_faibles", sa.Text(), nullable=True),
        
        # Recommandation
        sa.Column("recommandation", sa.String(50), nullable=True),
        
        # Métadonnées
        sa.Column("date_evaluation", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("date_modification", sa.DateTime(), nullable=True),
        
        # Soft delete
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("date_deleted", sa.DateTime(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("candidature_evaluations")
