"""Add composition-scoped owner intent without changing legacy declarations."""

import sqlalchemy as sa

from alembic import op

revision = "f5c0b20261214"
down_revision = "f5c0a20261214"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "commander_intents",
        sa.Column(
            "deck_id", sa.Integer(), sa.ForeignKey("decks.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("composition", sa.String(64), nullable=False),
        sa.Column("combo", sa.Boolean()),
        sa.Column("extra_turns", sa.Boolean()),
        sa.Column("land_denial", sa.Boolean()),
    )


def downgrade() -> None:
    op.drop_table("commander_intents")
