"""Opt-in card ownership lookup per playgroup membership."""

import sqlalchemy as sa

from alembic import op

revision = "6b8e75cf3da3"
down_revision = "af01c584e72b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "playgroup_members",
        sa.Column("share_card_ownership", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("playgroup_members", "share_card_ownership")
