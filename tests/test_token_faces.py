"""Both faces describe one physical stock, including deck links and playtester art."""

import json
import os
import re
from pathlib import Path

from app.deck_service import create_deck
from app.models import User
from app.token_service import (
    add_deck_token_requirement,
    create_token,
    deck_token_status,
    list_tokens,
    resolve_token_inventory_id_by_name,
    update_token,
)


def test_search_finds_back_face_without_counting_same_named_faces_twice(client, db, user):
    pair = create_token(db, user_id=user.id, name="Fractal", back_name="Pest", quantity=3)
    same = create_token(db, user_id=user.id, name="Pest", back_name="Pest", quantity=2)
    other = User(username="token-other@example.test", password_hash="unused")
    db.add(other)
    db.commit()
    create_token(db, user_id=other.id, name="Private", back_name="Pest", quantity=50)
    assert pair.is_double_sided
    assert {t.id for t in list_tokens(db, user.id, name_filter="pEsT")} == {pair.id, same.id}
    assert resolve_token_inventory_id_by_name(db, user.id, "pest") is None
    html = client.get("/tokens?name=pEsT").text
    assert "Fractal" in html and "Private" not in html
    assert "Physical qty" in html
    assert "Either face" in html
    if directory := os.environ.get("AUDIT_BROWSER_FIXTURES"):
        Path(directory, "token-faces.html").write_text(html)
    assert not list_tokens(db, user.id, name_filter="%")
    update_token(db, token_id=pair.id, user_id=user.id, back_name="Clue")
    assert resolve_token_inventory_id_by_name(db, user.id, "Clue") == pair.id


def test_deck_counts_either_face_and_warns_about_shared_physical_stock(client, db, user):
    deck = create_deck(db, user.id, "Both faces")
    pair = create_token(db, user_id=user.id, name="Food", back_name="Treasure", quantity=3)
    create_token(db, user_id=user.id, name="Treasure", quantity=2)
    add_deck_token_requirement(
        db, deck_id=deck.id, token_name="Food", quantity_needed=3, token_inventory_id=pair.id
    )
    add_deck_token_requirement(db, deck_id=deck.id, token_name="Treasure", quantity_needed=4)
    status = {r["token_name"]: r for r in deck_token_status(db, deck.id, user.id)}
    assert status["Treasure"]["owned"] == 5
    assert status["Food"]["owned"] == 3
    assert status["Food"]["shared_with"] == ["Treasure"]
    assert status["Treasure"]["shared_with"] == ["Food"]
    response = client.get(f"/decks/{deck.id}")
    assert response.status_code == 200
    assert "Shares physical cards with Treasure" in response.text
    assert '<option value="Treasure">' in response.text
    if directory := os.environ.get("AUDIT_BROWSER_FIXTURES"):
        Path(directory, "token-deck.html").write_text(response.text)


def test_auto_track_links_back_face_and_goldfish_uses_back_image(client, db, user):
    deck = create_deck(db, user.id, "Back face art")
    pair = create_token(
        db,
        user_id=user.id,
        name="Fractal",
        back_name="Pest",
        quantity=2,
        image_url="https://example.test/front.jpg",
        back_image_url="https://example.test/back.jpg",
        scryfall_id="front-id",
        type_line="Token Creature — Fractal",
        back_set_code="tsos",
        back_collector_number="8",
    )
    response = client.post(
        f"/decks/{deck.id}/tokens/auto-add", data={"token_name": "Pest"}, follow_redirects=False
    )
    assert response.status_code == 303
    status = deck_token_status(db, deck.id, user.id)
    assert len(status) == 1 and status[0]["linked_token_id"] == pair.id
    html = client.get(f"/decks/{deck.id}/goldfish").text
    payload = json.loads(
        re.search(r'<script id="gf-deck-data" type="application/json">(.*?)</script>', html, re.S)[
            1
        ]
    )
    pest = next(t for t in payload["tokens"] if t["token_name"] == "Pest")
    assert pest["image_url"] == "https://example.test/back.jpg"
    assert pest["scryfall_id"] is None
    assert pest["type_line"] != "Token Creature — Fractal"
    assert pest["collector_number"] == "8"


def test_same_named_faces_count_once_and_foreign_links_are_rejected(client, db, user):
    deck = create_deck(db, user.id, "Physical stock")
    create_token(db, user_id=user.id, name="Pest", back_name="Pest", quantity=3)
    add_deck_token_requirement(db, deck_id=deck.id, token_name="Pest", quantity_needed=4)
    status = deck_token_status(db, deck.id, user.id)
    assert status[0]["owned"] == 3 and status[0]["deficit"] == 1
    other = User(username="token-private@example.test", password_hash="unused")
    db.add(other)
    db.commit()
    private = create_token(db, user_id=other.id, name="Private", back_name="Secret", quantity=10)
    response = client.post(
        f"/decks/{deck.id}/tokens/add",
        data={"token_name": "Secret", "token_inventory_id": private.id},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert len(deck_token_status(db, deck.id, user.id)) == 1
