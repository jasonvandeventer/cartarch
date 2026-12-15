"""Completeness requires positive coverage; intent never erases mechanical evidence."""

import json

import pytest

from app.brackets.evidence import classify_combos
from app.brackets.intent import save_intent
from app.brackets.shadow import prepare_evaluation, shadow_evaluate
from app.combo_refresh_service import deck_combo_fingerprint
from app.deck_composition import resolve_deck_composition
from app.deck_service import resolved_deck_rows
from app.models import Card, Deck, DeckCombo, DeckCommander, InventoryRow, StorageLocation


@pytest.fixture
def assessed_deck(db, user):
    location = StorageLocation(user_id=user.id, name="Evidence", type="deck", mode="managed")
    db.add(location)
    db.flush()
    deck = Deck(user_id=user.id, name="Evidence", storage_location_id=location.id)
    db.add(deck)
    db.flush()
    for name, quantity, role, type_line, oracle in [
        ("Isamaru, Hound of Konda", 1, "commander", "Legendary Creature — Dog", ""),
        ("Plains", 99, None, "Basic Land — Plains", "{T}: Add {W}."),
    ]:
        card = Card(
            name=name,
            scryfall_id=name,
            set_code="tst",
            collector_number=name,
            type_line=type_line,
            oracle_text=oracle,
        )
        db.add(card)
        db.flush()
        db.add(
            InventoryRow(
                user_id=user.id,
                card_id=card.id,
                quantity=quantity,
                role=role,
                storage_location_id=location.id,
                is_pending=False,
            )
        )
    db.flush()
    cache = DeckCombo(
        deck_id=deck.id,
        fingerprint=deck_combo_fingerprint(resolve_deck_composition(db, deck, user.id)),
        payload='{"included": []}',
    )
    db.add(cache)
    db.flush()
    prepared = prepare_evaluation(db, deck.id, user.id)
    save_intent(
        db,
        deck.id,
        user.id,
        prepared["composition"],
        combo=False,
        extra_turns=False,
        land_denial=False,
    )
    return deck, cache


def test_positive_coverage_and_unknown_answers(db, user, assessed_deck):
    deck, _ = assessed_deck
    prepared = prepare_evaluation(db, deck.id, user.id)
    assert prepared["contents_complete"] and prepared["result"].complete
    assert prepared["result"].floor == 2
    save_intent(
        db,
        deck.id,
        user.id,
        prepared["composition"],
        combo=None,
        extra_turns=None,
        land_denial=None,
    )
    result = prepare_evaluation(db, deck.id, user.id)["result"]
    assert not result.complete
    assert len(result.limitations) == 3


@pytest.mark.parametrize(
    "payload,state",
    [
        ('{"included": []}', "fresh"),
        ("{", "malformed"),
        ("null", "malformed"),
        ("[]", "malformed"),
        ("{}", "malformed"),
        ('{"included": [null]}', "malformed"),
        ('{"included": [{"card_names": ["Plains", "Missing"]}]}', "malformed"),
    ],
)
def test_cache_states(db, user, assessed_deck, payload, state):
    deck, cache = assessed_deck
    cache.payload = payload
    prepared = prepare_evaluation(db, deck.id, user.id)
    assert prepared["combo_state"] == state
    assert prepared["result"].complete == (state == "fresh")
    cache.fingerprint = "old"
    assert prepare_evaluation(db, deck.id, user.id)["combo_state"] == (
        "stale" if state == "fresh" else "malformed"
    )
    db.delete(cache)
    db.flush()
    prepared = prepare_evaluation(db, deck.id, user.id)
    assert prepared["combo_state"] == "missing" and not prepared["result"].complete


@pytest.mark.parametrize(
    "outcomes,candidate",
    [
        (["Infinite mana"], True),
        (["Win the game"], True),
        (["Each opponent loses the game"], False),
        (["Draw a card"], False),
        (["Near-infinite mana"], False),
        ([], False),
        (None, False),
    ],
)
def test_two_cards_are_not_automatically_infinite(outcomes, candidate):
    payload = {"included": [{"card_names": ["A", "B"], "results": outcomes}]}
    state, candidates, contextual = classify_combos(payload, {"a", "b"})
    assert state == "fresh"
    assert candidates == (["A + B"] if candidate else [])
    assert contextual == ([] if candidate else ["A + B"])


