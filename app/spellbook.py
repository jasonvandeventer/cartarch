import time

import requests

_CACHE: dict = {}
_CACHE_TTL = 3600
_COMBO_CACHE_VERSION = 2  # #121: payload gained bracket_tag + mana_value_needed

_API_URL = "https://backend.commanderspellbook.com/find-my-combos/"

# Descriptive UA (the Scryfall v4.6.4 lesson — default python-requests UAs get
# rejected by some API fronts) + a timeout generous enough for 100-card POSTs;
# 10s produced intermittent failures on larger decks in the daemon's cold pass.
_HEADERS = {"User-Agent": "Cartarch/1.0 (+https://cartarch.com)", "Accept": "application/json"}
_TIMEOUT = 30


def fetch_deck_combos(main_names: list[str], commander_names: list[str]) -> dict | None:
    """POST card lists to CommanderSpellbook and return parsed included combos.

    #103 Phase A — returns ``None`` on any network/parse failure so the caller
    (the combo-refresh daemon) can distinguish "Spellbook was unreachable" from
    "this deck genuinely has no combos" and retry next pass instead of
    persisting a wrong empty result."""
    cache_key = (_COMBO_CACHE_VERSION, frozenset(main_names), frozenset(commander_names))
    cached = _CACHE.get(cache_key)
    if cached and time.time() - cached["ts"] < _CACHE_TTL:
        return cached["data"]

    payload = {
        "commanders": [{"card": n} for n in commander_names],
        "main": [{"card": n} for n in main_names],
    }

    try:
        resp = requests.post(_API_URL, json=payload, headers=_HEADERS, timeout=_TIMEOUT)
        resp.raise_for_status()
        raw = resp.json()
    except Exception as exc:
        # Cause visible in the daemon logs (429 vs timeout vs 4xx matter for
        # tuning); the None contract (persist nothing, retry) is unchanged.
        print(f"[spellbook] fetch failed: {exc!r}", flush=True)
        return None

    results = raw.get("results", {})
    deck_set = set(main_names + commander_names)

    included = [_parse_combo(c, deck_set) for c in results.get("included", [])]

    data = {"included": included}
    _CACHE[cache_key] = {"ts": time.time(), "data": data}
    return data


def _parse_combo(combo: dict, deck_set: set) -> dict:
    uses_names = [u["card"]["name"] for u in combo.get("uses", [])]
    produces = [p["feature"]["name"] for p in combo.get("produces", [])]
    return {
        "id": combo.get("id", ""),
        "card_names": uses_names,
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
        "mana_needed": combo.get("manaNeeded", ""),
        "popularity": combo.get("popularity", 0),
    }
