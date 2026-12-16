"""Activation, private summaries and reversible legacy compatibility."""

import json
import os
from pathlib import Path

import pytest
from sqlalchemy import event, func, select

from app.brackets import presentation
from app.brackets.intent import save_intent
from app.brackets.shadow import prepare_evaluation, shadow_evaluate
from app.deck_service import list_decks
from app.legacy_tables import commander_evaluations
from tests.test_list_decks_golden import _card, _deck, _row


@pytest.mark.parametrize(
    "active,shadow,expected",
    [
        ("false", "false", False),
        ("false", "true", True),
        ("true", "false", True),
        ("true", "true", True),
    ],
)
def test_operating_modes(monkeypatch, active, shadow, expected):
    monkeypatch.setenv("COMMANDER_V5_ACTIVE", active)
    monkeypatch.setenv("COMMANDER_V5_SHADOW", shadow)
    assert presentation.shadow_enabled() is expected
    assert presentation.tier_options()[1][1] == (
        "2 · Battlecruiser" if active == "true" else "2 · Core"
    )


def test_activation_default_and_invalid(monkeypatch):
    monkeypatch.delenv("COMMANDER_V5_ACTIVE", raising=False)
    assert not presentation.active()
    monkeypatch.setenv("COMMANDER_V5_ACTIVE", "yes")
    with pytest.raises(ValueError, match="true or false"):
        presentation.active()


def make_deck(db, user):
    deck = _deck(db, user.id, "Integration")
    deck.declared_bracket = 3
    _row(db, user.id, _card(db, "Armageddon"), deck.storage_location_id)
    db.flush()
    return deck


def test_modes_preserve_data_and_render(client, db, user, monkeypatch):
    deck = make_deck(db, user)
    prepared = prepare_evaluation(db, deck.id, user.id)
    save_intent(
        db,
        deck.id,
        user.id,
        prepared["composition"],
        combo=None,
        extra_turns=None,
        land_denial=False,
    )
    shadow_evaluate(db, deck.id, user.id)
    db.commit()
    before = db.scalar(select(func.count()).select_from(commander_evaluations))
    monkeypatch.setenv("COMMANDER_V5_ACTIVE", "true")
    active_page = client.get(f"/decks/{deck.id}/bracket")
    assert active_page.status_code == 200
    assert "Commander bracket assessment" in active_page.text
    assert "5 · Unlimited" in active_page.text
    assert "Your land-denial answer conflicts" in active_page.text
    assert ">VERIFIED<" not in active_page.text
    assert "2 · Core" not in active_page.text
    for url in ("/decks", f"/decks/{deck.id}"):
        response = client.get(url)
        assert response.status_code == 200
        assert 'data-commander-version="v5"' in response.text
        assert "minimum 5 · Unlimited" in response.text
        assert "Known declaration conflict" in response.text
        if url == "/decks":
            active_list = response.text
    assert (
        client.post(
            f"/decks/{deck.id}/bracket/refresh", data={"csrf_token": "x"}, follow_redirects=False
        ).status_code
        == 303
    )
    assert db.scalar(select(func.count()).select_from(commander_evaluations)) == before
    monkeypatch.setenv("COMMANDER_V5_ACTIVE", "false")
    monkeypatch.setenv("COMMANDER_V5_SHADOW", "false")
    legacy = client.get(f"/decks/{deck.id}/bracket")
    assert "2 · Core" in legacy.text
    assert "Commander bracket assessment" not in legacy.text
    assert deck.declared_bracket == 3
    assert prepare_evaluation(db, deck.id, user.id)["intent"]["land_denial"] is False
    assert db.scalar(select(func.count()).select_from(commander_evaluations)) == before
    directory = os.getenv("AUDIT_BROWSER_FIXTURES")
    if directory:
        Path(directory, "commander-active.html").write_text(active_page.text)
        Path(directory, "commander-active-list.html").write_text(active_list)
        Path(directory, "commander-legacy.html").write_text(legacy.text)