@pytest.mark.parametrize(
    "entry",
    [
        {},
        {"card_names": []},
        {"card_names": ["A", "a"]},
        {"card_names": ["A", 1]},
        {"card_names": ["A", "B"], "results": "Infinite mana"},
    ],
)
def test_malformed_entry_invalidates_whole_cache(entry):
    assert classify_combos({"included": [entry]}, {"a", "b"}) == ("malformed", [], [])


def test_contents_and_unsupported_coverage(db, user, assessed_deck):
    deck, _ = assessed_deck
    rows = resolved_deck_rows(db, deck, user.id)
    land = rows[1]
    land.is_pending = True
    assert not prepare_evaluation(db, deck.id, user.id)["result"].complete
    land.is_pending = False
    land.quantity = 98
    assert not prepare_evaluation(db, deck.id, user.id)["contents_complete"]
    land.quantity = 99
    commander = rows[0].card
    commander.oracle_text = "Unsupported interaction."
    prepared = prepare_evaluation(db, deck.id, user.id)
    assert prepared["unsupported_cards"] == [commander.name]
    assert not prepared["result"].complete
    commander.oracle_text = None
    assert not prepare_evaluation(db, deck.id, user.id)["result"].complete
    deck.contents_tracked = False
    result = prepare_evaluation(db, deck.id, user.id)["result"]
    assert result.floor is None and not result.complete and result.limitations


@pytest.mark.parametrize(
    "name,quantity,floor,conflict",
    [
        ("Time Warp", 1, 2, None),
        ("Time Warp", 2, 4, "extra_turn_answer_conflict"),
        ("Time Stretch", 1, 4, "extra_turn_answer_conflict"),
        ("Armageddon", 1, 5, "land_denial_answer_conflict"),
        ("Catastrophe", 1, 2, None),
        ("Ral Zarek", 1, 2, None),
    ],
)
def test_mechanics_override_answers_but_conditions_do_not(
    db, user, assessed_deck, name, quantity, floor, conflict
):
    deck, cache = assessed_deck
    land = resolved_deck_rows(db, deck, user.id)[1]
    land.quantity -= quantity
    card = Card(
        name=name,
        scryfall_id=name,
        set_code="tst",
        collector_number=name,
        oracle_text="Take an extra turn." if name == "Ral Zarek" else None,
    )
    db.add(card)
    db.flush()
    db.add(
        InventoryRow(
            user_id=user.id,
            card_id=card.id,
            quantity=quantity,
            storage_location_id=deck.storage_location_id,
            is_pending=False,
        )
    )
    db.flush()
    cache.fingerprint = deck_combo_fingerprint(resolve_deck_composition(db, deck, user.id))
    p = prepare_evaluation(db, deck.id, user.id)
    save_intent(
        db, deck.id, user.id, p["composition"], combo=False, extra_turns=False, land_denial=False
    )
    result = prepare_evaluation(db, deck.id, user.id)["result"]
    assert result.floor == floor
    if conflict:
        assert conflict in {f.code for f in result.findings}
        assert not result.complete
    if name in ("Catastrophe", "Ral Zarek"):
        assert result.complete  # Reviewed conditional effects plus explicit owner answers.


def test_composition_counts_roles_printings_and_anchor(db, user, assessed_deck):
    deck, _ = assessed_deck
    original = prepare_evaluation(db, deck.id, user.id)
    commander, land = resolved_deck_rows(db, deck, user.id)
    land.quantity -= 1
    assert prepare_evaluation(db, deck.id, user.id)["intent"] == {}
    alternate = Card(name="Plains", scryfall_id="other", set_code="tst", collector_number="other")
    db.add(alternate)
    db.flush()
    db.add(
        InventoryRow(
            user_id=user.id,
            card_id=alternate.id,
            quantity=1,
            storage_location_id=deck.storage_location_id,
            is_pending=False,
        )
    )
    db.flush()
    assert prepare_evaluation(db, deck.id, user.id)["composition"] == original["composition"]
    commander.role = None
    db.add(DeckCommander(deck_id=deck.id, card_id=commander.card_id))
    db.flush()
    anchored = prepare_evaluation(db, deck.id, user.id)
    assert anchored["composition"] == original["composition"]
    assert anchored["result"].complete
    land.role = "commander"
    assert prepare_evaluation(db, deck.id, user.id)["intent"] == {}


