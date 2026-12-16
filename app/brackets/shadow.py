"""Local, owner-scoped shadow evaluations. No network calls or legacy writes."""

import hashlib
import json
from dataclasses import asdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.brackets.evaluator import ENGINE_VERSION, evaluate, load_ruleset
from app.brackets.evidence import (
    classify_combos,
    collect_candidates,
    combo_outcomes,
    interaction_details,
    load_evidence,
    reviewed_evidence,
    reviewed_interactions,
    strong_evidence,
    unsupported_cards,
)
from app.brackets.intent import load_intent
from app.brackets.repository import append_evaluation, latest_evaluation
from app.combo_refresh_service import deck_combo_status
from app.deck_composition import resolve_deck_composition
from app.deck_service import COMMANDER_DECK_SIZE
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
    from app.brackets.presentation import card_evidence_identity

    canonical = resolve_deck_composition(session, deck, user_id)
    tracked, rows, commanders = canonical.tracked, canonical.rows, canonical.commanders
    names = sorted({row.card.name for row in rows if row.card and (row.quantity or 0) > 0})
    played = canonical.played
    quantities = {(name, role): quantity for name, role, quantity in played}
    composition = canonical.fingerprint
    status = deck_combo_status(session, deck.id, composition=canonical) if tracked else None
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
    if combo_state != "fresh":
        gaps.append(f"Combo evidence is {combo_state}.")
    if contextual:
        gaps.append(
            "Interactions have finite, conditional, unknown or multi-card outcomes; review is needed."
        )
    missing_setup = bool(payload) and any(
        combo.get("notable_prerequisites") is None or combo.get("card_states") is None
        for combo in payload["included"]
    )
    if missing_setup:
        gaps.append(
            "Some cached interaction prerequisites were not retained; refresh evidence before claiming complete verification."
        )
    evidence_rows = [row for row in rows if row.card and (row.quantity or 0) > 0]
    unsupported = unsupported_cards(evidence_rows)
    interaction_review = reviewed_interactions(evidence_rows)
    if interaction_review["chains"]:
        gaps.append(
            "Reviewed interaction chains are conditional on their documented setup and resources."
        )
    if unsupported:
        gaps.append("Some card interactions are outside supported evidence coverage.")
    intent = load_intent(session, deck.id, user_id, composition)
    if combo_intent is None:
        combo_intent = intent.get("combo")
    if extra_turn_intent is None:
        extra_turn_intent = intent.get("extra_turns")
    reviewed = reviewed_evidence(evidence_rows)
    turns, denial = collect_candidates(evidence_rows)
    flat_turns, confirmed_denial = strong_evidence(evidence_rows)
    flat_turns = sorted(set(flat_turns + reviewed["flat_turn"]))
    confirmed_denial = sorted(set(confirmed_denial + reviewed["confirmed_denial"]))
    turns = sorted(set(turns + flat_turns + reviewed["conditional_turn"]))
    denial = sorted(set(denial + confirmed_denial + reviewed["contextual_denial"]))
    if turns and reviewed["recursion"]:
        gaps.append(
            "Extra-turn recurrence is possible; its dependencies are not comprehensively verified."
        )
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
            "reviewed_evidence": load_evidence(),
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
    conflicts = [f for f in result.findings if f.code.endswith("_conflict")]
    owner_answers = (combo_intent, extra_turn_intent, intent.get("land_denial"))
    dimensions = {
        "mechanical_restrictions": "known findings"
        if any(
            f.floor
            and f.code
            in {
                "game_changers",
                "permanent_fast_mana",
                "mass_land_denial",
                "multiple_extra_turn_effects",
            }
            for f in result.findings
        )
        else "none detected"
        if tracked
        else "unavailable",
        "owner_intent": "conflicting"
        if conflicts
        else "unknown"
        if None in owner_answers
        else "reviewed",
        "combo_evidence": combo_state,
        "interaction_coverage": "unavailable"
        if not tracked
        else (
            "partial"
            if unsupported or contextual or missing_setup or (turns and reviewed["recursion"])
            else "bounded reviewed coverage"
        ),
        "declared_bracket": "undeclared"
        if not deck.declared_bracket
        else (
            "known conflict"
            if any(f.floor and deck.declared_bracket < f.floor for f in result.findings)
            else "no known conflict"
            if result.floor is not None
            else "unknown"
        ),
        "format_legality": "separate; not assessed by brackets",
    }
    return {
        "dimensions": dimensions,
        "card_evidence": card_evidence_identity(rows),
        "reviewed_evidence": reviewed,
        "reviewed_interactions": interaction_review,
        "interaction_details": interaction_details(payload),
        "coverage_summary": {
            "scope": "Selected restriction effects and interaction chains; not exhaustive deck verification",
            "reviewed_card_contexts": len(interaction_review["cards"]),
            "reviewed_chains": len(interaction_review["chains"]),
            "outside_bounded_coverage": len(unsupported),
            "manual_card_classification_required": False,
        },
        "combo_outcomes": combo_outcomes(payload, {name.casefold() for name in names})
        if combo_state == "fresh"
        else {},
        "result": result,
        "fingerprint": fingerprint,
        "composition": composition,
        "intent": intent,
        "effective_answers": {
            "combo": combo_intent,
            "extra_turns": extra_turn_intent,
            "land_denial": intent.get("land_denial"),
        },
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
    from app.brackets.presentation import snapshot_summary

    latest = latest_evaluation(session, deck_id, user_id)
    fingerprint = prepared["fingerprint"]
    summary = snapshot_summary(prepared)
    expected_payload = json.dumps(
        {**asdict(prepared["result"]), "presentation": summary}, sort_keys=True
    )
    if (
        latest is not None
        and latest["input_fingerprint"] == fingerprint
        and latest["payload"] == expected_payload
    ):
        return latest
    append_evaluation(
        session,
        deck_id,
        user_id,
        fingerprint,
        prepared["result"],
        presentation=summary,
    )
    return latest_evaluation(session, deck_id, user_id)
