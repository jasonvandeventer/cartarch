"""The opt-in preview is owner-scoped, read-only on GET, and preserves declarations."""

from sqlalchemy import func, select

from app.brackets.shadow import prepare_evaluation
from app.legacy_tables import commander_evaluations
from app.models import Deck, StorageLocation


def test_preview_controls(client, db, user, monkeypatch):
    loc = StorageLocation(user_id=user.id, name="preview", type="deck", mode="managed")
    db.add(loc)
    db.flush()
    deck = Deck(user_id=user.id, name="Preview", storage_location_id=loc.id, declared_bracket=3)
    db.add(deck)
    db.commit()
    url = f"/decks/{deck.id}/bracket"
    assert "December 2026 bracket preview" not in client.get(url).text
    monkeypatch.setenv("COMMANDER_V5_SHADOW", "true")
    response = client.get(url)
    assert response.status_code == 200
    assert "December 2026 bracket preview" in response.text
    assert db.scalar(select(func.count()).select_from(commander_evaluations)) == 0
    composition = prepare_evaluation(db, deck.id, user.id)["composition"]
    data = {
        "composition": composition,
        "combo": "yes",
        "extra_turns": "no",
        "land_denial": "no",
        "csrf_token": "x",
    }
    assert client.post(url + "/preview", data=data, follow_redirects=False).status_code == 303
    db.expire_all()
    assert db.get(Deck, deck.id).declared_bracket == 3
    assert "Supported restriction floor: Bracket 4" in client.get(url).text
    data["composition"] = "stale"
    assert client.post(url + "/preview", data=data).status_code == 409
