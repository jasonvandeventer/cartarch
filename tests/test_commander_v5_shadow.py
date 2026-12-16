"""Shadow evaluation respects resolved membership, ownership and cache freshness."""

import json

import pytest
from sqlalchemy import func, select

from app.brackets.shadow import shadow_evaluate
from app.combo_refresh_service import deck_combo_fingerprint
from app.deck_composition import resolve_deck_composition
from app.deck_service import create_variant_group, share_card_to_deck
from app.legacy_tables import commander_evaluations, deck_bracket_estimates
from app.models import Card, Deck, DeckCombo, InventoryRow, StorageLocation


def make_deck(db, user, name, group_id=None):
    location = StorageLocation(user_id=user.id, name=name, type="deck", mode="managed")
    db.add(location)
    db.flush()
    deck = Deck(
        user_id=user.id,
        name=name,
        storage_location_id=location.id,
        variant_group_id=group_id,
        declared_bracket=3,
    )
    db.add(deck)
    db.flush()
    return deck


def place(db, user, deck, name, sid):
    card = Card(name=name, scryfall_id=sid, set_code="tst", collector_number=sid)
    db.add(card)
    db.flush()
    row = InventoryRow(
        user_id=user.id,
        card_id=card.id,
        storage_location_id=deck.storage_location_id,
        quantity=1,
        finish="normal",
        is_pending=False,
    )
    db.add(row)
    db.flush()
    return row


def test_shared_card_and_duplicate_printing(db, user):
    group = create_variant_group(db, user.id, "Group")
    source = make_deck(db, user, "Source", group.id)
    target = make_deck(db, user, "Target", group.id)
    row = place(db, user, source, "Ancient Tomb", "one")
    share_card_to_deck(db, user.id, inventory_row_id=row.id, target_deck_id=target.id)
    place(db, user, target, "Ancient Tomb", "two")
    result = shadow_evaluate(db, target.id, user.id)
    assert result["floor"] == 4
    assert json.loads(result["payload"])["game_changers"] == ["Ancient Tomb"]
    assert not result["complete"]
    assert target.declared_bracket == 3
    assert db.scalar(select(func.count()).select_from(deck_bracket_estimates)) == 0


def test_fresh_combo_evidence_and_changed_input(db, user):
    deck = make_deck(db, user, "Combo")
    place(db, user, deck, "A", "a")
    place(db, user, deck, "B", "b")
    first = shadow_evaluate(db, deck.id, user.id)
    assert shadow_evaluate(db, deck.id, user.id)["id"] == first["id"]
    combo = DeckCombo(
        deck_id=deck.id,
        fingerprint=deck_combo_fingerprint(resolve_deck_composition(db, deck, user.id)),
        payload=json.dumps(
            {"included": [{"card_names": ["A", "B"], "results": ["Infinite mana"]}]}
        ),
    )
    db.add(combo)
    db.flush()
    second = shadow_evaluate(db, deck.id, user.id)
    assert second["id"] != first["id"]
    assert json.loads(second["payload"])["findings"][0]["code"] == "combo_intent_review"
    place(db, user, deck, "C", "c")
    third = shadow_evaluate(db, deck.id, user.id)
    assert json.loads(third["payload"])["findings"] == []
    assert db.scalar(select(func.count()).select_from(commander_evaluations)) == 3


def test_placeholder_and_owner_isolation(db, user):
    deck = Deck(user_id=user.id, name="Placeholder", contents_tracked=False)
    db.add(deck)
    db.flush()
    result = shadow_evaluate(db, deck.id, user.id)
    assert result["floor"] is None
    assert not result["complete"]
    with pytest.raises(LookupError):
        shadow_evaluate(db, deck.id, user.id + 1000)
