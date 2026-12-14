"""Owner-scoped v5 evaluation history; no legacy table writes."""

import json
from dataclasses import asdict

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from app.brackets.evaluator import Evaluation
from app.legacy_tables import commander_evaluations
from app.models import Deck


def append_evaluation(
    session: Session, deck_id: int, user_id: int, fingerprint: str, result: Evaluation
) -> int:
    """Append a snapshot within the caller's transaction."""
    if session.scalar(select(Deck.id).where(Deck.id == deck_id, Deck.user_id == user_id)) is None:
        raise LookupError("Deck not found")
    statement = (
        insert(commander_evaluations)
        .values(
            deck_id=deck_id,
            ruleset_id=result.ruleset_id,
            list_version=result.list_version,
            engine_version=result.engine_version,
            input_fingerprint=fingerprint,
            floor=result.floor,
            complete=result.complete,
            payload=json.dumps(asdict(result), sort_keys=True),
        )
        .returning(commander_evaluations.c.id)
    )
    return session.execute(statement).scalar_one()


def latest_evaluation(session: Session, deck_id: int, user_id: int) -> dict | None:
    """Read the latest snapshot for the owning user only."""
    table = commander_evaluations
    statement = (
        select(table)
        .join(Deck, Deck.id == table.c.deck_id)
        .where(table.c.deck_id == deck_id, Deck.user_id == user_id)
        .order_by(table.c.id.desc())
        .limit(1)
    )
    row = session.execute(statement).mappings().first()
    return dict(row) if row else None
