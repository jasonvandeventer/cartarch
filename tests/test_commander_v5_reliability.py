"""DEV-010.2: canonical inputs, cache retries, fairness and read-only comparisons."""

import json
from types import SimpleNamespace

import pytest
from sqlalchemy import func, select

from app import combo_refresh_service as crs
from app import spellbook
from app.brackets.comparison import compare_deck
from app.brackets.evidence import combo_outcomes, reviewed_evidence
from app.brackets.shadow import prepare_evaluation
from app.deck_composition import resolve_deck_composition
from app.deck_service import create_variant_group, share_card_to_deck
from app.legacy_tables import commander_evaluations
from app.models import DeckCombo, DeckCommander
from scripts.compare_commander_v5 import validate_database_url
from tests.test_combo_refresh import _add_card, _deck, _patch_fetch, _user


@pytest.fixture(autouse=True)
def reset_caches(monkeypatch):
    monkeypatch.setattr(crs, "_REFRESH_CURSOR", 0)
    monkeypatch.setattr(spellbook, "_CACHE", {})
    monkeypatch.setattr(spellbook, "_RETRY_AT", {})
    monkeypatch.setattr(spellbook, "_RATE_LIMIT_UNTIL", 0)


def test_anchor_partners_quantities_request_and_cache(db, monkeypatch):
    user = _user(db)
    deck = _deck(db, user.id)
    a = _add_card(db, user.id, deck, "Partner A")
    b = _add_card(db, user.id, deck, "Partner B")
    land = _add_card(db, user.id, deck, "Plains")
    land.quantity = 10
    for row in (a, b):
        db.add(DeckCommander(deck_id=deck.id, card_id=row.card_id))
    db.flush()
    calls = []
    _patch_fetch(monkeypatch, {"included": []}, calls)
    canonical = resolve_deck_composition(db, deck, user.id)
    assert canonical.commanders == ["Partner A", "Partner B"]
    assert crs.refresh_stale_deck_combos(db) == 1
    assert calls == [(["Plains"] * 10, ["Partner A", "Partner B"])]
    assert crs.deck_combo_status(db, deck.id)["state"] == "fresh"
    assert prepare_evaluation(db, deck.id, user.id)["composition"] == canonical.fingerprint
    a.role = "commander"
    assert crs.deck_combo_status(db, deck.id)["state"] == "stale"
    assert resolve_deck_composition(db, deck, user.id).commanders == ["Partner A"]
    assert crs.refresh_stale_deck_combos(db) == 1
    land.quantity = 11
    assert crs.deck_combo_status(db, deck.id)["state"] == "stale"
    row = db.query(DeckCombo).filter_by(deck_id=deck.id).one()
    row.fingerprint = "pre-v3-fingerprint"
    assert crs.deck_combo_status(db, deck.id)["state"] == "stale"


def test_shared_source_role_does_not_become_target_commander(db):
    user = _user(db)
    group = create_variant_group(db, user.id, "Variants")
    source, target = _deck(db, user.id), _deck(db, user.id)
    source.variant_group_id = target.variant_group_id = group.id
    shared = _add_card(db, user.id, source, "Source commander", role="commander")
    target_cmd = _add_card(db, user.id, target, "Target commander")
    db.add(DeckCommander(deck_id=target.id, card_id=target_cmd.card_id))
    db.flush()
    before = resolve_deck_composition(db, target, user.id).fingerprint
    share_card_to_deck(db, user.id, inventory_row_id=shared.id, target_deck_id=target.id)
    composition = resolve_deck_composition(db, target, user.id)
    assert composition.fingerprint != before
    assert ("Source commander", "main", 1) in composition.played
    assert composition.commanders == ["Target commander"]
    duplicate = _add_card(db, user.id, target, "Source commander")
    assert ("Source commander", "main", 2) in resolve_deck_composition(db, target, user.id).played
    db.delete(duplicate)
    db.flush()
    assert resolve_deck_composition(db, target, user.id).fingerprint == composition.fingerprint
    shared.quantity = 2
    assert resolve_deck_composition(db, target, user.id).fingerprint != composition.fingerprint
    target.contents_tracked = False
    assert not resolve_deck_composition(db, target, user.id).rows
    with pytest.raises(LookupError):
        resolve_deck_composition(db, target, user.id + 1)