def test_batched_summaries_are_private_and_invalidate(db, user, monkeypatch):
    deck = make_deck(db, user)
    shadow_evaluate(db, deck.id, user.id)
    db.flush()
    monkeypatch.setenv("COMMANDER_V5_ACTIVE", "true")
    view = list_decks(db, user.id)[0].commander_presentation
    assert view["floor"] == 5 and view["violation"]
    assert view["state"] == "missing" and not view["complete"]
    assert presentation.summary_maps(db, user.id + 1000, [deck.id]) == ({}, {})
    deck.declared_bracket = 5
    assert not list_decks(db, user.id)[0].commander_presentation["violation"]
    composition = prepare_evaluation(db, deck.id, user.id)["composition"]
    save_intent(db, deck.id, user.id, composition, combo=True, extra_turns=None, land_denial=None)
    assert list_decks(db, user.id)[0].commander_presentation["state"] == "outdated"
    shadow_evaluate(db, deck.id, user.id)
    _row(db, user.id, _card(db, "New card"), deck.storage_location_id)
    assert list_decks(db, user.id)[0].commander_presentation["floor"] is None


def test_active_list_query_count_is_constant(db, user, monkeypatch):
    monkeypatch.setenv("COMMANDER_V5_ACTIVE", "true")
    deck = make_deck(db, user)
    shadow_evaluate(db, deck.id, user.id)

    def queries():
        captured = []

        def listener(*args):
            captured.append(args[2])

        event.listen(db.bind, "before_cursor_execute", listener)
        try:
            list_decks(db, user.id)
        finally:
            event.remove(db.bind, "before_cursor_execute", listener)
        return len(captured)

    one = queries()
    for i in range(12):
        _deck(db, user.id, f"Other {i}")
    assert queries() == one


def test_snapshot_rules_and_malformed_payload_invalidation(db, user, monkeypatch):
    deck = make_deck(db, user)
    shadow_evaluate(db, deck.id, user.id)
    monkeypatch.setenv("COMMANDER_V5_ACTIVE", "true")
    monkeypatch.setattr(presentation, "rules_identity", lambda: "new reviewed rules")
    assert list_decks(db, user.id)[0].commander_presentation["state"] == "outdated"
    db.execute(commander_evaluations.update().values(payload=json.dumps({})))
    assert list_decks(db, user.id)[0].commander_presentation["state"] == "outdated"


def test_retention_atomic_and_owner_scoped(db, user):
    from app.brackets.evaluator import evaluate
    from app.brackets.repository import append_evaluation

    deck = make_deck(db, user)
    other = _deck(db, user.id, "Other history")
    append_evaluation(db, other.id, user.id, "other", evaluate([]))
    ids = [append_evaluation(db, deck.id, user.id, str(i), evaluate([])) for i in range(102)]
    db.commit()
    query = select(commander_evaluations.c.id).where(commander_evaluations.c.deck_id == deck.id)
    assert sorted(db.scalars(query)) == ids[-100:]
    append_evaluation(db, deck.id, user.id, "rollback", evaluate([]))
    db.rollback()
    assert sorted(db.scalars(query)) == ids[-100:]
    assert db.scalar(select(func.count()).select_from(commander_evaluations)) == 101


def test_reviewed_legality_replacement(monkeypatch):
    from app.brackets import legality

    monkeypatch.setattr(
        legality,
        "load_ruleset",
        lambda: {"unbanned": ["Griselbrand"], "legality_overrides": {"Griselbrand": "banned"}},
    )
    assert legality.commander_legality_override("Griselbrand", "commander") == "banned"
    assert legality.commander_legality_override("Griselbrand", "modern") is None
    monkeypatch.setattr(
        legality, "load_ruleset", lambda: {"unbanned": ["Griselbrand"], "legality_overrides": {}}
    )
    assert legality.commander_legality_override("Griselbrand", "commander") is None


