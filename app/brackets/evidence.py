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
