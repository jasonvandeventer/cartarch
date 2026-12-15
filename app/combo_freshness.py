"""Shared persisted evidence clock; no database or network access."""

import os
from datetime import UTC, datetime, timedelta


def as_utc(value):
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            return None
    if not isinstance(value, datetime):
        return None
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def evidence_max_age():
    # Invalid configuration fails closed to the documented default, never infinity.
    try:
        days = int(os.environ.get("SPELLBOOK_CACHE_MAX_AGE_DAYS", "7"))
    except ValueError:
        days = 7
    return timedelta(days=days if 1 <= days <= 30 else 7)


def evidence_expired(computed_at, now):
    stamp = as_utc(computed_at)
    return stamp is None or stamp > now or now - stamp >= evidence_max_age()


def estimate_needs_recovery(estimate, computed_at, rules_version):
    if not estimate or estimate["rules_version"] != rules_version:
        return True
    brackets = (
        estimate.get("floor_bracket"),
        estimate.get("final_bracket", estimate.get("bracket")),
    )
    if any(type(value) is not int or not 1 <= value <= 5 for value in brackets):
        return True
    generated, computed = as_utc(estimate["generated_at"]), as_utc(computed_at)
    return generated is None or (computed is not None and generated < computed)
