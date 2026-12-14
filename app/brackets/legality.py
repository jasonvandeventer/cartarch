"""Official Commander unbans effective December 14, 2026.

Keep the source cache intact; remove this dated overlay when superseded.
Other formats and other cards continue to use cached Scryfall legality.
"""

from functools import lru_cache

from app.brackets.evaluator import load_ruleset


@lru_cache(maxsize=1)
def _unbanned_names() -> frozenset[str]:
    return frozenset(name.casefold() for name in load_ruleset()["unbanned"])


def commander_legality_override(name: str, format_name: str) -> str | None:
    if format_name.strip().casefold() == "commander" and name.casefold() in _unbanned_names():
        return "legal"
    return None
