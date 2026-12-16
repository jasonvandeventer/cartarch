"""Private version-aware presentation; no classification, writes or network calls."""

import hashlib
import json
import os
from dataclasses import asdict

from sqlalchemy import func, select

from app.brackets.evaluator import ENGINE_VERSION, load_ruleset
from app.brackets.evidence import load_evidence
from app.legacy_tables import commander_evaluations, commander_intents
from app.models import Deck

LEGACY_NAMES = ("Exhibition", "Core", "Upgraded", "Optimized", "cEDH")


def active() -> bool:
    value = os.getenv("COMMANDER_V5_ACTIVE", "false").strip().lower()
    if value not in {"true", "false"}:
        raise ValueError("COMMANDER_V5_ACTIVE must be true or false")
    return value == "true"


def shadow_enabled() -> bool:
    # Active presentation requires the local evaluation worker, even when the
    # optional legacy-interface shadow preview is explicitly disabled.
    return active() or os.getenv("COMMANDER_V5_SHADOW", "false").lower() == "true"


def tier_options() -> list[tuple[int, str]]:
    names = [b["name"] for b in load_ruleset()["brackets"]] if active() else LEGACY_NAMES
    return [(i, f"{i} · {name}") for i, name in enumerate(names, 1)]


def rules_identity() -> str:
    value = [ENGINE_VERSION, load_ruleset(), load_evidence()]
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def answers(intent: dict) -> dict:
    return {key: intent.get(key) for key in ("combo", "extra_turns", "land_denial")}


def card_evidence_identity(rows) -> str:
    values = sorted(
        (r.card.name, r.card.oracle_text or "", r.card.type_line or "")
        for r in rows
        if r.card and (r.quantity or 0) > 0
    )
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


def snapshot_summary(prepared: dict) -> dict:
    return {
        "composition": prepared["composition"],
        "card_evidence": prepared["card_evidence"],
        "answers": prepared["effective_answers"],
        "rules_identity": rules_identity(),
        "dimensions": prepared["dimensions"],
    }


def summary_maps(session, user_id, deck_ids):
    """Exactly two owner-scoped queries, independent of deck/history count."""
    if not deck_ids:
        return {}, {}
    table = commander_evaluations
    latest = (
        select(func.max(table.c.id).label("id"))
        .join(Deck, Deck.id == table.c.deck_id)
        .where(Deck.user_id == user_id, Deck.id.in_(deck_ids), Deck.retired_at.is_(None))
        .group_by(table.c.deck_id)
    )
    rows = session.execute(select(table).where(table.c.id.in_(latest))).mappings()
    snapshots = {row["deck_id"]: dict(row) for row in rows}
    intents = session.execute(
        select(commander_intents)
        .join(Deck, Deck.id == commander_intents.c.deck_id)
        .where(Deck.user_id == user_id, Deck.id.in_(deck_ids), Deck.retired_at.is_(None))
    ).mappings()
    return snapshots, {row["deck_id"]: dict(row) for row in intents}


def present(deck, result=None, *, state="pending", dimensions=None) -> dict:
    """A restriction baseline is never promoted to a suggested declaration."""
    result = result or {}
    floor = result.get("floor")
    findings = result.get("findings", [])
    conflict = bool(
        deck.declared_bracket
        and any(f.get("floor") and deck.declared_bracket < f["floor"] for f in findings)
    )
    names = [b["name"] for b in load_ruleset()["brackets"]]
    return {
        "version": "v5",
        "declared": deck.declared_bracket,
        "declared_name": names[deck.declared_bracket - 1] if deck.declared_bracket else None,
        "floor": floor,
        "name": names[floor - 1] if floor else None,
        "violation": conflict,
        "state": state,
        "stale": state != "fresh",
        "findings": findings,
        "dimensions": dimensions
        or {
            "mechanical_restrictions": "pending",
            "owner_intent": "unknown",
            "combo_evidence": state,
            "interaction_coverage": "unavailable",
            "declared_bracket": "undeclared" if not deck.declared_bracket else "unknown",
            "format_legality": "separate; not assessed by brackets",
        },
        "complete": bool(result.get("complete") and state == "fresh"),
    }


def from_prepared(deck, prepared):
    return present(
        deck,
        asdict(prepared["result"]),
        state=prepared["combo_state"],
        dimensions=prepared["dimensions"],
    )


def from_snapshot(deck, canonical, status, snapshot, intent, identity):
    if not snapshot:
        return present(deck)
    try:
        payload = json.loads(snapshot["payload"])
        meta = payload["presentation"]
        current_answers = answers(
            intent if intent.get("composition") == canonical.fingerprint else {}
        )
        if (
            meta["composition"] != canonical.fingerprint
            or meta["card_evidence"] != card_evidence_identity(canonical.rows)
            or meta["answers"] != current_answers
            or meta["rules_identity"] != identity
        ):
            return present(deck, state="outdated")
        dimensions = dict(meta["dimensions"])
        dimensions["combo_evidence"] = status["state"]
        # Summary reads never certify completeness; prerequisite metadata may
        # have changed since the saved evaluation. Full detail is read-only.
        payload["complete"] = False
        view = present(deck, payload, state=status["state"], dimensions=dimensions)
        dimensions["declared_bracket"] = (
            "undeclared"
            if not deck.declared_bracket
            else "known conflict"
            if view["violation"]
            else "no known conflict"
            if view["floor"] is not None
            else "unknown"
        )
        return view
    except (ValueError, TypeError, KeyError, IndexError, AttributeError):
        return present(deck, state="outdated")
