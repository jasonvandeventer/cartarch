"""Conservative local evidence extraction; candidates are not intent."""

import json
import re
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def load_evidence() -> dict:
    path = Path(__file__).resolve().parents[1] / "data" / "commander" / "evidence-2026-12-14.json"
    return json.loads(path.read_text())


_EXTRA = re.compile(r"\btakes? (?:an|one|two|three|four) extra turns?\b", re.I)
_DENIAL = re.compile(
    r"\b(?:destroy|exile) (?:all|each) (?:nonbasic |basic )?lands?\b"
    r"|\blands? (?:don't|do not) untap\b"
    r"|\beach player sacrifices (?:all|four|five|six) lands\b",
    re.I,
)


def collect_candidates(rows: list) -> tuple[list[str], list[str]]:
    turns = set()
    denial = set()
    for row in rows:
        if not row.card:
            continue
        oracle = row.card.oracle_text or ""
        if _EXTRA.search(oracle):
            turns.add(row.card.name)
        if _DENIAL.search(oracle):
            denial.add(row.card.name)
    if any(row.card and row.card.name.casefold() == "catastrophe" for row in rows):
        denial.add("Catastrophe")
    return sorted(turns), sorted(denial)


# Exact names provide stronger evidence than broad Oracle-text matches.
# A flat extra-turn spell is distinct from a conditional effect or ultimate.
_FLAT_TURNS = frozenset(
    {
        "time warp",
        "temporal manipulation",
        "capture of jingzhou",
        "walk the aeons",
        "temporal mastery",
        "part the waterveil",
        "time stretch",
        "nexus of fate",
        "alrund's epiphany",
        "temporal trespass",
    }
)
_CONFIRMED_DENIAL = frozenset(
    {
        "armageddon",
        "ravages of war",
        "ruination",
        "jokulhaups",
        "obliterate",
        "decree of annihilation",
    }
)


def strong_evidence(rows: list) -> tuple[list[str], list[str]]:
    names = {row.card.name for row in rows if row.card}
    return (
        sorted(name for name in names if name.casefold() in _FLAT_TURNS),
        sorted(name for name in names if name.casefold() in _CONFIRMED_DENIAL),
    )


# shortcut: only these simple effects have bounded coverage, expand after interaction review.
_SUPPORTED_EFFECTS = frozenset(
    {
        "time warp",
        "temporal manipulation",
        "capture of jingzhou",
        "time stretch",
        "armageddon",
        "ravages of war",
        "ruination",
        "jokulhaups",
        "obliterate",
    }
)
_BASIC_LANDS = frozenset(
    {
        "plains",
        "island",
        "swamp",
        "mountain",
        "forest",
        "wastes",
        "snow-covered plains",
        "snow-covered island",
        "snow-covered swamp",
        "snow-covered mountain",
        "snow-covered forest",
    }
)


def unsupported_cards(rows: list) -> list[str]:
    """Positive coverage only: no regex match is never evidence of absence."""
    unsupported = set()
    reviewed = {
        c["name"].casefold()
        for c in load_evidence()["cards"]
        if c.get("coverage") != "context_only"
    }
    for row in rows:
        card = row.card
        if not card:
            continue
        name = card.name.casefold()
        vanilla = "Creature" in (card.type_line or "") and card.oracle_text == ""
        if name not in _BASIC_LANDS | _SUPPORTED_EFFECTS | reviewed and not vanilla:
            unsupported.add(card.name)
    return sorted(unsupported)


def classify_combos(payload: object, names: set[str]) -> tuple[str, list[str], list[str]]:
    """Validate the whole cache; outcomes suggest candidates, never owner intent.

    Spellbook's reduced payload omits some prerequisites and quantities. Even
    infinite/winning outcomes require review; finite/unknown outcomes stay context.
    """
    if not isinstance(payload, dict) or not isinstance(payload.get("included"), list):
        return "malformed", [], []
    candidates, contextual = set(), set()
    for combo in payload["included"]:
        if not isinstance(combo, dict):
            return "malformed", [], []
        pieces = combo.get("card_names")
        if (
            not isinstance(pieces, list)
            or not pieces
            or not all(isinstance(p, str) and p.strip() for p in pieces)
        ):
            return "malformed", [], []
        normalized = {p.casefold() for p in pieces}
        if len(normalized) != len(pieces) or not normalized <= names:
            return "malformed", [], []
        outcomes = combo.get("results")
        if outcomes is not None and (
            not isinstance(outcomes, list)
            or not all(isinstance(o, str) and o.strip() for o in outcomes)
        ):
            return "malformed", [], []
        if len(pieces) > 2:
            contextual.add(" + ".join(sorted(pieces)))
            continue
        if len(pieces) != 2:
            continue
        label = " + ".join(sorted(pieces))
        groups = combo_outcomes({"included": [combo]}, names)
        if groups["infinite"] or groups["winning"]:
            candidates.add(label)
        else:
            contextual.add(label)
    return "fresh", sorted(candidates), sorted(contextual)