def test_missing_anchor_is_not_invented_as_played(db):
    user = _user(db)
    source, target = _deck(db, user.id), _deck(db, user.id)
    commander = _add_card(db, user.id, source, "Missing commander")
    db.add(DeckCommander(deck_id=target.id, card_id=commander.card_id))
    db.flush()
    composition = resolve_deck_composition(db, target, user.id)
    assert composition.commanders == ["Missing commander"] and composition.played == []
    assert not prepare_evaluation(db, target.id, user.id)["contents_complete"]


@pytest.mark.parametrize(
    "raw",
    [
        "{",
        "null",
        "{}",
        '{"included": [null]}',
        '{"included": [{"card_names": ["A"], "results": "bad"}]}',
        '{"included": [{"card_names": ["Absent"], "results": []}]}',
        '{"included": [{"card_names": ["A"], "results": [], "card_quantities": null}]}',
        '{"included": [{"card_names": ["A"], "results": [], "requires_templates": "false"}]}',
    ],
)
def test_malformed_matching_fingerprint_retries_and_preserves_on_failure(db, monkeypatch, raw):
    user = _user(db)
    deck = _deck(db, user.id)
    _add_card(db, user.id, deck, "A")
    row = DeckCombo(
        deck_id=deck.id,
        fingerprint=resolve_deck_composition(db, deck, user.id).fingerprint,
        payload=raw,
    )
    db.add(row)
    db.commit()
    original_time = row.computed_at
    assert crs.deck_combo_status(db, deck.id)["state"] == "malformed"
    _patch_fetch(monkeypatch, None)
    assert crs.refresh_stale_deck_combos(db) == 0
    assert row.payload == raw and row.computed_at == original_time
    _patch_fetch(monkeypatch, {"included": []})
    assert crs.refresh_stale_deck_combos(db) == 1
    assert crs.deck_combo_status(db, deck.id)["state"] == "fresh"
    assert crs.refresh_stale_deck_combos(db) == 0


def test_failures_rotate_and_use_bounded_attempts(db, monkeypatch):
    user = _user(db)
    decks = [_deck(db, user.id) for _ in range(3)]
    for i, deck in enumerate(decks):
        _add_card(db, user.id, deck, str(i))
    db.commit()
    calls = []

    def fetch(main, commanders):
        calls.append(main)
        if main == ["0"]:
            raise RuntimeError("upstream failure")
        return {"included": []}

    monkeypatch.setattr(spellbook, "fetch_deck_combos", fetch)
    assert crs.refresh_stale_deck_combos(db, limit=1) == 0
    assert crs.refresh_stale_deck_combos(db, limit=1) == 1
    assert crs.refresh_stale_deck_combos(db, limit=1) == 1
    assert calls == [["0"], ["1"], ["2"]]
    _patch_fetch(monkeypatch, {"included": []})
    assert crs.refresh_stale_deck_combos(db, limit=1) == 1
    assert db.query(DeckCombo).count() == 3


def test_upstream_failure_preserves_useful_stale_evidence(db, monkeypatch):
    user = _user(db)
    deck = _deck(db, user.id)
    _add_card(db, user.id, deck, "A")
    _patch_fetch(monkeypatch, {"included": []})
    crs.refresh_stale_deck_combos(db)
    row = db.query(DeckCombo).one()
    before = (row.payload, row.fingerprint, row.computed_at)
    _add_card(db, user.id, deck, "B")
    _patch_fetch(monkeypatch, None)
    crs.refresh_stale_deck_combos(db)
    assert (row.payload, row.fingerprint, row.computed_at) == before
    assert crs.deck_combo_status(db, deck.id)["state"] == "stale"


