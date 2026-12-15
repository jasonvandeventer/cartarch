"""Canonical played membership for local assessments and Spellbook inputs."""

import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from types import SimpleNamespace

# Includes target commander identity, quantities, pending state and tracking state.
COMBO_INPUT_VERSION = 3


@dataclass
class DeckComposition:
    rows: list
    commanders: list[str]
    tracked: bool

    @property
    def played(self) -> list[tuple[str, str, int]]:
        quantities = Counter()
        for row in self.rows:
            if row.card and (row.quantity or 0) > 0:
                quantities[(row.card.name, row.role)] += row.quantity
        return sorted((name, role, quantity) for (name, role), quantity in quantities.items())

    @property
    def fingerprint(self) -> str:
        data = {
            "version": COMBO_INPUT_VERSION,
            "played": self.played,
            "commanders": self.commanders,
            "tracked": self.tracked,
            "pending": sorted(r.card.name for r in self.rows if r.card and r.is_pending),
            "missing": sum(r.card is None for r in self.rows),
        }
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def resolve_deck_composition(session, deck, user_id, rows=None, *, anchors=None) -> DeckComposition:
    """Use target roles/anchors, never a shared source deck's commander role.

    Missing anchors remain identity evidence but are not invented as played cards.
    Caller-supplied rows must be the unfiltered resolved membership for this deck.
    """
    from app.deck_service import resolved_deck_rows
    from app.models import Card, DeckCommander

    if deck.user_id != user_id:
        raise LookupError("Deck not found")
    tracked = bool(deck.contents_tracked and deck.storage_location_id and not deck.retired_at)
    if rows is None:
        rows = resolved_deck_rows(session, deck, user_id) if tracked else []
    commanders = sorted(
        {
            r.card.name
            for r in rows
            if r.card
            and r.role == "commander"
            and r.storage_location_id == deck.storage_location_id
            and r.user_id == user_id
        }
    )
    if not commanders:
        if anchors is None:
            anchors = [
                name
                for (name,) in session.query(Card.name)
                .join(DeckCommander, DeckCommander.card_id == Card.id)
                .filter(DeckCommander.deck_id == deck.id)
            ]
        commanders = sorted(set(anchors))
    if not tracked:
        return DeckComposition([], commanders, False)
    normalized = [
        SimpleNamespace(
            card=r.card,
            quantity=r.quantity,
            is_pending=r.is_pending,
            role="commander" if r.card and r.card.name in commanders else "main",
        )
        for r in rows
    ]
    return DeckComposition(normalized, commanders, True)
