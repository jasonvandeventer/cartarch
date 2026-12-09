"""Ownership lookup is opt-in, group-scoped, and printing independent."""

import os
from pathlib import Path

from app import playgroup_service as svc
from app.models import Card, InventoryRow, Playgroup, PlaygroupMember, User


def seed(db, viewer):
    owners = [
        User(username=f"cards{i}@example.com", password_hash="x", display_name=f"Owner {i}")
        for i in range(3)
    ]
    db.add_all(owners)
    pg = Playgroup(name="Card pod", created_by=viewer.id)
    db.add(pg)
    db.flush()
    memberships = [
        PlaygroupMember(playgroup_id=pg.id, user_id=u.id, share_card_ownership=i == 1)
        for i, u in enumerate([viewer, *owners])
    ]
    db.add_all(memberships)
    for i, (owner, qty, proxy) in enumerate(
        [
            (owners[0], 2, False),
            (owners[0], 3, False),
            (owners[0], 9, True),
            (owners[1], 7, False),
            (viewer, 8, False),
        ]
    ):
        card = Card(
            scryfall_id=f"search-{i}", name="Sol Ring", set_code=f"s{i}", collector_number="1"
        )
        db.add(card)
        db.flush()
        db.add(
            InventoryRow(
                user_id=owner.id,
                card_id=card.id,
                quantity=qty,
                is_proxy=proxy,
                notes="SECRET NOTES",
            )
        )
    db.commit()
    return pg, owners, memberships


def test_search_consent_printings_and_revocation(client, db, user):
    pg, owners, memberships = seed(db, user)
    url = f"/playgroups/{pg.id}"
    result = svc.search_member_cards(db, pg.id, user.id, "sol")
    assert result == {
        "cards": [
            {
                "name": "Sol Ring",
                "owners": [
                    {
                        "label": "Owner 0",
                        "quantity": 5,
                        "price_min": None,
                        "price_max": None,
                        "unpriced_quantity": 5,
                    }
                ],
            }
        ],
        "has_more": False,
    }
    html = client.get(url, params={"card_q": "sol"}).text
    section = html.split('id="card-search"', 1)[1].split("</section>", 1)[0]
    assert "Owner 0 — 5 copies" in section
    assert "Owner 1" not in section and "SECRET NOTES" not in section
    assert 'class="playgroup-card-results"' not in client.get(url).text
    memberships[1].share_card_ownership = False
    db.commit()
    assert "No copies found" in client.get(url, params={"card_q": "sol"}).text
    memberships[1].share_card_ownership = True
    db.commit()
    db.delete(memberships[1])
    db.commit()
    assert svc.search_member_cards(db, pg.id, user.id, "sol")["cards"] == []


def test_preference_is_self_only_and_group_specific(client, db, user):
    pg, owners, memberships = seed(db, user)
    response = client.post(
        f"/playgroups/{pg.id}/card-sharing",
        data={"enabled": "true", "user_id": owners[1].id},
        follow_redirects=False,
    )
    assert response.status_code == 303
    db.expire_all()
    assert memberships[0].share_card_ownership
    assert not memberships[2].share_card_ownership
    client.post(f"/playgroups/{pg.id}/card-sharing", data={})
    db.expire_all()
    assert not memberships[0].share_card_ownership
    other = Playgroup(name="Other pod", created_by=owners[0].id)
    db.add(other)
    db.flush()
    db.add(PlaygroupMember(playgroup_id=other.id, user_id=owners[0].id, share_card_ownership=True))
    db.commit()
    assert svc.search_member_cards(db, other.id, user.id, "Sol") is None
    assert client.get(f"/playgroups/{other.id}", follow_redirects=False).status_code == 303
    assert (
        client.post(
            f"/playgroups/{other.id}/card-sharing", data={"enabled": "true"}, follow_redirects=False
        ).status_code
        == 303
    )
    db.add(PlaygroupMember(playgroup_id=other.id, user_id=user.id))
    db.add(PlaygroupMember(playgroup_id=other.id, user_id=owners[1].id))
    db.commit()
    assert svc.search_member_cards(db, other.id, owners[1].id, "Sol")["cards"][0]["owners"] == [
        {
            "label": "Owner 0",
            "quantity": 5,
            "price_min": None,
            "price_max": None,
            "unpriced_quantity": 5,
        }
    ]


