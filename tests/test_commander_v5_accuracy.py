"""Reviewed context does not infer intent, erase prerequisites or rewrite history."""

from types import SimpleNamespace

import pytest
from sqlalchemy import text

from app.bracket_v2_service import derive_combo_role, load_persisted_estimate, persist_estimate
from app.brackets.comparison import compare_deck
from app.brackets.evidence import (
    classify_combos,
    combo_outcomes,
    interaction_details,
    load_evidence,
    reviewed_interactions,
    unsupported_cards,
)
from app.spellbook import _parse_combo, valid_combo_payload
from tests.test_combo_refresh import _deck, _user


def reviewed_rows(names):
    corpus = {c["name"]: c for c in load_evidence()["cards"]}
    return [SimpleNamespace(quantity=1, card=SimpleNamespace(**corpus[n])) for n in names]


@pytest.mark.parametrize(
    "outcome,group",
    [
        ("Near-infinite creature tokens", "finite"),
        ("Near-infinite creature ETB", "finite"),
        ("Infinite draw triggers", "infinite"),
        ("Infinite death triggers", "infinite"),
        ("Infinite creature ETB", "infinite"),
        ("Infinite creature tokens", "infinite"),
        ("Near-infinite unknown effect", "unknown"),
        ("Infinite unknown effect", "unknown"),
    ],
)
def test_reviewed_outcomes_are_exact_not_keyword_inferences(outcome, group):
    payload = {"included": [{"card_names": ["A", "B"], "results": [outcome]}]}
    groups = combo_outcomes(payload, {"a", "b"})
    assert groups[group] == ["A + B"]
    _, candidates, _ = classify_combos(payload, {"a", "b"})
    assert bool(candidates) == (group == "infinite")


def test_four_card_engine_requires_every_piece_and_reviewed_oracle():
    names = ["Uugguu, the Omniplasm", "Graveshifter", "Ashnod's Altar", "Pitiless Plunderer"]
    rows = reviewed_rows(names)
    chains = reviewed_interactions(rows)["chains"]
    assert len(chains) == 1 and len(chains[0]["cards"]) == 4
    assert "nontoken" in chains[0]["prerequisites"]
    assert "3B" in chains[0]["explanation"]
    for index in range(4):
        assert not reviewed_interactions(rows[:index] + rows[index + 1 :])["chains"]
    rows[0].card.oracle_text = "Changed text"
    assert not reviewed_interactions(rows)["chains"]


def test_context_review_never_grants_universal_card_coverage():
    rows = reviewed_rows(
        [
            "Uugguu, the Omniplasm",
            "Cauldron of Souls",
            "Cauldron of Essence",
            "Dina, Essence Brewer",
        ]
    )
    assert len(reviewed_interactions(rows)["cards"]) == 4
    assert len(unsupported_cards(rows)) == 4
    notes = " ".join(c["note"] for c in reviewed_interactions(rows)["cards"])
    for prerequisite in ("nontoken", "-1/-1", "sorcery-speed", "once each turn"):
        assert prerequisite in notes


def test_finite_amplification_requires_additional_token_event():
    chain = reviewed_interactions(reviewed_rows(["Doubling Season", "Replication Technique"]))[
        "chains"
    ][0]
    assert chain["classification"] == "finite amplification"
    assert "another way to create a creature token" in chain["prerequisites"]
    assert "2,048" in chain["explanation"]
    # Independent resource arithmetic: original + first two + next eight.
    first_copies = 2**1
    second_copies = 2 ** (1 + first_copies)
    assert 2 ** (1 + first_copies + second_copies) == 2048


def test_zero_quantity_piece_does_not_establish_reviewed_engine():
    rows = reviewed_rows(
        ["Uugguu, the Omniplasm", "Graveshifter", "Ashnod's Altar", "Pitiless Plunderer"]
    )
    rows[-1].quantity = 0
    assert not reviewed_interactions(rows)["chains"]


