"""Owner-scoped, read-only comparison of saved legacy evidence and current v5 inputs."""

from dataclasses import asdict

from sqlalchemy import text

from app.bracket_v2_service import load_persisted_estimate
from app.brackets.shadow import prepare_evaluation
from app.deck_composition import resolve_deck_composition
from app.models import Deck


def compare_deck(session, deck_id: int, user_id: int) -> dict:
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
            "Bracket 2 is the calculation baseline; Exhibition suitability is not assessed."
        )
    return {
        "deck_id": deck_id,
        "previous_assessment": previous,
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
        "intent_conflicts": [asdict(f) for f in result.findings if f.code.endswith("_conflict")],
        "evidence_limitations": result.limitations,
        "explanation": changes,
    }