def reviewed_evidence(rows: list) -> dict[str, list[str]]:
    """Reviewed Oracle effects are separate from cross-card intent and coverage."""
    categories = {
        key: []
        for key in (
            "flat_turn",
            "multiple_turns",
            "conditional_turn",
            "recursion",
            "confirmed_denial",
            "contextual_denial",
        )
    }
    names = {r.card.name.casefold() for r in rows if r.card}
    for card in load_evidence()["cards"]:
        if card["name"].casefold() in names:
            for key in card["evidence"]:
                categories[key].append(card["name"])
    return categories


def combo_outcomes(payload: object, names: set[str]) -> dict[str, list[str]]:
    """Classify only reviewed vocabulary; unknown labels remain unknown."""
    groups = {
        key: [] for key in ("infinite", "winning", "finite", "conditional", "unknown", "multi_card")
    }
    if not isinstance(payload, dict):
        return groups
    vocabulary = {f["name"].casefold(): f["classification"] for f in load_evidence()["outcomes"]}
    for combo in payload.get("included", []):
        pieces = combo["card_names"]
        if not {p.casefold() for p in pieces} <= names:
            continue
        label = " + ".join(sorted(pieces))
        if len(pieces) > 2:
            groups["multi_card"].append(label)
            continue
        if len(pieces) != 2:
            continue
        quantities = combo.get("card_quantities") or {p: 1 for p in pieces}
        if sum(quantities.values()) != 2 or combo.get("requires_templates"):
            groups["conditional"].append(label)
            continue
        kinds = {vocabulary.get(o.casefold(), "unknown") for o in combo.get("results") or []}
        # Generic 'Infinite mana' is a legacy label; new vocabulary uses specific mana types.
        if any(o.casefold() == "infinite mana" for o in combo.get("results") or []):
            kinds.add("infinite")
        for kind in kinds or {"unknown"}:
            groups[kind].append(label)
    return {key: sorted(set(value)) for key, value in groups.items()}


def reviewed_interactions(rows: list) -> dict:
    """Context requires matching reviewed Oracle text, not merely a name allowlist.

    These notes never prove whole-deck coverage or create a mechanical floor.
    Every required piece of a reviewed chain must be present.
    """
    cards = {r.card.name: r.card for r in rows if r.card and (r.quantity or 0) > 0}
    verified = {
        c["name"]: c
        for c in load_evidence()["cards"]
        if c["name"] in cards
        and cards[c["name"]].oracle_text == c["oracle_text"]
        and cards[c["name"]].type_line == c["type_line"]
    }
    return {
        "cards": [
            {"name": c["name"], "note": c["review_note"], "source": c["scryfall_uri"]}
            for c in verified.values()
            if c.get("review_note")
        ],
        "chains": [
            chain
            for chain in load_evidence().get("interactions", [])
            if set(chain["cards"]) <= verified.keys()
        ],
    }


def interaction_details(payload: dict | None) -> list[dict]:
    """Keep output labels, physical requirements and setup separate from intent."""
    if payload is None:
        return []
    details = []
    for combo in payload["included"]:
        pieces = combo["card_names"]
        groups = combo_outcomes({"included": [combo]}, {n.casefold() for n in pieces})
        details.append(
            {
                "cards": pieces,
                "kinds": [k.replace("_", " ") for k, values in groups.items() if values],
                "outcomes": combo["results"],
                "quantities": combo.get("card_quantities"),
                "requires_templates": combo.get("requires_templates"),
                "prerequisites": combo.get("prerequisites", ""),
                "notable_prerequisites": combo.get("notable_prerequisites"),
                "card_states": combo.get("card_states"),
                "mana_needed": combo.get("mana_needed", ""),
                "description": combo.get("description", ""),
            }
        )
    return details
