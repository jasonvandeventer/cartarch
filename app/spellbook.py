import json
import math
import time
from collections import Counter
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit

import requests

_CACHE: dict = {}
_CACHE_TTL = 3600
_CACHE_MAX_BYTES = 2 * 1024 * 1024
_CACHE_MAX_ENTRIES = 32
_RETRY_AT: dict = {}
_RATE_LIMIT_UNTIL = 0.0
_MAX_RESPONSE_BYTES = 16 * 1024 * 1024
_COMBO_CACHE_VERSION = 5  # Also retain notable prerequisites and initial card states.

_API_URL = "https://backend.commanderspellbook.com/find-my-combos/"

# Descriptive UA (the Scryfall v4.6.4 lesson — default python-requests UAs get
# rejected by some API fronts) + a timeout generous enough for 100-card POSTs;
# 10s produced intermittent failures on larger decks in the daemon's cold pass.
_HEADERS = {
    "User-Agent": "Cartarch/1.0 (+https://cartarch.com)",
    "Accept": "application/json",
    "Accept-Encoding": "identity",
}
_TIMEOUT = 30
_MAX_PAGES = 20
_MAX_VARIANTS = 20000
_FETCH_DEADLINE = 120
_RESULT_GROUPS = (
    "included",
    "included_by_changing_commanders",
    "almost_included",
    "almost_included_by_adding_colors",
    "almost_included_by_changing_commanders",
    "almost_included_by_adding_colors_and_changing_commanders",
)


def _page_size(results, *, require_all):
    """Count every partition, accepting the upstream camelCase JSON renderer."""
    size = 0
    for group in _RESULT_GROUPS:
        first, *rest = group.split("_")
        camel = first + "".join(word.title() for word in rest)
        keys = {group, camel} & results.keys()
        if len(keys) > 1 or (require_all and not keys):
            raise ValueError("Ambiguous or missing result group")
        values = results[next(iter(keys))] if keys else []
        if not isinstance(values, list) or not all(isinstance(v, dict) for v in values):
            raise ValueError("Malformed result group")
        size += len(values)
    return size


def _next_page(value, processed):
    """Never send deck contents to a server-selected host/path or query override."""
    if not isinstance(value, str) or not value:
        raise ValueError("Invalid continuation")
    target = urlsplit(urljoin(_API_URL, value))
    base = urlsplit(_API_URL)
    if (target.scheme, target.netloc, target.path) != (
        base.scheme,
        base.netloc,
        base.path,
    ) or target.fragment:
        raise ValueError("Unsafe continuation")
    query = parse_qs(target.query, strict_parsing=True)
    if set(query) - {"limit", "offset"} or "offset" not in query:
        raise ValueError("Unexpected continuation parameters")
    if any(len(v) != 1 or not v[0].isascii() or not v[0].isdigit() for v in query.values()):
        raise ValueError("Invalid pagination values")
    offset = int(query["offset"][0])
    limit = int(query.get("limit", ["1000"])[0])
    if offset != processed or offset <= 0 or not 1 <= limit <= 1000:
        raise ValueError("Discontinuous pagination")
    return _API_URL + "?" + urlencode({"limit": limit, "offset": offset})


