"""Copy legacy assessments and all findings before replacement."""

import hashlib
import json

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from app.legacy_tables import (
    commander_legacy_archive,
    deck_bracket_estimates,
    deck_bracket_findings,
)
from app.models import Deck


def archive_legacy(session: Session, deck_id: int) -> int:
    """Copy distinct snapshots inside the caller's transaction."""
    session.execute(select(Deck.id).where(Deck.id == deck_id).with_for_update()).first()
    estimates = deck_bracket_estimates
    findings = deck_bracket_findings
    archive = commander_legacy_archive
    written = 0
    rows = session.execute(select(estimates).where(estimates.c.deck_id == deck_id)).mappings()
    for row in rows.all():
        evidence = session.execute(
            select(findings).where(findings.c.estimate_id == row["id"]).order_by(findings.c.id)
        ).mappings()
        payload = json.dumps(
            {"estimate": dict(row), "findings": [dict(item) for item in evidence]},
            sort_keys=True,
            default=str,
        )
        fingerprint = hashlib.sha256(payload.encode()).hexdigest()
        existing = session.scalar(
            select(archive.c.id).where(
                archive.c.deck_id == deck_id, archive.c.fingerprint == fingerprint
            )
        )
        if existing is None:
            session.execute(
                insert(archive).values(deck_id=deck_id, fingerprint=fingerprint, payload=payload)
            )
            written += 1
    return written
