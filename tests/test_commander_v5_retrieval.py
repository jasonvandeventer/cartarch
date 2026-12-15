"""DEV-010.3 retrieval budgets, clock boundaries and independent recovery."""

from datetime import timedelta

import pytest
from sqlalchemy import text

from app import combo_refresh_service as crs
from app import spellbook
from app.combo_freshness import evidence_expired, evidence_max_age
from app.deck_service import list_decks
from app.models import DeckCombo
from app.timeutil import utc_now
from tests.test_combo_refresh import _add_card, _deck, _patch_fetch, _user
from tests.test_commander_v5_reliability import _response


@pytest.fixture(autouse=True)
def reset(monkeypatch):
    monkeypatch.setattr(spellbook, "_CACHE", {})
    monkeypatch.setattr(spellbook, "_RETRY_AT", {})
    monkeypatch.setattr(spellbook, "_RATE_LIMIT_UNTIL", 0)
    monkeypatch.setattr(crs, "_REFRESH_CURSOR", 0)


def variant(key):
    return {
        "id": key,
        "uses": [{"card": {"name": "A"}}, {"card": {"name": "B"}}],
        "produces": [{"feature": {"name": "Infinite damage"}}],
    }


def page(items, next=None, count=2):
    return {"count": count, "next": next, "results": {"included": items}}


def test_all_pages_same_canonical_payload_and_deduplication(monkeypatch):
    responses = iter([page([variant("1")], "?limit=1&offset=1"), page([variant("1")])])
    calls = []

    def post(url, **kwargs):
        calls.append((url, kwargs))
        return _response(next(responses))

    monkeypatch.setattr(spellbook.requests, "post", post)
    result = spellbook.fetch_deck_combos(["A"], ["B"])
    assert len(result["included"]) == 1
    assert len(calls) == 2 and calls[0][1]["json"] == calls[1][1]["json"]
    assert calls[1][0] == spellbook._API_URL + "?limit=1&offset=1"
    assert all(not c[1]["allow_redirects"] and c[1]["stream"] for c in calls)


@pytest.mark.parametrize(
    "next_url",
    [
        "https://evil.test/?offset=1",
        "http://backend.commanderspellbook.com/find-my-combos/?offset=1",
        "https://user@backend.commanderspellbook.com/find-my-combos/?offset=1",
        "?offset=0",
        "?offset=2",
        "?offset=1&deck=secret",
        "?offset=1&offset=1",
        "?offset=1#x",
        "?offset=1&limit=1001",
        "",
        123,
    ],
)
def test_unsafe_continuations_fail_without_second_request(monkeypatch, next_url):
    calls = []

    def post(*a, **k):
        calls.append(a)
        return _response(page([variant("1")], next_url))

    monkeypatch.setattr(spellbook.requests, "post", post)
    assert spellbook.fetch_deck_combos(["A"], ["B"]) is None
    assert len(calls) == 1 and not spellbook._CACHE


@pytest.mark.parametrize(
    "bad_page",
    [
        None,
        {},
        page([], "?limit=1&offset=1"),
        page([], count=3),
        page([]),
        page([{**variant("1"), "produces": []}]),
    ],
)
def test_later_page_failure_never_caches_partial_result(monkeypatch, bad_page):
    responses = iter([page([variant("1")], "?limit=1&offset=1"), bad_page])
    monkeypatch.setattr(spellbook.requests, "post", lambda *a, **k: _response(next(responses)))
    assert spellbook.fetch_deck_combos(["A"], ["B"]) is None
    assert not spellbook._CACHE


@pytest.mark.parametrize("status", [301, 302, 307, 308])
def test_redirects_refused(monkeypatch, status):
    monkeypatch.setattr(
        spellbook.requests, "post", lambda *a, **k: _response(page([], count=0), status)
    )
    assert spellbook.fetch_deck_combos([], ["B"]) is None


def test_rate_limit_and_retry_after_do_not_sleep_or_retry_early(monkeypatch):
    now = [100.0]
    calls = []
    monkeypatch.setattr(spellbook.time, "monotonic", lambda: now[0])

    def post(*a, **k):
        calls.append(a)
        return (
            _response({}, 429, {"Retry-After": "120"})
            if len(calls) == 1
            else _response(page([], count=0))
        )

    monkeypatch.setattr(spellbook.requests, "post", post)
    assert spellbook.fetch_deck_combos(["A"], []) is None
    now[0] = 219
    assert spellbook.fetch_deck_combos(["Other deck"], []) is None
    assert len(calls) == 1
    now[0] = 220
    assert spellbook.fetch_deck_combos(["A"], []) == {"included": []}


