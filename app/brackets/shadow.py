"""Local, owner-scoped shadow evaluations. No network calls or legacy writes."""

import hashlib
import json
from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.brackets.evaluator import ENGINE_VERSION, evaluate, load_ruleset
from app.brackets.evidence import (
    classify_combos,
    collect_candidates,
    strong_evidence,
    unsupported_cards,
)
from app.brackets.intent import load_intent
from app.brackets.repository import append_evaluation, latest_evaluation
from app.combo_refresh_service import deck_combo_status
from app.deck_service import COMMANDER_DECK_SIZE, resolved_deck_rows
from app.game_service import deck_commander_cards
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

    Completeness is bounded to supported restrictions, not legality or power.
    Missing data, unknown intent and unsupported interactions remain explicit.
    """
    deck = session.scalar(select(Deck).where(Deck.id == deck_id, Deck.user_id == user_id))
    if deck is None:
        raise LookupError("Deck not found")
    if deck.retired_at is not None:
        return None
    tracked = bool(deck.contents_tracked and deck.storage_location_id is not None)
    rows = resolved_deck_rows(session, deck, user_id) if tracked else []
    names = sorted({row.card.name for row in rows if row.card})
    commanders = sorted({c.name for c in deck_commander_cards(session, deck, limit=100)})
    quantities = Counter()
    for row in rows:
        if row.card:
            role = "commander" if row.card.name in commanders else "main"
            quantities[(row.card.name, role)] += row.quantity or 0
    played = sorted((name, role, quantity) for (name, role), quantity in quantities.items())
    composition = _digest({"played": played, "commanders": commanders, "tracked": tracked})
    status = deck_combo_status(session, deck.id, rows) if tracked else None
    combo_state = status["state"] if status else "missing"
    payload = status["combos"] if status and combo_state == "fresh" else None
    candidates, contextual = [], []
    if combo_state == "fresh":
        combo_state, candidates, contextual = classify_combos(
            payload, {name.casefold() for name in names}
        )
    gaps = []
    contents_complete = (
        tracked
        and sum(quantities.values()) == COMMANDER_DECK_SIZE
        and bool(commanders)
        and set(commanders) <= set(names)
        and all(row.card and (row.quantity or 0) > 0 and not row.is_pending for row in rows)
    )
    if not contents_complete:
        gaps.append("Contents need 100 resolved cards, a present commander, and no pending rows.")
    cache_commanders = sorted({r.card.name for r in rows if r.card and r.role == "commander"})
    if cache_commanders != commanders:
        gaps.append("Combo cache commander roles differ from the resolved commander identity.")
    if combo_state != "fresh":
        gaps.append(f"Combo evidence is {combo_state}.")
    if contextual:
        gaps.append(
            "Two-card interactions have finite or unknown outcomes; manual review is needed."
        )
    unsupported = unsupported_cards(rows)
    if unsupported:
        gaps.append("Some card interactions are outside supported evidence coverage.")
    intent = load_intent(session, deck.id, user_id, composition)
    if combo_intent is None:
        combo_intent = intent.get("combo")
    if extra_turn_intent is None:
        extra_turn_intent = intent.get("extra_turns")
    turns, denial = collect_candidates(rows)
    flat_turns, confirmed_denial = strong_evidence(rows)
    turns = sorted(set(turns + flat_turns))
    denial = sorted(set(denial + confirmed_denial))
    flat_count = sum(quantity for (name, _), quantity in quantities.items() if name in flat_turns)
    mechanical_turns = flat_turns if flat_count > 1 or "Time Stretch" in flat_turns else []
    result = evaluate(
        names,
        contents_tracked=tracked,
        combo_intent=combo_intent,
        extra_turn_intent=extra_turn_intent,
        detected_two_card_combos=candidates,
        extra_turn_cards=turns,
        mass_land_denial=confirmed_denial,
        land_denial_intent=intent.get("land_denial"),
        multiple_extra_turns=mechanical_turns,
        evidence_complete=True,
        evidence_gaps=gaps,
    )
    fingerprint = _digest(
        {
            "rules": load_ruleset(),
            "engine": ENGINE_VERSION,
            "tracked": tracked,
            "composition": composition,
            "evidence_gaps": gaps,
            "unsupported": unsupported,
            "combo_state": combo_state,
            "combo_payload": payload,
            "combo_intent": combo_intent,
            "extra_turn_intent": extra_turn_intent,
            "turn_candidates": turns,
            "denial_candidates": denial,
            "confirmed_denial": confirmed_denial,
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
        "confirmed_denial": confirmed_denial,
        "combo_candidates": sorted(set(candidates)),
        "combo_fresh": combo_state == "fresh",
        "combo_state": combo_state,
        "contextual_combos": contextual,
        "unsupported_cards": unsupported,
        "contents_complete": contents_complete,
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
