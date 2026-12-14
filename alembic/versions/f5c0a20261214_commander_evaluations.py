"""Add independent Commander v5 evaluation snapshots."""

import sqlalchemy as sa

from alembic import op

revision = "f5c0a20261214"
down_revision = "6b8e75cf3da3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "commander_evaluations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "deck_id", sa.Integer(), sa.ForeignKey("decks.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("ruleset_id", sa.String(32), nullable=False),
        sa.Column("list_version", sa.String(32), nullable=False),
        sa.Column("engine_version", sa.String(32), nullable=False),
        sa.Column("input_fingerprint", sa.String(64), nullable=False),
        sa.Column("floor", sa.Integer()),
        sa.Column("complete", sa.Boolean(), nullable=False),
        sa.Column("payload", sa.Text(), nullable=False),
        sa.Column(
            "generated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index("ix_commander_evaluations_deck", "commander_evaluations", ["deck_id", "id"])


def downgrade() -> None:
    # Explicit downgrade only; application rollback leaves the expanded schema intact.
    op.drop_index("ix_commander_evaluations_deck", table_name="commander_evaluations")
    op.drop_table("commander_evaluations")
