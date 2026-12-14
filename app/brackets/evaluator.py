"""Pure Commander bracket evaluation. No database or network dependencies."""

import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

RULESET_ID = "2026-12-14"
ENGINE_VERSION = "2.0.0"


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
            None, (), (), (), False, rules["ruleset_id"], rules["game_changer_list_version"]
        )
    floor = 2
    for tier in rules["brackets"][1:]:
        limit = tier["max_game_changers"]
        fast_limit = tier["max_permanent_fast_mana_game_changers"]
        if (limit is None or len(gc) <= limit) and (
            fast_limit is None or len(fast) <= fast_limit
        ):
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
    complete = evidence_complete and not any(f.code.endswith("_review") for f in findings)
    return Evaluation(
        floor,
        gc,
        fast,
        tuple(findings),
        complete,
        rules["ruleset_id"],
        rules["game_changer_list_version"],
    )