@pytest.mark.parametrize("budget", ["pages", "bytes", "time"])
def test_retrieval_budgets(monkeypatch, budget):
    monkeypatch.setattr(
        spellbook.requests, "post", lambda *a, **k: _response(page([variant("1")], "?offset=1"))
    )
    if budget == "pages":
        monkeypatch.setattr(spellbook, "_MAX_PAGES", 1)
    elif budget == "bytes":
        monkeypatch.setattr(spellbook, "_MAX_RESPONSE_BYTES", 1)
    else:
        monkeypatch.setattr(spellbook, "_FETCH_DEADLINE", 0)
    assert spellbook.fetch_deck_combos(["A"], ["B"]) is None
    assert not spellbook._CACHE


def test_memory_cache_is_bounded(monkeypatch):
    monkeypatch.setattr(spellbook.requests, "post", lambda *a, **k: _response(page([], count=0)))
    monkeypatch.setattr(spellbook, "_CACHE_MAX_ENTRIES", 2)
    for i in range(10):
        spellbook.fetch_deck_combos([str(i)], [])
    assert len(spellbook._CACHE) == 2
    assert sum(c["size"] for c in spellbook._CACHE.values()) <= spellbook._CACHE_MAX_BYTES


def test_seven_day_boundary_and_invalid_timestamps(monkeypatch):
    now = utc_now()
    assert evidence_max_age() == timedelta(days=7)
    assert not evidence_expired(now - timedelta(days=7) + timedelta(microseconds=1), now)
    assert evidence_expired(now - timedelta(days=7), now)
    for value in (None, "bad", now + timedelta(seconds=1)):
        assert evidence_expired(value, now)
    monkeypatch.setenv("SPELLBOOK_CACHE_MAX_AGE_DAYS", "2")
    assert evidence_max_age() == timedelta(days=2)
    monkeypatch.setenv("SPELLBOOK_CACHE_MAX_AGE_DAYS", "-1")
    assert evidence_max_age() == timedelta(days=7)


def test_expired_evidence_survives_failure_then_refreshes(db, monkeypatch):
    user = _user(db)
    deck = _deck(db, user.id)
    _add_card(db, user.id, deck, "A")
    _patch_fetch(monkeypatch, {"included": []})
    assert crs.refresh_stale_deck_combos(db) == 1
    row = db.query(DeckCombo).one()
    row.computed_at = utc_now() - timedelta(days=8)
    db.commit()
    before = (row.payload, row.fingerprint, row.computed_at)
    assert crs.deck_combo_status(db, deck.id)["state"] == "expired"
    assert list_decks(db, user.id)[0].bracket_stale
    _patch_fetch(monkeypatch, None)
    assert crs.refresh_stale_deck_combos(db) == 0
    assert (row.payload, row.fingerprint, row.computed_at) == before
    _patch_fetch(monkeypatch, {"included": []})
    assert crs.refresh_stale_deck_combos(db) == 1
    assert crs.deck_combo_status(db, deck.id)["state"] == "fresh"


@pytest.mark.parametrize("failure", ["missing", "invalid", "older", "rollback"])
def test_estimate_recovers_without_refetch(db, monkeypatch, failure):
    user = _user(db)
    deck = _deck(db, user.id)
    _add_card(db, user.id, deck, "A")
    _patch_fetch(monkeypatch, {"included": []})
    assert crs.refresh_stale_deck_combos(db) == 1
    row = db.query(DeckCombo).one()
    before = (row.payload, row.computed_at)
    if failure == "missing":
        db.execute(text("DELETE FROM deck_bracket_findings WHERE deck_id=:id"), {"id": deck.id})
        db.execute(text("DELETE FROM deck_bracket_estimates WHERE deck_id=:id"), {"id": deck.id})
    elif failure == "invalid":
        db.execute(
            text("UPDATE deck_bracket_estimates SET floor_bracket=NULL WHERE deck_id=:id"),
            {"id": deck.id},
        )
    else:
        db.execute(
            text("UPDATE deck_bracket_estimates SET generated_at=:t WHERE deck_id=:id"),
            {"id": deck.id, "t": utc_now() - timedelta(days=1)},
        )
    db.commit()

    def no_network(*a, **k):
        pytest.fail("Fresh cache recovery must not use the network")

    monkeypatch.setattr(spellbook, "fetch_deck_combos", no_network)
    original = crs.persist_estimate
    if failure == "rollback":

        def fail(session, deck_id, estimate):
            session.execute(
                text("DELETE FROM deck_bracket_estimates WHERE deck_id=:id"), {"id": deck_id}
            )
            raise RuntimeError("after write")

        monkeypatch.setattr(crs, "persist_estimate", fail)
        assert crs.refresh_stale_deck_combos(db) == 0
        assert db.execute(text("SELECT count(*) FROM deck_bracket_estimates")).scalar() == 1
        monkeypatch.setattr(crs, "persist_estimate", original)
    assert crs.refresh_stale_deck_combos(db) == 1
    assert crs.refresh_stale_deck_combos(db) == 0
    assert (row.payload, row.computed_at) == before


