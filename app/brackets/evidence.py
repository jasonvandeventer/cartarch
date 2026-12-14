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
        "catastrophe",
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
