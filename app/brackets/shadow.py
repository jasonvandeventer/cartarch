"""Local, owner-scoped shadow evaluations. No network calls or legacy writes."""

import hashlib
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.brackets.evaluator import ENGINE_VERSION, evaluate, load_ruleset
from app.brackets.evidence import collect_candidates, strong_evidence
from app.brackets.intent import load_intent
from app.brackets.repository import append_evaluation, latest_evaluation
from app.combo_refresh_service import deck_combo_status
from app.deck_service import resolved_deck_rows
from app.models import Deck


def _digest(value: object) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def prepare_evaluation(
    session: Session,
    deck_id: int,
    user_id: int,
    *,
    combo_intent: bool | None = None,
    extra_turn_intent: bool | None = None,
) -> dict | None:
    """Prepare current local evidence without writing.

    This stage verifies composition and fresh combo candidates only. Land denial
    and extra-turn evidence are not yet fully resolved, so completeness is false.
    No production callers should use this as a definitive classification.
    """
    deck = session.scalar(select(Deck).where(Deck.id == deck_id, Deck.user_id == user_id))
    if deck is None:
        raise LookupError("Deck not found")
    if deck.retired_at is not None:
        return None
    tracked = bool(deck.contents_tracked and deck.storage_location_id is not None)
    rows = resolved_deck_rows(session, deck, user_id) if tracked else []
    names = sorted({row.card.name for row in rows if row.card})
    played = sorted({(row.card.name, row.role or "") for row in rows if row.card})
    status = deck_combo_status(session, deck.id, rows) if tracked else None
    payload = status["combos"] if status and not status["stale"] else None
    candidates = []
    known = {name.casefold() for name in names}
    if isinstance(payload, dict) and isinstance(payload.get("included"), list):
        for combo in payload["included"]:
            if not isinstance(combo, dict):
                continue
            pieces = combo.get("card_names")
            if not isinstance(pieces, list) or len(pieces) != 2:
                continue
            if not all(isinstance(piece, str) for piece in pieces):
                continue
            if len({piece.casefold() for piece in pieces}) != 2:
                continue
            if not all(piece.casefold() in known for piece in pieces):
                continue
            candidates.append(" + ".join(sorted(pieces)))
    composition = _digest(played)
    intent = load_intent(session, deck.id, user_id, composition)
    if combo_intent is None:
        combo_intent = intent.get("combo")
    if extra_turn_intent is None:
        extra_turn_intent = intent.get("extra_turns")
    turns, denial = collect_candidates(rows)
    flat_turns, confirmed_denial = strong_evidence(rows)
    turns = sorted(set(turns + flat_turns))
    denial = sorted(set(denial + confirmed_denial))
    if len(flat_turns) > 1 or any(name.casefold() == "time stretch" for name in flat_turns):
        extra_turn_intent = True
    confirmed = confirmed_denial
    if intent.get("land_denial") is True:
        confirmed = denial or ["Owner confirmed mass land denial"]
    result = evaluate(
        names,
        contents_tracked=tracked,
        combo_intent=combo_intent,
        extra_turn_intent=extra_turn_intent,
        detected_two_card_combos=candidates,
        extra_turn_cards=turns,
        mass_land_denial=confirmed,
        evidence_complete=False,
    )
    fingerprint = _digest(
        {
            "rules": load_ruleset(),
            "engine": ENGINE_VERSION,
            "tracked": tracked,
            "played": played,
            "combo_payload": payload,
            "combo_intent": combo_intent,
            "extra_turn_intent": extra_turn_intent,
            "turn_candidates": turns,
            "denial_candidates": denial,
            "confirmed_denial": confirmed,
            "flat_turns": flat_turns,
            "land_denial_intent": intent.get("land_denial"),
        }
    )
    return {
        "result": result,
        "fingerprint": fingerprint,
        "composition": composition,
        "intent": intent,
        "turn_candidates": turns,
        "denial_candidates": denial,
        "flat_turns": flat_turns,
        "confirmed_denial": confirmed,
        "combo_candidates": sorted(set(candidates)),
        "combo_fresh": isinstance(payload, dict) and isinstance(payload.get("included"), list),
    }


def shadow_evaluate(
    session: Session,
    deck_id: int,
    user_id: int,
    *,
    combo_intent: bool | None = None,
    extra_turn_intent: bool | None = None,
) -> dict | None:
    """Persist changed inputs only, within the caller\'s transaction."""
    prepared = prepare_evaluation(
        session, deck_id, user_id, combo_intent=combo_intent, extra_turn_intent=extra_turn_intent
    )
    if prepared is None:
        return None
    latest = latest_evaluation(session, deck_id, user_id)
    fingerprint = prepared["fingerprint"]
    if latest is not None and latest["input_fingerprint"] == fingerprint:
        return latest
    append_evaluation(session, deck_id, user_id, fingerprint, prepared["result"])
    return latest_evaluation(session, deck_id, user_id)
