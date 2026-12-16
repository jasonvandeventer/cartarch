"""Owner answers are scoped to composition and never inferred from card text."""

from types import SimpleNamespace

import pytest

from app.brackets.evidence import collect_candidates
from app.brackets.intent import load_intent, save_intent
from app.models import Deck


def test_intent_scope(db, user):
    deck = Deck(user_id=user.id, name="Intent", declared_bracket=3)
    db.add(deck)
    db.flush()
    save_intent(db, deck.id, user.id, "a" * 64, combo=True, extra_turns=None, land_denial=False)
    assert load_intent(db, deck.id, user.id, "a" * 64)["combo"] is True
    assert load_intent(db, deck.id, user.id, "b" * 64) == {}
    assert load_intent(db, deck.id, user.id + 1000, "a" * 64) == {}
    with pytest.raises(LookupError):
        save_intent(
            db, deck.id, user.id + 1000, "a" * 64, combo=False, extra_turns=False, land_denial=False
        )
    assert deck.declared_bracket == 3


def test_oracle_candidates():
    rows = [
        SimpleNamespace(card=SimpleNamespace(name="Time Warp", oracle_text="Take an extra turn.")),
        SimpleNamespace(card=SimpleNamespace(name="Armageddon", oracle_text="Destroy all lands.")),
        SimpleNamespace(card=SimpleNamespace(name="Combat", oracle_text="An extra combat phase.")),
    ]
    assert collect_candidates(rows) == (["Time Warp"], ["Armageddon"])
