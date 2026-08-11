"""add_migration_intelligence

Revision ID: 2089377489f6
Revises: a8114b4ce73a
Create Date: 2026-07-27 16:24:25.504405

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "2089377489f6"
down_revision: str | Sequence[str] | None = "a8114b4ce73a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "migration_intelligence",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("decision_context", sa.Text(), nullable=True),
        sa.Column("findings", sa.Text(), nullable=True),
        sa.Column("insights", sa.Text(), nullable=True),
        sa.Column("compatibility_analysis", sa.Text(), nullable=True),
        sa.Column("risk_assessment", sa.Text(), nullable=True),
        sa.Column("alternative_analysis", sa.Text(), nullable=True),
        sa.Column("recommendations", sa.Text(), nullable=True),
        sa.Column(
            "confidence_level",
            sa.Enum(
                "VERIFIED",
                "HIGH",
                "MEDIUM",
                "LOW",
                "EXPLORATORY",
                name="migration_confidence_level",
            ),
            nullable=True,
        ),
        sa.Column("supporting_evidence", sa.Text(), nullable=True),
        sa.Column("intelligence_metadata", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["project.id"],
            name=op.f("fk_migration_intelligence_project_id_project"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_migration_intelligence")),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("migration_intelligence")
