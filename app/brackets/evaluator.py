"""Pure Commander bracket evaluation. No database or network dependencies."""

import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

RULESET_ID = "2026-12-14"
ENGINE_VERSION = "2.3.0"


@dataclass(frozen=True)
class Finding:
    code: str
    cards: tuple[str, ...]
    floor: int | None = None


@dataclass(frozen=True)
class Evaluation:
    floor: int | None
    game_changers: tuple[str, ...]
    permanent_fast_mana: tuple[str, ...]
    findings: tuple[Finding, ...]
    complete: bool
    ruleset_id: str
    list_version: str
    engine_version: str = ENGINE_VERSION
    limitations: tuple[str, ...] = ()


def load_ruleset() -> dict:
    path = Path(__file__).resolve().parents[1] / "data" / "commander" / f"{RULESET_ID}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def evaluate(
    card_names: Iterable[str],
    *,
    contents_tracked: bool = True,
    combo_intent: bool | None = None,
    extra_turn_intent: bool | None = None,
    mass_land_denial: Iterable[str] = (),
    detected_two_card_combos: Iterable[str] = (),
    extra_turn_cards: Iterable[str] = (),
    evidence_complete: bool = False,
    evidence_gaps: Iterable[str] = (),
    multiple_extra_turns: Iterable[str] = (),
    land_denial_intent: bool | None = None,
) -> Evaluation:
    """Evaluate canonical played names and separately supplied intent evidence.

    None means unknown intent, not a negative answer. Floor 2 is the
    computational baseline, not a judgment of Exhibition eligibility.
    Evidence completeness must be asserted by the caller.
    """
    rules = load_ruleset()
    names = {name.strip().casefold() for name in card_names}
    categories = rules["game_changers"]
    gc = tuple(sorted(n for group in categories.values() for n in group if n.casefold() in names))
    fast = tuple(sorted(n for n in categories["permanent_fast_mana"] if n.casefold() in names))
    findings: list[Finding] = []
    if not contents_tracked:
        return Evaluation(
            None,
            (),
            (),
            (),
            False,
            rules["ruleset_id"],
            rules["game_changer_list_version"],
            limitations=("Deck contents are untracked.",),
        )
    floor = 2
    for tier in rules["brackets"][1:]:
        limit = tier["max_game_changers"]
        fast_limit = tier["max_permanent_fast_mana_game_changers"]
        if (limit is None or len(gc) <= limit) and (fast_limit is None or len(fast) <= fast_limit):
            floor = tier["bracket"]
            break
    if gc:
        findings.append(Finding("game_changers", gc, 5 if len(gc) > 6 else 4 if len(gc) > 3 else 3))
    if fast:
        findings.append(Finding("permanent_fast_mana", fast, 5 if len(fast) > 3 else 4))
    denial = tuple(sorted(set(mass_land_denial)))
    if denial:
        floor = max(floor, 5)
        findings.append(Finding("mass_land_denial", denial, 5))
    combos = tuple(sorted(set(detected_two_card_combos)))
    turns = tuple(sorted(set(extra_turn_cards)))
    if combo_intent is True:
        floor = max(floor, 4)
        findings.append(Finding("intentional_two_card_combo", combos, 4))
    elif combos and combo_intent is None:
        findings.append(Finding("combo_intent_review", combos))
    if extra_turn_intent is True:
        floor = max(floor, 4)
        findings.append(Finding("intended_multiple_extra_turns", turns, 4))
    elif turns and extra_turn_intent is None:
        findings.append(Finding("extra_turn_intent_review", turns))
    mechanical_turns = tuple(sorted(set(multiple_extra_turns)))
    if mechanical_turns:
        floor = max(floor, 4)
        findings.append(Finding("multiple_extra_turn_effects", mechanical_turns, 4))
        if extra_turn_intent is False:
            findings.append(Finding("extra_turn_answer_conflict", mechanical_turns))
    if land_denial_intent is True:
        floor = max(floor, 5)
        findings.append(Finding("owner_confirmed_mass_land_denial", (), 5))
    elif land_denial_intent is False and denial:
        findings.append(Finding("land_denial_answer_conflict", denial))
    gaps = list(evidence_gaps)
    if any(f.code.endswith("_conflict") for f in findings):
        gaps.append("Owner answers conflict with confirmed mechanical evidence.")
    if not evidence_complete:
        gaps.append("Interaction coverage has not been established.")
    for label, answer in (
        ("two-card combo", combo_intent),
        ("multiple extra turns", extra_turn_intent),
        ("mass land denial", land_denial_intent),
    ):
        if answer is None:
            gaps.append(f"Owner intent is unknown: {label}.")
    complete = not gaps and not any(f.code.endswith("_review") for f in findings)
    return Evaluation(
        floor,
        gc,
        fast,
        tuple(findings),
        complete,
        rules["ruleset_id"],
        rules["game_changer_list_version"],
        limitations=tuple(gaps),
    )