@pytest.mark.parametrize(
    "response",
    [
        None,
        [],
        {},
        {"results": {}},
        {"results": {"included": None}},
        {"results": {"included": [{}]}},
        {"next": "https://example.invalid/next", "results": {"included": []}},
    ],
)
def test_upstream_malformed_response_is_not_empty_evidence(monkeypatch, response):
    monkeypatch.setattr(
        spellbook.requests,
        "post",
        lambda *a, **k: _response(response),
    )
    assert spellbook.fetch_deck_combos(["A"], []) is None
    assert not spellbook._CACHE


def test_upstream_empty_and_quantity_contract(monkeypatch):
    sent = []

    def post(url, **kwargs):
        sent.append(kwargs["json"])
        return _response({"count": 0, "next": None, "results": {"included": []}})

    monkeypatch.setattr(spellbook.requests, "post", post)
    assert spellbook.fetch_deck_combos(["A", "A"], ["B"]) == {"included": []}
    assert sent[0] == {
        "main": [{"card": "A", "quantity": 2}],
        "commanders": [{"card": "B", "quantity": 1}],
    }
    spellbook.fetch_deck_combos(["A"], ["B"])
    assert len(sent) == 2


@pytest.mark.parametrize(
    "outcome,kind",
    [
        ("Infinite colorless mana", "infinite"),
        ("Win the game", "winning"),
        ("Near-infinite damage", "finite"),
        ("Win the game during your next turn", "conditional"),
        ("Unreviewed outcome", "unknown"),
        ("Draw the game", "unknown"),
    ],
)
def test_reviewed_outcomes_and_more_than_two_physical_cards(outcome, kind):
    combo = {"card_names": ["A", "B"], "results": [outcome]}
    assert combo_outcomes({"included": [combo]}, {"a", "b"})[kind] == ["A + B"]
    combo["card_quantities"] = {"A": 2, "B": 1}
    groups = combo_outcomes({"included": [combo]}, {"a", "b"})
    assert groups["conditional"] == ["A + B"] and not groups["infinite"]


def test_reviewed_card_categories():
    rows = [
        SimpleNamespace(card=SimpleNamespace(name=name))
        for name in (
            "Sunder",
            "Catastrophe",
            "Winter Orb",
            "Savor the Moment",
            "Ral Zarek",
            "Regrowth",
        )
    ]
    evidence = reviewed_evidence(rows)
    assert evidence["confirmed_denial"] == ["Sunder"]
    assert set(evidence["contextual_denial"]) == {"Catastrophe", "Winter Orb"}
    assert evidence["flat_turn"] == ["Savor the Moment"]
    assert evidence["conditional_turn"] == ["Ral Zarek"]
    assert evidence["recursion"] == ["Regrowth"]


def test_partial_declaration_conflict_and_read_only_comparison(db):
    user = _user(db)
    deck = _deck(db, user.id)
    deck.declared_bracket = 2
    _add_card(db, user.id, deck, "Ancient Tomb")
    db.commit()
    before = db.scalar(select(func.count()).select_from(commander_evaluations))
    report = compare_deck(db, deck.id, user.id)
    assert report["previous_assessment"] is None
    assert report["new_minimum"] == 4
    assert report["dimensions"]["declared_bracket"] == "known conflict"
    assert report["dimensions"]["interaction_coverage"] == "partial"
    assert report["evidence_limitations"]
    assert "Ancient Tomb" in report["game_changers"]["added"]
    assert db.scalar(select(func.count()).select_from(commander_evaluations)) == before
    assert not db.new and not db.dirty
    with pytest.raises(LookupError):
        compare_deck(db, deck.id, user.id + 1)


@pytest.mark.parametrize(
    "url",
    [
        "sqlite:///prod.db",
        "postgresql://localhost:55432/cartarch_test",
        "postgresql://127.0.0.1:5432/cartarch_test",
        "postgresql://127.0.0.1:55432/cartarch",
        "postgresql://127.0.0.1:55432/cartarch_test?host=elsewhere",
        "secret-invalid",
    ],
)
def test_comparison_rejects_nonisolated_endpoint_without_echoing_url(url):
    with pytest.raises(ValueError, match="Only the isolated") as exc:
        validate_database_url(url)
    assert url not in str(exc.value)


