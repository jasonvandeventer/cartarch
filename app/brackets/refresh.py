"""Bounded, opt-in shadow refresh, independent of the legacy combo cache writer."""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.brackets.archive import archive_legacy
from app.brackets.shadow import shadow_evaluate
from app.models import Deck

logger = logging.getLogger(__name__)


def refresh_batch(session: Session, after_id: int = 0, limit: int = 3) -> tuple[int, int]:
    """Visit a bounded page; retry failures on the next traversal.

    Returns the next cursor (zero at end of traversal) and number visited.
    Each deck has its own transaction. No external requests are made.
    """
    if limit < 1:
        raise ValueError("limit must be positive")
    statement = (
        select(Deck.id, Deck.user_id)
        .where(Deck.id > after_id, Deck.retired_at.is_(None))
        .order_by(Deck.id)
        .limit(limit)
    )
    decks = session.execute(statement).all()
    for deck_id, user_id in decks:
        try:
            archive_legacy(session, deck_id)
            shadow_evaluate(session, deck_id, user_id)
            session.commit()
        except Exception:
            session.rollback()
            logger.exception("Commander shadow refresh failed for deck %s", deck_id)
    cursor = decks[-1][0] if len(decks) == limit else 0
    return cursor, len(decks)
