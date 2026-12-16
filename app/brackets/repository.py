"""Owner-scoped v5 evaluation history; no legacy table writes."""

import json
from dataclasses import asdict

from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from app.brackets.evaluator import Evaluation
from app.legacy_tables import commander_evaluations
from app.models import Deck


def append_evaluation(
    session: Session,
    deck_id: int,
    user_id: int,
    fingerprint: str,
    result: Evaluation,
    *,
    presentation: dict | None = None,
) -> int:
    """Append and retain the latest 100 v5 snapshots atomically.

    Lock the owning deck to serialize concurrent writers. Legacy archives and
    owner answers are never pruned. Rollback restores the previous history.
    """
    if (
        session.scalar(
            select(Deck.id).where(Deck.id == deck_id, Deck.user_id == user_id).with_for_update()
        )
        is None
    ):
        raise LookupError("Deck not found")
    payload = asdict(result)
    if presentation is not None:
        payload["presentation"] = presentation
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
            payload=json.dumps(payload, sort_keys=True),
        )
        .returning(commander_evaluations.c.id)
    )
    snapshot_id = session.execute(statement).scalar_one()
    table = commander_evaluations
    cutoff = session.scalar(
        select(table.c.id)
        .where(table.c.deck_id == deck_id)
        .order_by(table.c.id.desc())
        .offset(99)
        .limit(1)
    )
    if cutoff is not None:
        session.execute(delete(table).where(table.c.deck_id == deck_id, table.c.id < cutoff))
    return snapshot_id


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
