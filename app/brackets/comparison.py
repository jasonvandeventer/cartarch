"""Owner-scoped, read-only comparison of saved legacy evidence and current v5 inputs."""

from dataclasses import asdict

from sqlalchemy import text

from app.bracket_v2_service import load_persisted_estimate
from app.brackets.shadow import prepare_evaluation
from app.deck_composition import resolve_deck_composition
from app.models import Deck


def compare_deck(
    session, deck_id: int, user_id: int, *, assessment_provenance: str = "unspecified"
) -> dict:
    if assessment_provenance not in {"unspecified", "reconstructed_development", "synthetic"}:
        raise ValueError("Invalid assessment provenance")
    prepared = prepare_evaluation(session, deck_id, user_id)
    if prepared is None:
        raise LookupError("Deck is retired")
    previous = load_persisted_estimate(session, deck_id)
    deck = session.get(Deck, deck_id)
    composition = resolve_deck_composition(session, deck, user_id)
    names = {name for name, _, _ in composition.played}
    legacy_gc = sorted(
        names & set(session.scalars(text("SELECT card_name FROM game_changer_cards WHERE active")))
    )
    result = prepared["result"]
    changes = []
    previous_minimum = previous.get("floor_bracket") if previous else None
    saved_estimate = previous.get("bracket") if previous else None
    if saved_estimate != previous_minimum and previous is not None:
        changes.append(
            "The saved legacy blended estimate differs from its mechanical minimum. "
            "The current legacy bracket page displays the minimum; neither value is an owner declaration."
        )
    if previous_minimum != result.floor:
        changes.append(
            f"Saved legacy minimum {previous_minimum} → supported v5 minimum {result.floor}."
        )
    added = sorted(set(result.game_changers) - set(legacy_gc))
    removed = sorted(set(legacy_gc) - set(result.game_changers))
    if added or removed:
        changes.append("The current legacy and dated v5 Game Changer lists differ for this deck.")
    changes.extend(
        f"{f.code}: {', '.join(f.cards) or 'owner answer'}; minimum {f.floor}."
        for f in result.findings
        if f.floor
    )
    if not result.complete:
        changes.append("Partial evidence: the supported minimum is not comprehensive verification.")
    if result.floor == 2:
        changes.append(
            "Bracket 2 is the calculation baseline, not a recommendation to downgrade. "
            "Exhibition suitability is not assessed."
        )
    return {
        "deck_id": deck_id,
        "previous_assessment": previous,
        "assessment_comparison": {
            "legacy_provenance": assessment_provenance,
            "provenance_note": "Caller-supplied provenance; historical production origin is not inferred.",
            "saved_legacy_blended_estimate": saved_estimate,
            "saved_legacy_mechanics_estimate": previous.get("mechanics_bracket")
            if previous
            else None,
            "legacy_mechanical_minimum": previous_minimum,
            "legacy_current_display": previous_minimum,
            "current_owner_declaration": deck.declared_bracket,
            "v5_supported_minimum": result.floor,
        },
        "new_minimum": result.floor,
        "supported_assessment_complete": result.complete,
        "declared_bracket": deck.declared_bracket,
        "dimensions": prepared["dimensions"],
        "game_changers": {
            "basis": "Current legacy active list, not reconstructed historical membership",
            "legacy": legacy_gc,
            "v5": result.game_changers,
            "added": added,
            "removed": removed,
        },
        "mechanical_findings": [
            asdict(f)
            for f in result.findings
            if f.code
            in {
                "game_changers",
                "permanent_fast_mana",
                "mass_land_denial",
                "multiple_extra_turn_effects",
            }
        ],
        "combo_findings": prepared["combo_outcomes"],
        "reviewed_interactions": prepared["reviewed_interactions"],
        "interaction_details": prepared["interaction_details"],
        "owner_answers": {
            key: prepared["intent"].get(key) for key in ("combo", "extra_turns", "land_denial")
        },
        "coverage_summary": prepared["coverage_summary"],
        "intent_conflicts": [asdict(f) for f in result.findings if f.code.endswith("_conflict")],
        "evidence_limitations": result.limitations,
        "explanation": changes,
    }