def test_comparison_cli_read_only_on_synthetic_postgres(db):
    import os
    import subprocess
    import sys

    if db.get_bind().dialect.name != "postgresql":
        pytest.skip("PostgreSQL read-only transaction integration")
    user = _user(db)
    deck = _deck(db, user.id)
    _add_card(db, user.id, deck, "Sunder")
    db.commit()
    env = dict(os.environ, DATABASE_URL=db.get_bind().url.render_as_string(hide_password=False))
    result = subprocess.run(
        [
            sys.executable,
            "scripts/compare_commander_v5.py",
            "--user-id",
            str(user.id),
            "--deck-id",
            str(deck.id),
        ],
        env=env,
        text=True,
        capture_output=True,
    )
    assert result.returncode == 0, "Local read-only comparison command failed"
    report = json.loads(result.stdout)[0]
    assert report["new_minimum"] == 5
    assert db.scalar(select(func.count()).select_from(commander_evaluations)) == 0


def test_recursion_stays_contextual_with_negative_owner_answer(db):
    from app.brackets.intent import save_intent

    user = _user(db)
    deck = _deck(db, user.id)
    for name in ("Time Warp", "Eternal Witness"):
        _add_card(db, user.id, deck, name)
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
    prepared = prepare_evaluation(db, deck.id, user.id)
    assert prepared["result"].floor == 2
    assert prepared["reviewed_evidence"]["recursion"] == ["Eternal Witness"]
    assert any("recurrence" in gap for gap in prepared["result"].limitations)


def test_upstream_parser_preserves_physical_card_requirements(monkeypatch):
    variant = {
        "id": "synthetic-physical-requirements",
        "uses": [{"card": {"name": "A"}, "quantity": 2}, {"card": {"name": "B"}, "quantity": 1}],
        "produces": [{"feature": {"name": "Infinite colorless mana"}}],
    }
    monkeypatch.setattr(
        spellbook.requests,
        "post",
        lambda *a, **k: _response({"count": 1, "next": None, "results": {"included": [variant]}}),
    )
    assert spellbook.fetch_deck_combos(["A", "B"], []) is None
    payload = spellbook.fetch_deck_combos(["A", "A", "B"], [])
    assert payload["included"][0]["card_quantities"] == {"A": 2, "B": 1}
    assert combo_outcomes(payload, {"a", "b"})["conditional"] == ["A + B"]


def test_coverage_dimension_does_not_depend_on_missing_cache(db):
    user = _user(db)
    deck = _deck(db, user.id)
    _add_card(db, user.id, deck, "Plains")
    prepared = prepare_evaluation(db, deck.id, user.id)
    assert prepared["dimensions"]["interaction_coverage"] == "bounded reviewed coverage"
    assert prepared["dimensions"]["combo_evidence"] == "missing"
    assert not prepared["result"].complete
    deck.contents_tracked = False
    deck.declared_bracket = 2
    dimensions = prepare_evaluation(db, deck.id, user.id)["dimensions"]
    assert dimensions["mechanical_restrictions"] == "unavailable"
    assert dimensions["declared_bracket"] == "unknown"


def test_zero_quantity_is_not_played_mechanical_evidence(db):
    user = _user(db)
    deck = _deck(db, user.id)
    row = _add_card(db, user.id, deck, "Sunder")
    row.quantity = 0
    composition = resolve_deck_composition(db, deck, user.id)
    assert composition.played == []
    prepared = prepare_evaluation(db, deck.id, user.id)
    assert prepared["result"].floor == 2
    assert not prepared["result"].complete
    assert prepared["confirmed_denial"] == []


def _response(data, status=200, headers=None):
    from io import BytesIO

    body = BytesIO(json.dumps(data).encode())
    return SimpleNamespace(
        status_code=status,
        headers=headers or {},
        raise_for_status=lambda: None,
        raw=SimpleNamespace(read1=lambda size, **k: body.read1(size)),
        close=lambda: None,
    )
