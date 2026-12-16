"""#103 Phase A — combo-refresh daemon logic.

Walks tracked decks in rotating order and refreshes stale or malformed combos from CommanderSpellbook, persists them to
``deck_combos``, and recomputes + persists the deck's bracket estimate with the
combo signal restored (``estimate_bracket_v2(combos=...)`` has run with
``combos=None`` since v3.27.9).

Design invariants (design-of-record on #103):
  * Canonical fingerprints, bounded age and payload validation determine freshness.
    Fresh valid evidence costs no network; malformed evidence is retried.
  * Spellbook failure (``compute_deck_combos`` → None) persists NOTHING — the
    stale fingerprint stays, so the deck retries next pass. A genuinely empty
    result ({"included": []}) is persisted like any other.
  * Runs entirely off the request path (the v3.27.9 invariant).
"""

from __future__ import annotations

import json

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.bracket_v2_service import estimate_bracket_v2, gc_list_version, persist_estimate
from app.combo_freshness import estimate_needs_recovery, evidence_expired
from app.deck_composition import resolve_deck_composition
from app.deck_service import compute_deck_combos
from app.deck_service import resolved_deck_rows as resolved_deck_rows
from app.models import Deck, DeckCombo
from app.spellbook import parse_cached_combos, valid_combo_payload
from app.timeutil import utc_now


def deck_combo_fingerprint(composition) -> str:
    return composition.fingerprint


_REFRESH_CURSOR = 0


def refresh_stale_deck_combos(session: Session, limit: int = 3) -> int:
    """Bound attempts, rotate past failures, and preserve previous data on failure.

    The process-local cursor resets on restart; each pass then resumes fair rotation.
    A failed request never changes the persisted evidence or its timestamp.
    """
    global _REFRESH_CURSOR
    if limit < 1:
        raise ValueError("limit must be positive")
    decks = session.query(Deck).filter(Deck.retired_at.is_(None)).order_by(Deck.id).all()
    decks.sort(key=lambda deck: (deck.id <= _REFRESH_CURSOR, deck.id))
    current_gc_version = gc_list_version(session)
    attempts = refreshed = 0
    for deck in decks:
        if attempts >= limit:
            break
        if not deck.contents_tracked or not deck.storage_location_id:
            continue
        deck_id, user_id = deck.id, deck.user_id
        attempted = False
        try:
            composition = resolve_deck_composition(session, deck, user_id)
            status = deck_combo_status(session, deck_id, composition=composition)
            saved_estimate = (
                session.execute(
                    text(
                        "SELECT rules_version, generated_at, floor_bracket, final_bracket FROM deck_bracket_estimates WHERE deck_id = :id ORDER BY generated_at DESC, id DESC LIMIT 1"
                    ),
                    {"id": deck_id},
                )
                .mappings()
                .first()
            )
            needs_estimate = estimate_needs_recovery(
                saved_estimate, status["computed_at"], current_gc_version
            )
            if status["state"] == "fresh" and not needs_estimate:
                continue
            attempts += 1
            attempted = True
            _REFRESH_CURSOR = deck_id
            combos = status["combos"]
            if status["state"] != "fresh":
                combos = compute_deck_combos(composition)
                if not valid_combo_payload(combos, {n: q for n, _, q in composition.played}):
                    continue
                row = session.query(DeckCombo).filter_by(deck_id=deck_id).first()
                if row is None:
                    row = DeckCombo(deck_id=deck_id)
                    session.add(row)
                row.fingerprint = composition.fingerprint
                row.payload = json.dumps(combos)
                row.computed_at = utc_now()
                session.commit()
                refreshed += 1
            estimate = estimate_bracket_v2(session, deck, user_id, combos=combos)
            persist_estimate(session, deck_id, estimate)
            if status["state"] == "fresh":
                refreshed += 1
        except Exception as exc:
            session.rollback()
            _REFRESH_CURSOR = deck_id
            # Resolution/database errors also consume a slot and cannot starve others.
            if not attempted:
                attempts += 1
            print(f"[combo-refresh] failed deck={deck_id}: {type(exc).__name__}", flush=True)
    return refreshed


def load_deck_combos(session: Session, deck_id: int) -> dict | None:
    """Read the persisted combo payload for a deck (None = never computed).
    The Phase B surfaces read this — never compute_deck_combos directly."""
    row = session.query(DeckCombo).filter(DeckCombo.deck_id == deck_id).first()
    if row is None:
        return None
    return parse_cached_combos(row.payload)


def deck_combo_status(session: Session, deck_id: int, rows=None, *, composition=None) -> dict:
    """Read-only status: fresh, composition-stale, expired, malformed or missing.

    ``stale`` is the compatibility flag for any noncurrent evidence. Valid historical
    payloads remain available; v5 consumes only the fresh state. No network here.
    """
    row = session.query(DeckCombo).filter(DeckCombo.deck_id == deck_id).first()
    if row is None:
        return {"combos": None, "computed_at": None, "stale": True, "state": "missing"}
    if composition is None:
        deck = session.get(Deck, deck_id)
        composition = resolve_deck_composition(session, deck, deck.user_id, rows)
    return combo_status_for_row(row, composition)


def combo_status_for_row(row, composition):
    if row is None:
        return {"combos": None, "computed_at": None, "stale": True, "state": "missing"}
    payload = parse_cached_combos(row.payload)
    stale = row.fingerprint != composition.fingerprint or not composition.tracked
    expired = evidence_expired(row.computed_at, utc_now())
    valid = valid_combo_payload(
        payload, None if stale else {n: q for n, _, q in composition.played}
    )
    return {
        "state": "malformed"
        if not valid
        else "stale"
        if stale
        else "expired"
        if expired
        else "fresh",
        "combos": payload if valid else None,
        "computed_at": row.computed_at,
        "stale": stale or expired or not valid,
    }
