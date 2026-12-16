"""Persist explicit owner answers scoped to the reviewed deck composition."""

from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from app.legacy_tables import commander_intents
from app.models import Deck


def save_intent(
    session: Session,
    deck_id: int,
    user_id: int,
    composition: str,
    *,
    combo: bool | None,
    extra_turns: bool | None,
    land_denial: bool | None,
) -> None:
    deck = session.scalar(
        select(Deck).where(Deck.id == deck_id, Deck.user_id == user_id).with_for_update()
    )
    if deck is None or deck.retired_at is not None:
        raise LookupError("Deck not found")
    table = commander_intents
    session.execute(delete(table).where(table.c.deck_id == deck_id))
    session.execute(
        insert(table).values(
            deck_id=deck_id,
            composition=composition,
            combo=combo,
            extra_turns=extra_turns,
            land_denial=land_denial,
        )
    )


def load_intent(session: Session, deck_id: int, user_id: int, composition: str) -> dict:
    table = commander_intents
    statement = (
        select(table)
        .join(Deck, Deck.id == table.c.deck_id)
        .where(
            table.c.deck_id == deck_id,
            Deck.user_id == user_id,
            table.c.composition == composition,
        )
    )
    row = session.execute(statement).mappings().first()
    return dict(row) if row else {}