def test_evidence_changes_create_new_snapshots(db, user, assessed_deck):
    deck, cache = assessed_deck
    first = shadow_evaluate(db, deck.id, user.id)
    assert first["complete"]
    cache.payload = "{"
    second = shadow_evaluate(db, deck.id, user.id)
    assert second["id"] != first["id"] and not second["complete"]
    assert "malformed" in " ".join(json.loads(second["payload"])["limitations"])
    cache.payload = '{"included": []}'
    third = shadow_evaluate(db, deck.id, user.id)
    assert third["id"] != second["id"] and third["complete"]


def test_preview_evidence_states(client, db, user, assessed_deck, monkeypatch):
    import os
    from datetime import timedelta
    from pathlib import Path

    deck, cache = assessed_deck
    deck.declared_bracket = 1
    db.commit()
    monkeypatch.setenv("COMMANDER_V5_SHADOW", "true")
    url = f"/decks/{deck.id}/bracket"
    complete = client.get(url)
    assert complete.status_code == 200
    assert "Supported restriction assessment complete." in complete.text
    assert "not verification of legality" in complete.text
    cache.payload = "{"
    commander = resolved_deck_rows(db, deck, user.id)[0]
    commander.card.name = "Armageddon"
    prepared = prepare_evaluation(db, deck.id, user.id)
    save_intent(
        db,
        deck.id,
        user.id,
        prepared["composition"],
        combo=False,
        extra_turns=False,
        land_denial=False,
    )
    db.commit()
    incomplete = client.get(url)
    assert "Assessment incomplete." in incomplete.text
    assert "Your land-denial answer conflicts" in incomplete.text
    assert "Supported restriction floor: Bracket 5" in incomplete.text
    assert "Combo evidence is malformed." in incomplete.text
    from app.timeutil import utc_now

    cache.payload = '{"included": []}'
    cache.fingerprint = prepared["composition"]
    cache.computed_at = utc_now() - timedelta(days=8)
    db.commit()
    expired = client.get(url)
    assert "Combo evidence is expired." in expired.text
    assert "Supported restriction floor: Bracket 5" in expired.text
    assert "Assessment incomplete." in expired.text
    # Synthetic upstream three-card engine: the contextual bucket also contains
    # multi-card results, so its heading must not call them two-card combos.
    from tests.test_combo_refresh import _add_card

    _add_card(db, user.id, deck, "Engine piece")
    cache.fingerprint = resolve_deck_composition(db, deck, user.id).fingerprint
    cache.computed_at = utc_now()
    cache.payload = json.dumps(
        {
            "included": [
                {
                    "card_names": ["Armageddon", "Plains", "Engine piece"],
                    "results": ["Infinite mana"],
                }
            ]
        }
    )
    db.commit()
    contextual = client.get(url)
    assert "Contextual interactions (finite, conditional, unknown, or multi-card" in contextual.text
    assert "Armageddon + Engine piece + Plains" in contextual.text
    assert "Finite or unclassified two-card interactions" not in contextual.text
    directory = os.getenv("AUDIT_BROWSER_FIXTURES")
    if directory:
        Path(directory, "commander-complete.html").write_text(complete.text)
        Path(directory, "commander-incomplete.html").write_text(incomplete.text)
        Path(directory, "commander-expired.html").write_text(expired.text)
        Path(directory, "commander-contextual.html").write_text(contextual.text)


def test_older_cache_without_setup_cannot_claim_complete(db, user, assessed_deck):
    deck, cache = assessed_deck
    cache.payload = json.dumps(
        {
            "included": [
                {
                    "card_names": ["Isamaru, Hound of Konda", "Plains"],
                    "results": ["Infinite card draw"],
                }
            ]
        }
    )
    db.flush()
    prepared = prepare_evaluation(db, deck.id, user.id)
    assert prepared["combo_state"] == "fresh"
    assert not prepared["result"].complete
    assert prepared["dimensions"]["interaction_coverage"] == "partial"
    assert "prerequisites were not retained" in " ".join(prepared["result"].limitations)
