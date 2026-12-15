"""Account cleanup uses production autoflush settings and preserves atomicity."""

import pytest
from sqlalchemy import select

from app import deck_service
from app.bracket_v2_service import BracketEstimate, persist_estimate
from app.brackets.archive import archive_legacy
from app.brackets.evaluator import evaluate
from app.brackets.intent import save_intent
from app.brackets.repository import append_evaluation
from app.legacy_tables import commander_evaluations, commander_intents, commander_legacy_archive
from app.models import Deck, StorageLocation, User
from app.routes.admin import delete_user


@pytest.mark.parametrize("retired", [False, True])
@pytest.mark.parametrize("fail_after_flush", [False, True])
def test_account_cleanup_without_autoflush(db, user, monkeypatch, retired, fail_after_flush):
    admin = User(username="cleanup-admin@example.invalid", password_hash="x", is_admin=True)
    db.add(admin)
    db.commit()
    deck = deck_service.create_deck(db, user.id, "Cleanup")
    keeper = deck_service.create_deck(db, admin.id, "Unrelated")
    tables = (commander_evaluations, commander_intents, commander_legacy_archive)
    for item in (deck, keeper):
        persist_estimate(db, item.id, BracketEstimate(mechanics_bracket=3, final_bracket=3))
        archive_legacy(db, item.id)
        save_intent(
            db, item.id, item.user_id, "a" * 64, combo=False, extra_turns=None, land_denial=None
        )
        append_evaluation(db, item.id, item.user_id, "a" * 64, evaluate([]))
    db.commit()
    if retired:
        # An old binary can retire a deck while leaving v5 records populated.
        from app.timeutil import utc_now

        deck.retired_at = utc_now()
        db.commit()
    owner_id, deck_id, keeper_id = user.id, deck.id, keeper.id
    before = {table.name: db.execute(select(table)).all() for table in tables}
    original_flush = db.flush
    db.autoflush = False

    def failing_flush(*args, **kwargs):
        original_flush(*args, **kwargs)
        if deck in db.deleted or db.get(Deck, deck_id) is None:
            raise RuntimeError("Injected after deck deletion")

    if fail_after_flush:
        with monkeypatch.context() as patch:
            patch.setattr(db, "flush", failing_flush)
            with pytest.raises(RuntimeError, match="Injected after deck deletion"):
                delete_user(user_id=owner_id, session=db, current_user=admin)
            db.rollback()
        assert db.get(User, owner_id) is not None
        assert db.get(Deck, deck_id) is not None
        for table in tables:
            assert db.execute(select(table)).all() == before[table.name]

    response = delete_user(user_id=owner_id, session=db, current_user=admin)
    assert response.status_code == 303
    assert db.get(User, owner_id) is None
    assert db.get(Deck, deck_id) is None
    assert not db.scalars(
        select(StorageLocation.id).where(StorageLocation.user_id == owner_id)
    ).all()
    for table in tables:
        assert db.scalars(select(table.c.deck_id)).all() == [keeper_id]
    assert db.get(User, admin.id) is not None


def test_hard_delete_retired_deck_remains_owner_scoped(db, user):
    deck = deck_service.create_deck(db, user.id, "Retired")
    assert deck_service.delete_deck(db, deck.id, user.id)
    assert not deck_service.delete_deck(db, deck.id, user.id + 1000, hard=True)
    assert db.get(Deck, deck.id) is not None
