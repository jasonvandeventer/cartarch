"""Preserve legacy Commander assessments without altering legacy tables."""

import sqlalchemy as sa

from alembic import op

revision = "f5c0c20261214"
down_revision = "f5c0b20261214"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "commander_legacy_archive",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "deck_id", sa.Integer(), sa.ForeignKey("decks.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("payload", sa.Text(), nullable=False),
        sa.UniqueConstraint("deck_id", "fingerprint", name="uq_commander_legacy_archive_snapshot"),
    )


def downgrade() -> None:
    op.drop_table("commander_legacy_archive")
