"""Verify independent assessment history and ownership isolation."""

import pytest
from sqlalchemy import func, select

from app.brackets.evaluator import evaluate
from app.brackets.repository import append_evaluation, latest_evaluation
from app.legacy_tables import commander_evaluations, deck_bracket_estimates
from app.models import Deck


def test_history_and_legacy_isolation(db, user):
    deck = Deck(user_id=user.id, name="Snapshot", declared_bracket=3)
    db.add(deck)
    db.flush()
    first = append_evaluation(db, deck.id, user.id, "a" * 64, evaluate(["Sol Ring"]))
    second = append_evaluation(db, deck.id, user.id, "b" * 64, evaluate(["Ancient Tomb"]))
    db.commit()
    assert second > first
    assert latest_evaluation(db, deck.id, user.id)["floor"] == 4
    assert db.scalar(select(func.count()).select_from(commander_evaluations)) == 2
    assert db.scalar(select(func.count()).select_from(deck_bracket_estimates)) == 0
    assert deck.declared_bracket == 3
    assert latest_evaluation(db, deck.id, user.id + 1000) is None
    with pytest.raises(LookupError):
        append_evaluation(db, deck.id, user.id + 1000, "c" * 64, evaluate([]))


def test_snapshot_rollback(db, user):
    deck = Deck(user_id=user.id, name="Rollback")
    db.add(deck)
    db.commit()
    append_evaluation(db, deck.id, user.id, "a" * 64, evaluate([]))
    db.rollback()
    assert latest_evaluation(db, deck.id, user.id) is None
