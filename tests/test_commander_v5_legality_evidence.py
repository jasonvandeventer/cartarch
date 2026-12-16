"""Dated legality overrides and stronger evidence remain separate from intent."""

import json
from types import SimpleNamespace

from app.brackets.evidence import strong_evidence
from app.deck_service import get_card_legality


def test_unban_overrides_stale_commander_cache_only():
    for name in ("Griselbrand", "Sylvan Primordial"):
        card = SimpleNamespace(
            name=name, legalities=json.dumps({"commander": "banned", "modern": "banned"})
        )
        assert get_card_legality(card, "Commander") == "legal"
        assert get_card_legality(card, "modern") == "banned"
        card.legalities = None
        assert get_card_legality(card, "Commander") == "legal"


def test_other_cards_and_missing_cache():
    card = SimpleNamespace(name="Black Lotus", legalities='{"commander":"banned"}')
    assert get_card_legality(card, "commander") == "banned"
    card.legalities = None
    assert get_card_legality(card, "commander") is None


def test_confirmed_effects_are_distinct_from_conditional_candidates():
    rows = [
        SimpleNamespace(card=SimpleNamespace(name=name))
        for name in ("Time Warp", "Ral Zarek", "Temporal Manipulation", "Armageddon")
    ]
    assert strong_evidence(rows) == (["Temporal Manipulation", "Time Warp"], ["Armageddon"])