def test_missing_pagination_metadata_is_not_complete(monkeypatch):
    monkeypatch.setattr(
        spellbook.requests, "post", lambda *a, **k: _response({"results": {"included": []}})
    )
    assert spellbook.fetch_deck_combos(["A"], []) is None


def test_page_of_near_matches_does_not_stop_retrieval(monkeypatch):
    first = page([], "?offset=1")
    first["results"]["almost_included"] = [variant("near")]
    responses = iter([first, page([variant("included")])])
    monkeypatch.setattr(spellbook.requests, "post", lambda *a, **k: _response(next(responses)))
    assert spellbook.fetch_deck_combos(["A"], ["B"])["included"][0]["id"] == "included"


def test_transient_request_failure_has_per_deck_cooldown(monkeypatch):
    now = [0]
    calls = []
    monkeypatch.setattr(spellbook.time, "monotonic", lambda: now[0])

    def post(*a, **k):
        calls.append(a)
        if len(calls) == 1:
            raise spellbook.requests.Timeout("timeout")
        return _response(page([], count=0))

    monkeypatch.setattr(spellbook.requests, "post", post)
    assert spellbook.fetch_deck_combos(["A"], []) is None
    assert spellbook.fetch_deck_combos(["A"], []) is None
    assert spellbook.fetch_deck_combos(["B"], []) == {"included": []}
    assert len(calls) == 2
    now[0] = 60
    assert spellbook.fetch_deck_combos(["A"], []) == {"included": []}


def test_combo_commit_survives_estimate_failure_and_other_deck_progresses(db, monkeypatch):
    user = _user(db)
    decks = [_deck(db, user.id) for _ in range(2)]
    for deck in decks:
        _add_card(db, user.id, deck, "A")
    db.commit()
    calls = []
    _patch_fetch(monkeypatch, {"included": []}, calls)
    original = crs.persist_estimate

    def fail_first(session, deck_id, estimate):
        if deck_id == decks[0].id:
            session.execute(text("SELECT invalid_column FROM deck_bracket_estimates"))
        return original(session, deck_id, estimate)

    monkeypatch.setattr(crs, "persist_estimate", fail_first)
    assert crs.refresh_stale_deck_combos(db, limit=1) == 1
    assert crs.refresh_stale_deck_combos(db, limit=1) == 1
    assert db.query(DeckCombo).count() == 2
    monkeypatch.setattr(crs, "persist_estimate", original)
    assert crs.refresh_stale_deck_combos(db, limit=1) == 1
    assert len(calls) == 2
    assert db.execute(text("SELECT count(*) FROM deck_bracket_estimates")).scalar() == 2


def test_reviewed_corpus_integrity_and_snapshot_fingerprint(db, monkeypatch):
    from uuid import UUID

    from app.brackets import shadow
    from app.brackets.evidence import load_evidence

    corpus = load_evidence()
    assert len({c["name"] for c in corpus["cards"]}) == len(corpus["cards"])
    assert len({f["id"] for f in corpus["outcomes"]}) == len(corpus["outcomes"])
    for card in corpus["cards"]:
        UUID(card["oracle_id"])
        assert card["oracle_text"] and card["scryfall_uri"].startswith("https://scryfall.com/")
    for outcome in corpus["outcomes"]:
        assert outcome["classification"] in {
            "infinite",
            "winning",
            "finite",
            "conditional",
            "unknown",
        }
    user = _user(db)
    deck = _deck(db, user.id)
    before = shadow.prepare_evaluation(db, deck.id, user.id)["fingerprint"]
    monkeypatch.setattr(shadow, "load_evidence", lambda: {**corpus, "reviewed_on": "future-review"})
    assert shadow.prepare_evaluation(db, deck.id, user.id)["fingerprint"] != before


