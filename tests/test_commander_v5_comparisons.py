"""Synthetic expectations transcribed from the official restrictions, not evaluate()."""

import json
import os
from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy import text

from app.bracket_v2_service import estimate_bracket_v2, persist_estimate
from app.brackets.comparison import compare_deck
from app.brackets.intent import save_intent
from app.brackets.shadow import prepare_evaluation
from app.deck_composition import resolve_deck_composition
from app.deck_service import create_variant_group, share_card_to_deck
from app.models import DeckCombo, DeckCommander
from app.timeutil import utc_now
from tests.test_combo_refresh import _add_card, _deck, _seed_bracket_rules, _user
from tests.test_gc_sync import _gc

SCENARIOS = json.loads(Path("tests/fixtures/commander-v5-synthetic.json").read_text())


@pytest.mark.parametrize("case", SCENARIOS, ids=lambda c: c["name"])
def test_synthetic_comparison(db, case):
    user = _user(db)
    deck = _deck(db, user.id)
    deck.declared_bracket = case.get("declared", 5)
    commander = _add_card(db, user.id, deck, "Synthetic Commander")
    commander.card.oracle_text = ""
    db.add(DeckCommander(deck_id=deck.id, card_id=commander.card_id))
    count = 1
    if case.get("partners"):
        partner = _add_card(db, user.id, deck, "Synthetic Partner")
        partner.card.oracle_text = ""
        db.add(DeckCommander(deck_id=deck.id, card_id=partner.card_id))
        count += 1
    for name in case["cards"]:
        if case.get("shared"):
            source = _deck(db, user.id)
            group = create_variant_group(db, user.id, "Synthetic variants")
            source.variant_group_id = deck.variant_group_id = group.id
            row = _add_card(db, user.id, source, name, role="commander")
            db.flush()
            share_card_to_deck(db, user.id, inventory_row_id=row.id, target_deck_id=deck.id)
        else:
            row = _add_card(db, user.id, deck, name)
        if name.startswith("Piece "):
            row.card.oracle_text = ""
        count += 1
    lands = _add_card(db, user.id, deck, "Plains")
    lands.quantity = 1 if case.get("incomplete") else 100 - count
    deck.contents_tracked = case.get("tracked", True)
    composition = resolve_deck_composition(db, deck, user.id)
    payload = {"included": []}
    if case.get("outcome"):
        payload["included"] = [
            {
                "id": "synthetic",
                "card_names": case["cards"],
                "results": [case["outcome"]],
                # These synthetic scenarios stipulate all pieces on the
                # battlefield with no additional setup. Missing setup metadata
                # is exercised independently and must remain incomplete.
                "notable_prerequisites": "",
                "card_states": [
                    {
                        "card": name,
                        "zones": ["B"],
                        "battlefield": "",
                        "graveyard": "",
                        "exile": "",
                        "library": "",
                        "commander": False,
                    }
                    for name in case["cards"]
                ],
            }
        ]
    state = case.get("cache", "fresh")
    if state != "missing":
        db.add(
            DeckCombo(
                deck_id=deck.id,
                fingerprint="previous-composition" if state == "stale" else composition.fingerprint,
                payload="{" if state == "malformed" else json.dumps(payload),
                computed_at=utc_now() - timedelta(days=8 if state == "expired" else 0),
            )
        )
    if not case.get("unknown"):
        save_intent(
            db,
            deck.id,
            user.id,
            composition.fingerprint,
            combo=case.get("combo_intent", False),
            extra_turns=False,
            land_denial=False,
        )
    _seed_bracket_rules(db)
    # Controlled historical list: explicitly one card, independent of the v5 list.
    _gc(db, "Aura Shards")
    persist_estimate(db, deck.id, estimate_bracket_v2(db, deck, user.id, combos=payload))
    db.commit()
    before = db.execute(text("SELECT count(*) FROM commander_evaluations")).scalar()
    report = compare_deck(db, deck.id, user.id)
    prepared = prepare_evaluation(db, deck.id, user.id)
    assert report["new_minimum"] == case["expected_floor"]
    assert prepared["result"].complete is case.get("complete", False)
    assert (report["dimensions"]["declared_bracket"] == "known conflict") is case.get(
        "conflict", False
    )
    assert report["dimensions"]["format_legality"] == "separate; not assessed by brackets"
    assert len(report["dimensions"]) == 6
    assert report["previous_assessment"] is not None
    assert db.execute(text("SELECT count(*) FROM commander_evaluations")).scalar() == before
    assert not db.new and not db.dirty
    if case.get("partners"):
        assert composition.commanders == ["Synthetic Commander", "Synthetic Partner"]
        assert ("Sunder", "main", 1) in composition.played
    if case.get("cache"):
        assert report["dimensions"]["combo_evidence"] == state
        assert report["mechanical_findings"] and not prepared["result"].complete
    if case["name"] == "three-card-engine":
        assert report["combo_findings"]["multi_card"]
    output = os.getenv("COMMANDER_SYNTHETIC_REPORT")
    if output:
        with open(output, "a") as handle:
            handle.write(
                json.dumps(
                    {
                        "scenario": case["name"],
                        "expected_floor": case["expected_floor"],
                        "observed": report,
                    },
                    default=str,
                )
                + "\n"
            )