def test_public_and_api_contracts_unchanged(client, db, user, monkeypatch):
    from app.deck_service import generate_deck_share_token
    from app.routes.api import hash_api_token

    deck = make_deck(db, user)
    shadow_evaluate(db, deck.id, user.id)
    token = "integration-test-token-only"
    user.api_token_hash = hash_api_token(token)
    share = generate_deck_share_token(db, deck.id, user.id)
    db.commit()
    headers = {"Authorization": f"Bearer {token}"}
    paths = ["/api/v1/decks", f"/api/v1/decks/{deck.id}"]
    before = [client.get(path, headers=headers).json() for path in paths]
    monkeypatch.setenv("COMMANDER_V5_ACTIVE", "true")
    for path, expected in zip(paths, before, strict=True):
        response = client.get(path, headers=headers)
        assert response.status_code == 200 and response.json() == expected
        assert "commander_presentation" not in response.text
        assert "owner_intent" not in response.text
    response = client.get(f"/d/{share}")
    assert response.status_code == 200
    assert 'data-commander-version="v5"' not in response.text
    assert "Owner-confirmed intent" not in response.text
    assert "Supported restriction" not in response.text


@pytest.mark.parametrize(
    "path", ["", "/bracket", "/bracket/refresh", "/bracket/preview", "/declare-bracket"]
)
def test_active_cross_user_routes(client, db, user, monkeypatch, path):
    from app.models import User

    other = User(username="other-integration@example.test", password_hash="x")
    db.add(other)
    db.flush()
    deck = make_deck(db, other)
    db.commit()
    monkeypatch.setenv("COMMANDER_V5_ACTIVE", "true")
    url = f"/decks/{deck.id}" + path
    response = (
        client.get(url)
        if path in {"", "/bracket"}
        else client.post(url, data={"composition": "private", "csrf_token": "x"})
    )
    if path == "":
        # Existing detail contract is a generic 200 missing-deck page for both
        # absent and unauthorized IDs; preserve it without exposing evidence.
        assert response.status_code == 200
        assert "Deck not found" in response.text
        assert "Armageddon" not in response.text
        assert 'data-commander-version="v5"' not in response.text
    else:
        assert response.status_code == 404


def test_oracle_refresh_and_malformed_snapshot_recovery(db, user, monkeypatch):
    deck = make_deck(db, user)
    first = shadow_evaluate(db, deck.id, user.id)
    db.execute(
        commander_evaluations.update()
        .where(commander_evaluations.c.id == first["id"])
        .values(payload="malformed")
    )
    repaired = shadow_evaluate(db, deck.id, user.id)
    assert repaired["id"] > first["id"]
    monkeypatch.setenv("COMMANDER_V5_ACTIVE", "true")
    assert list_decks(db, user.id)[0].commander_presentation["floor"] == 5
    from app.models import Card

    card = db.scalar(select(Card).where(Card.name == "Armageddon"))
    card.oracle_text = "Updated Oracle evidence"
    db.flush()
    assert list_decks(db, user.id)[0].commander_presentation["state"] == "outdated"


def test_expired_evidence_preserves_known_restrictions(db, user, monkeypatch):
    from datetime import timedelta

    from app.deck_composition import resolve_deck_composition
    from app.models import DeckCombo
    from app.timeutil import utc_now

    deck = make_deck(db, user)
    cache = DeckCombo(
        deck_id=deck.id,
        fingerprint=resolve_deck_composition(db, deck, user.id).fingerprint,
        payload='{"included": []}',
        computed_at=utc_now(),
    )
    db.add(cache)
    db.flush()
    shadow_evaluate(db, deck.id, user.id)
    cache.computed_at = utc_now() - timedelta(days=8)
    db.flush()
    monkeypatch.setenv("COMMANDER_V5_ACTIVE", "true")
    view = list_decks(db, user.id)[0].commander_presentation
    assert view["state"] == "expired" and view["floor"] == 5 and view["violation"]
    assert not view["complete"] and len(view["dimensions"]) == 6