def raw_variant():
    return {
        "id": "1-2",
        "uses": [
            {"card": {"name": "A"}, "zoneLocations": ["H"], "mustBeCommander": False},
            {
                "card": {"name": "B"},
                "zoneLocations": ["B"],
                "battlefieldCardState": "Untapped",
                "mustBeCommander": True,
            },
        ],
        "produces": [{"feature": {"name": "Win the game"}}],
        "easyPrerequisites": "Both cards owned",
        "notablePrerequisites": "Three Foods required",
        "manaNeeded": "{3}{B}",
    }


def test_spellbook_preserves_notable_setup_states_and_resources():
    combo = _parse_combo(raw_variant(), {"A", "B"})
    payload = {"included": [combo]}
    assert valid_combo_payload(payload, {"A": 1, "B": 1})
    detail = interaction_details(payload)[0]
    assert detail["notable_prerequisites"] == "Three Foods required"
    assert detail["card_states"][1]["battlefield"] == "Untapped"
    assert detail["card_states"][1]["commander"] is True
    assert detail["mana_needed"] == "{3}{B}"


@pytest.mark.parametrize(
    "field,value", [("notable_prerequisites", []), ("card_states", {}), ("card_states", [{}])]
)
def test_malformed_new_prerequisites_are_not_evidence(field, value):
    combo = _parse_combo(raw_variant(), {"A", "B"})
    combo[field] = value
    assert not valid_combo_payload({"included": [combo]})


def test_older_cache_does_not_imply_absent_prerequisites():
    payload = {"included": [{"card_names": ["A", "B"], "results": ["Win the game"]}]}
    assert valid_combo_payload(payload)
    detail = interaction_details(payload)[0]
    assert detail["notable_prerequisites"] is None and detail["card_states"] is None


@pytest.mark.parametrize(
    "count,tutors,commanders", [(1, 0, set()), (1, 2, set()), (3, 0, set()), (1, 4, {"A"})]
)
def test_legacy_density_wording_does_not_assert_owner_intent(count, tutors, commanders):
    _, findings = derive_combo_role(
        {"included": [{"card_names": ["A", "B"]}] * count}, tutors, commanders
    )
    assert "do not establish" in findings[0].message
    assert "combo is the primary win condition" not in findings[0].message
    assert "appears incidental" not in findings[0].message


def test_comparison_separates_estimate_floor_declaration_and_origin_without_writes(db):
    from app.bracket_v2_service import BracketEstimate

    user = _user(db)
    deck = _deck(db, user.id)
    deck.declared_bracket = 4
    persist_estimate(
        db,
        deck.id,
        BracketEstimate(mechanics_bracket=1, final_bracket=1, findings=[], floor_bracket=3),
    )
    before = list(db.execute(text("SELECT * FROM deck_bracket_estimates")).mappings())
    report = compare_deck(db, deck.id, user.id, assessment_provenance="reconstructed_development")
    values = report["assessment_comparison"]
    assert values["saved_legacy_blended_estimate"] == 1
    assert values["legacy_mechanical_minimum"] == values["legacy_current_display"] == 3
    assert values["current_owner_declaration"] == 4
    assert values["legacy_provenance"] == "reconstructed_development"
    assert report["previous_assessment"] == load_persisted_estimate(db, deck.id)
    assert list(db.execute(text("SELECT * FROM deck_bracket_estimates")).mappings()) == before
    assert deck.declared_bracket == 4
    assert "differs from its mechanical minimum" in " ".join(report["explanation"])


def test_historical_legacy_message_is_preserved_with_safe_display_context(db):
    from app.bracket_v2_service import BracketEstimate, Finding

    user = _user(db)
    deck = _deck(db, user.id)
    old = "combo is the primary win condition."
    finding = Finding(
        finding_type="combo_primary_detected", finding_value="14", severity="critical", message=old
    )
    persist_estimate(
        db, deck.id, BracketEstimate(mechanics_bracket=4, final_bracket=4, findings=[finding])
    )
    saved = load_persisted_estimate(db, deck.id)["findings"][0]
    assert saved["message"] == old
    assert "do not establish" in saved["display_message"]
    assert db.execute(text("SELECT message FROM deck_bracket_findings")).scalar_one() == old