def fetch_deck_combos(main_names: list[str], commander_names: list[str]) -> dict | None:
    """POST card lists to CommanderSpellbook and return parsed included combos.

    #103 Phase A — returns ``None`` on any network/parse failure so the caller
    (the combo-refresh daemon) can distinguish "Spellbook was unreachable" from
    "this deck genuinely has no combos" and retry next pass instead of
    persisting a wrong empty result."""
    cache_key = (
        _COMBO_CACHE_VERSION,
        tuple(sorted(Counter(main_names).items())),
        tuple(sorted(Counter(commander_names).items())),
    )
    global _RATE_LIMIT_UNTIL
    now = time.monotonic()
    if now < _RATE_LIMIT_UNTIL or now < _RETRY_AT.get(cache_key, 0):
        return None
    cached = _CACHE.get(cache_key)
    if cached and time.time() - cached["ts"] < _CACHE_TTL:
        return cached["data"]

    payload = {
        "commanders": [
            {"card": n, "quantity": q} for n, q in sorted(Counter(commander_names).items())
        ],
        "main": [{"card": n, "quantity": q} for n, q in sorted(Counter(main_names).items())],
    }

    try:
        url, processed, expected_count = _API_URL, 0, None
        page_limit = 1000
        included, seen_ids, visited = [], {}, set()
        started = time.monotonic()
        received = 0
        for _page in range(_MAX_PAGES):
            remaining = _FETCH_DEADLINE - (time.monotonic() - started)
            if remaining <= 0 or url in visited:
                raise ValueError("Pagination budget or cycle")
            visited.add(url)
            resp = requests.post(
                url,
                json=payload,
                headers=_HEADERS,
                timeout=min(_TIMEOUT, remaining),
                allow_redirects=False,
                stream=True,
            )
            try:
                if resp.status_code in (429, 503):
                    delay = 60.0
                    value = resp.headers.get("Retry-After", "")
                    try:
                        delay = float(value)
                    except ValueError:
                        try:
                            delay = (
                                parsedate_to_datetime(value) - datetime.now(UTC)
                            ).total_seconds()
                        except (ValueError, TypeError, OverflowError):
                            pass
                    if not math.isfinite(delay):
                        delay = 60.0
                    _RATE_LIMIT_UNTIL = time.monotonic() + max(60, delay)
                    raise ValueError("Upstream backoff")
                resp.raise_for_status()
                if 300 <= resp.status_code < 400:
                    raise ValueError("Redirect refused")
                body = bytearray()
                # read1 returns available bytes rather than waiting to fill a
                # chunk: a trickling server cannot evade the wall-clock check.
                # Identity encoding avoids unbounded decompression allocations.
                if resp.headers.get("Content-Encoding", "identity") != "identity":
                    raise ValueError("Unexpected content encoding")
                while True:
                    chunk = resp.raw.read1(65536, decode_content=False)
                    received += len(chunk)
                    if (
                        received > _MAX_RESPONSE_BYTES
                        or time.monotonic() - started >= _FETCH_DEADLINE
                    ):
                        raise ValueError("Response budget exceeded")
                    if not chunk:
                        break
                    body.extend(chunk)
                raw = json.loads(body)
            finally:
                resp.close()
            if not isinstance(raw, dict) or "count" not in raw or "next" not in raw:
                raise ValueError("Missing response object")
            results = raw.get("results")
            if not isinstance(results, dict) or not isinstance(results.get("included"), list):
                raise ValueError("Missing included results")
            count = raw.get("count")
            continuation = raw.get("next")
            if count is not None and (type(count) is not int or not 0 <= count <= _MAX_VARIANTS):
                raise ValueError("Invalid variant count")
            if _page > 0 and count != expected_count:
                raise ValueError("Variant count changed during pagination")
            expected_count = count
            size = _page_size(results, require_all=count is None)
            # CustomPagination omits the expensive count query by default. In
            # that mode a full page always has a continuation, including when
            # the next page will be empty. Do not accept a truncated full page.
            if count is None and (
                size > page_limit or (continuation is None) != (size < page_limit)
            ):
                raise ValueError("Inconsistent uncounted pagination")
            processed += size
            if processed > _MAX_VARIANTS:
                raise ValueError("Variant budget exceeded")
            for variant in results["included"]:
                parsed = _parse_combo(variant, set(main_names + commander_names))
                key = parsed["id"]
                if key in seen_ids:
                    if seen_ids[key] != parsed:
                        raise ValueError("Conflicting duplicate variant")
                    continue
                seen_ids[key] = parsed
                included.append(parsed)
            if continuation is None:
                if expected_count is not None and expected_count != processed:
                    raise ValueError("Incomplete variant collection")
                break
            url = _next_page(continuation, processed)
            page_limit = int(parse_qs(urlsplit(url).query)["limit"][0])
        else:
            raise ValueError("Page budget exceeded")
        data = {"included": included}
        if not valid_combo_payload(data, Counter(main_names + commander_names)):
            raise ValueError("Malformed combo evidence")
    except Exception as exc:
        # Cause visible in the daemon logs (429 vs timeout vs 4xx matter for
        # tuning); the None contract (persist nothing, retry) is unchanged.
        if len(_RETRY_AT) >= 128:
            _RETRY_AT.pop(next(iter(_RETRY_AT)))
        _RETRY_AT[cache_key] = time.monotonic() + 60
        print(f"[spellbook] fetch failed: {type(exc).__name__}", flush=True)
        return None

    size = len(json.dumps(data).encode())
    _CACHE.pop(cache_key, None)
    while _CACHE and (
        len(_CACHE) >= _CACHE_MAX_ENTRIES
        or sum(c["size"] for c in _CACHE.values()) + size > _CACHE_MAX_BYTES
    ):
        _CACHE.pop(next(iter(_CACHE)))
    if size <= _CACHE_MAX_BYTES:
        _CACHE[cache_key] = {"ts": time.time(), "data": data, "size": size}
    _RETRY_AT.pop(cache_key, None)
    return data