def test_trickling_response_hits_deadline_and_closes(monkeypatch):
    now = [0]
    closed = []
    response = _response({})

    def read1(*a, **k):
        now[0] += 31
        return b" "

    response.raw.read1 = read1
    response.close = lambda: closed.append(True)
    monkeypatch.setattr(spellbook.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(spellbook.requests, "post", lambda *a, **k: response)
    assert spellbook.fetch_deck_combos(["A"], []) is None
    assert now[0] == 124 and closed == [True]


def test_http_date_retry_after(monkeypatch):
    from email.utils import format_datetime

    response = _response(
        {}, 503, {"Retry-After": format_datetime(utc_now() + timedelta(minutes=5))}
    )
    monkeypatch.setattr(spellbook.time, "monotonic", lambda: 100)
    monkeypatch.setattr(spellbook.requests, "post", lambda *a, **k: response)
    assert spellbook.fetch_deck_combos(["A"], []) is None
    assert 398 <= spellbook._RATE_LIMIT_UNTIL <= 400


def test_large_result_not_retained_in_memory(monkeypatch):
    monkeypatch.setattr(spellbook, "_CACHE_MAX_BYTES", 1)
    monkeypatch.setattr(spellbook.requests, "post", lambda *a, **k: _response(page([], count=0)))
    assert spellbook.fetch_deck_combos(["A"], []) == {"included": []}
    assert not spellbook._CACHE


@pytest.mark.parametrize("identity", [None, "", " ", 0, ["invalid"]])
def test_single_page_variant_requires_identity(monkeypatch, identity):
    malformed = {**variant("1"), "id": identity}
    monkeypatch.setattr(
        spellbook.requests, "post", lambda *a, **k: _response(page([malformed], count=1))
    )
    assert spellbook.fetch_deck_combos(["A"], ["B"]) is None
    assert not spellbook._CACHE


def wire_page(items=(), near=(), next=None, count=None):
    """Public CamelCaseJSONRenderer + CustomPagination wire contract."""
    return {
        "count": count,
        "next": next,
        "results": {
            "identity": "C",
            "included": list(items),
            "includedByChangingCommanders": [],
            "almostIncluded": list(near),
            "almostIncludedByAddingColors": [],
            "almostIncludedByChangingCommanders": [],
            "almostIncludedByAddingColorsAndChangingCommanders": [],
        },
    }


@pytest.mark.parametrize("count", [None, 1001])
def test_wire_groups_and_uncounted_pagination(monkeypatch, count):
    pages = iter(
        [
            wire_page(
                near=[variant(str(i)) for i in range(1000)],
                next="?limit=1000&offset=1000",
                count=count,
            ),
            wire_page([variant("actual")], count=count),
        ]
    )
    calls = []

    def post(url, **kwargs):
        calls.append(kwargs["json"])
        return _response(next(pages))

    monkeypatch.setattr(spellbook.requests, "post", post)
    result = spellbook.fetch_deck_combos(["A"], ["B"])
    assert [c["id"] for c in result["included"]] == ["actual"]
    assert len(calls) == 2 and calls[0] == calls[1]


def test_uncounted_valid_empty_is_cached(monkeypatch):
    monkeypatch.setattr(spellbook.requests, "post", lambda *a, **k: _response(wire_page()))
    assert spellbook.fetch_deck_combos(["A"], ["B"]) == {"included": []}
    assert spellbook._CACHE


@pytest.mark.parametrize(
    "failure",
    ["missing", "ambiguous", "malformed", "truncated", "early_next", "count_mode_changed"],
)
def test_uncounted_malformed_or_incomplete_pages_never_cache(monkeypatch, failure):
    raw = wire_page()
    if failure == "missing":
        del raw["results"]["almostIncluded"]
    elif failure == "ambiguous":
        raw["results"]["almost_included"] = []
    elif failure == "malformed":
        raw["results"]["almostIncluded"] = None
    elif failure == "truncated":
        raw["results"]["almostIncluded"] = [variant("near")] * 1000
    elif failure == "early_next":
        raw["next"] = "?offset=1"
    responses = [raw]
    if failure == "count_mode_changed":
        responses = [
            wire_page(near=[variant("near")] * 1000, next="?offset=1000"),
            wire_page(count=1000),
        ]
    pages = iter(responses)
    monkeypatch.setattr(spellbook.requests, "post", lambda *a, **k: _response(next(pages)))
    assert spellbook.fetch_deck_combos(["A"], ["B"]) is None
    assert not spellbook._CACHE
