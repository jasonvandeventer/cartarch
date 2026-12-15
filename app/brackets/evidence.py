"""Conservative local evidence extraction; candidates are not intent."""

import re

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
    for row in rows:
        card = row.card
        if not card:
            continue
        name = card.name.casefold()
        vanilla = "Creature" in (card.type_line or "") and card.oracle_text == ""
        if name not in _BASIC_LANDS | _SUPPORTED_EFFECTS and not vanilla:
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
        if len(pieces) != 2:
            continue
        label = " + ".join(sorted(pieces))
        if outcomes and any(
            o.casefold().startswith("infinite ")
            or o.casefold() in {"win the game", "each opponent loses the game"}
            for o in outcomes
        ):
            candidates.add(label)
        else:
            contextual.add(label)
    return "fresh", sorted(candidates), sorted(contextual)