def test_literal_search_and_active_real_positive_copies(db, user):
    pg, owners, memberships = seed(db, user)
    assert svc.search_member_cards(db, pg.id, user.id, "%")["cards"] == []
    assert svc.search_member_cards(db, pg.id, user.id, "  ")["cards"] == []
    owners[0].is_active = False
    db.commit()
    assert svc.search_member_cards(db, pg.id, user.id, "Sol")["cards"] == []
    owners[0].is_active = True
    db.query(InventoryRow).filter(
        InventoryRow.user_id == owners[0].id, InventoryRow.is_proxy.is_(False)
    ).update({"quantity": 0})
    db.commit()
    assert svc.search_member_cards(db, pg.id, user.id, "Sol")["cards"] == []


def test_name_cap_ranks_exact_match_and_reports_truncation(client, db, user):
    pg, owners, memberships = seed(db, user)
    for i in range(51):
        card = Card(
            scryfall_id=f"cap-{i}",
            name=f"A{i:02d} Sol Ring",
            set_code="tst",
            collector_number=str(i),
        )
        db.add(card)
        db.flush()
        db.add(InventoryRow(card_id=card.id, user_id=owners[0].id, quantity=1))
    db.commit()
    result = svc.search_member_cards(db, pg.id, user.id, "Sol Ring")
    assert result["has_more"] and len(result["cards"]) == 50
    assert result["cards"][0]["name"] == "Sol Ring"
    html = client.get(f"/playgroups/{pg.id}", params={"card_q": "Sol Ring"}).text
    assert "Showing the first 50" in html
    # Optional fixture export for the browser layout check.
    if os.getenv("CARD_SEARCH_HTML"):
        Path(os.environ["CARD_SEARCH_HTML"]).write_text(html)


def test_prices_follow_owned_printings_and_finishes(client, db, user):
    pg, owners, _ = seed(db, user)
    rows = (
        db.query(InventoryRow)
        .filter(InventoryRow.user_id == owners[0].id)
        .order_by(InventoryRow.id)
        .all()
    )
    rows[0].card.price_usd = "1.25"
    rows[0].card.price_usd_foil = "99.00"
    rows[1].finish = "etched"
    rows[1].card.price_usd = "2.00"
    rows[1].card.price_usd_foil = "4.50"
    rows[1].card.price_usd_etched = "7.50"
    rows[2].card.price_usd = "999.00"  # Proxy must not widen the range.
    db.commit()
    owner = svc.search_member_cards(db, pg.id, user.id, "Sol")["cards"][0]["owners"][0]
    assert (owner["price_min"], owner["price_max"], owner["unpriced_quantity"]) == (1.25, 7.5, 0)
    html = client.get(f"/playgroups/{pg.id}", params={"card_q": "Sol"}).text
    assert "$1.25–$7.50 each" in html
    if os.getenv("CARD_SEARCH_HTML"):
        Path(os.environ["CARD_SEARCH_HTML"]).write_text(html)
    rows[1].card.price_usd_etched = ""
    db.commit()
    assert (
        svc.search_member_cards(db, pg.id, user.id, "Sol")["cards"][0]["owners"][0]["price_max"]
        == 4.5
    )
    rows[1].card.price_usd_foil = None
    rows[1].card.price_usd = None
    db.commit()
    html = client.get(f"/playgroups/{pg.id}", params={"card_q": "Sol"}).text
    assert "$1.25 each" in html and "(3 unpriced)" in html
    rows[0].card.price_usd = None
    db.commit()
    assert "Price unavailable" in client.get(f"/playgroups/{pg.id}", params={"card_q": "Sol"}).text
