"""Verify legacy evidence survives refresh and shadow traversals are bounded."""

import json

import pytest
from sqlalchemy import func, select, text

from app.bracket_v2_service import BracketEstimate, Finding, persist_estimate
from app.brackets.archive import archive_legacy
from app.brackets.refresh import refresh_batch
from app.legacy_tables import commander_evaluations, commander_legacy_archive
from app.models import Deck


def test_legacy_replacement_archives_findings(db, user):
    deck = Deck(user_id=user.id, name="Archive")
    db.add(deck)
    db.flush()
    first = BracketEstimate(
        mechanics_bracket=3,
        final_bracket=3,
        findings=[Finding("test", "Card", "info", "Original evidence")],
    )
    persist_estimate(db, deck.id, first)
    assert archive_legacy(db, deck.id) == 1
    assert archive_legacy(db, deck.id) == 0
    persist_estimate(db, deck.id, BracketEstimate(mechanics_bracket=4, final_bracket=4))
    rows = db.execute(select(commander_legacy_archive)).mappings().all()
    assert len(rows) == 1
    assert json.loads(rows[0]["payload"])["findings"][0]["message"] == "Original evidence"


def test_shadow_refresh_pages_and_reuses(db, user):
    db.add_all([Deck(user_id=user.id, name=f"Deck {i}") for i in range(3)])
    db.commit()
    cursor, visited = refresh_batch(db, limit=2)
    assert cursor > 0 and visited == 2
    assert refresh_batch(db, after_id=cursor, limit=2) == (0, 1)
    assert db.scalar(select(func.count()).select_from(commander_evaluations)) == 3
    refresh_batch(db, limit=2)
    assert db.scalar(select(func.count()).select_from(commander_evaluations)) == 3


@pytest.mark.parametrize("database_failure", [False, True])
def test_failed_deck_rolls_back_then_retries_without_blocking_others(
    db, user, monkeypatch, database_failure
):
    from app.brackets import refresh

    decks = [Deck(user_id=user.id, name=name) for name in ("Fails once", "Succeeds")]
    db.add_all(decks)
    db.flush()
    ids = [deck.id for deck in decks]
    for deck in decks:
        persist_estimate(db, deck.id, BracketEstimate(mechanics_bracket=3, final_bracket=3))
    db.commit()
    original = refresh.shadow_evaluate
    failed = False

    def fail_after_write(session, deck_id, user_id):
        nonlocal failed
        result = original(session, deck_id, user_id)
        if deck_id == ids[0] and not failed:
            failed = True
            if database_failure:
                session.execute(text("SELECT missing_column FROM commander_evaluations"))
            raise RuntimeError("Injected evaluation failure after snapshot write")
        return result

    monkeypatch.setattr(refresh, "shadow_evaluate", fail_after_write)
    cursor, visited = refresh_batch(db, limit=2)
    assert (cursor, visited) == (ids[1], 2)
    assert db.scalars(select(commander_evaluations.c.deck_id)).all() == [ids[1]]
    assert db.scalars(select(commander_legacy_archive.c.deck_id)).all() == [ids[1]]
    assert refresh_batch(db, after_id=cursor, limit=2) == (0, 0)
    assert refresh_batch(db, limit=2) == (ids[1], 2)
    assert set(db.scalars(select(commander_evaluations.c.deck_id))) == set(ids)
    assert set(db.scalars(select(commander_legacy_archive.c.deck_id))) == set(ids)
    refresh_batch(db, limit=2)
    assert db.scalar(select(func.count()).select_from(commander_evaluations)) == 2