def _parse_combo(combo: dict, deck_set: set) -> dict:
    if (
        not isinstance(combo, dict)
        or not isinstance(combo.get("id"), str)
        or not combo["id"].strip()
        or not isinstance(combo.get("uses"), list)
        or not isinstance(combo.get("produces"), list)
    ):
        raise ValueError("Missing combo cards or outcomes")
    uses_names = [u["card"]["name"] for u in combo["uses"]]
    if not set(uses_names) <= deck_set:
        raise ValueError("Included combo contains cards outside this deck")
    produces = [p["feature"]["name"] for p in combo["produces"]]
    return {
        "id": combo.get("id", ""),
        "card_names": uses_names,
        "card_quantities": {u["card"]["name"]: u.get("quantity", 1) for u in combo["uses"]},
        "requires_templates": bool(combo.get("requires")),
        # #121 — floor inputs. bracket_tag is Spellbook's own bracket
        # annotation (R=Ruthless, S=Spicy, P=Powerful, O=Oddball, C=Core,
        # E=Exhibition, B=Banned); mana_value_needed is the combined mana
        # value to execute the line. Older persisted payloads lack both —
        # the floor's earliness check falls back to the combined-MV proxy.
        "bracket_tag": combo.get("bracketTag") or None,
        "mana_value_needed": combo.get("manaValueNeeded"),
        "owned": [n for n in uses_names if n in deck_set],
        "missing": [],
        "description": combo.get("description", "").strip(),
        "results": produces,
        "prerequisites": combo.get("easyPrerequisites", "").strip(),
        "notable_prerequisites": combo.get("notablePrerequisites", "").strip()
        if "notablePrerequisites" in combo
        else None,
        "card_states": [
            {
                "card": u["card"]["name"],
                "zones": u.get("zoneLocations", []),
                "battlefield": u.get("battlefieldCardState", ""),
                "graveyard": u.get("graveyardCardState", ""),
                "exile": u.get("exileCardState", ""),
                "library": u.get("libraryCardState", ""),
                "commander": u.get("mustBeCommander", False),
            }
            for u in combo["uses"]
        ]
        if all("zoneLocations" in u for u in combo["uses"])
        else None,
        "mana_needed": combo.get("manaNeeded", ""),
        "popularity": combo.get("popularity", 0),
    }


def valid_combo_payload(payload: object, available: dict | None = None) -> bool:
    """Validate normalized cache data before any consumer treats it as evidence."""
    if not isinstance(payload, dict) or not isinstance(payload.get("included"), list):
        return False
    for combo in payload["included"]:
        if not isinstance(combo, dict):
            return False
        names, outcomes = combo.get("card_names"), combo.get("results")
        if (
            not isinstance(names, list)
            or not names
            or not all(isinstance(n, str) and n.strip() for n in names)
        ):
            return False
        if len({n.casefold() for n in names}) != len(names):
            return False
        if not isinstance(outcomes, list) or not all(
            isinstance(o, str) and o.strip() for o in outcomes
        ):
            return False
        for key in ("description", "prerequisites", "mana_needed"):
            if key in combo and not isinstance(combo[key], str):
                return False
        notable = combo.get("notable_prerequisites")
        if notable is not None and not isinstance(notable, str):
            return False
        states = combo.get("card_states")
        if states is not None:
            if not isinstance(states, list) or len(states) != len(names):
                return False
            if any(
                not isinstance(s, dict)
                or s.get("card") != name
                or not isinstance(s.get("zones"), list)
                or not all(
                    isinstance(z, str) and z in {"H", "B", "G", "E", "L", "C"} for z in s["zones"]
                )
                or any(
                    not isinstance(s.get(k), str)
                    for k in ("battlefield", "graveyard", "exile", "library")
                )
                or type(s.get("commander")) is not bool
                for s, name in zip(states, names, strict=True)
            ):
                return False
        quantities = combo.get("card_quantities")
        if "card_quantities" in combo and (
            not isinstance(quantities, dict)
            or set(quantities) != set(names)
            or not all(type(q) is int and q > 0 for q in quantities.values())
        ):
            return False
        if "requires_templates" in combo and type(combo["requires_templates"]) is not bool:
            return False
        if available is not None:
            required = quantities or {name: 1 for name in names}
            if any(available.get(name, 0) < quantity for name, quantity in required.items()):
                return False
    return True


def parse_cached_combos(raw: str) -> dict | None:
    try:
        payload = json.loads(raw)
    except (ValueError, TypeError):
        return None
    return payload if valid_combo_payload(payload) else None
