"""Reviewed Commander legality changes; independent of bracket activation.

Future reviewed datasets replace this overlay, not append permanent unbans.
An explicit legality_overrides mapping supersedes the older unbanned list.
Other formats continue to use cached Scryfall legality. No cache mutation.
"""

from functools import lru_cache

from app.brackets import evaluator
from app.brackets.evaluator import load_ruleset


@lru_cache(maxsize=4)
def _reviewed_overrides(ruleset_id, loader):
    # Immutable reviewed files change on deployment/restart. Include the dated
    # selector so a future ruleset cannot inherit the old unban cache.
    rules = loader()
    overrides = rules.get("legality_overrides")
    if overrides is None:
        overrides = {n: "legal" for n in rules["unbanned"]}
    return tuple(overrides.items())


def commander_legality_override(name: str, format_name: str) -> str | None:
    if format_name.strip().casefold() != "commander":
        return None
    for card_name, status in _reviewed_overrides(evaluator.RULESET_ID, load_ruleset):
        if card_name.casefold() == name.casefold():
            if status not in {"legal", "banned", "restricted", "not_legal"}:
                raise ValueError("Invalid reviewed Commander legality override")
            return status
    return None
