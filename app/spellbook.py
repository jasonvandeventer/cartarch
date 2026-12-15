import json
import time
from collections import Counter

import requests

_CACHE: dict = {}
_CACHE_TTL = 3600
_COMBO_CACHE_VERSION = 3  # Canonical quantities and validated response structure.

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
    cache_key = (
        _COMBO_CACHE_VERSION,
        tuple(sorted(Counter(main_names).items())),
        tuple(sorted(Counter(commander_names).items())),
    )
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
        resp = requests.post(_API_URL, json=payload, headers=_HEADERS, timeout=_TIMEOUT)
        resp.raise_for_status()
        raw = resp.json()
        # shortcut: reject partial pages; add pagination before supporting >1000 variants.
        if not isinstance(raw, dict) or raw.get("next"):
            raise ValueError("Missing response object or incomplete paginated response")
        results = raw.get("results")
        if not isinstance(results, dict) or not isinstance(results.get("included"), list):
            raise ValueError("Missing included results")
        deck_set = set(main_names + commander_names)
        included = [_parse_combo(c, deck_set) for c in results["included"]]
        data = {"included": included}
        if not valid_combo_payload(data, Counter(main_names + commander_names)):
            raise ValueError("Malformed combo evidence")
    except Exception as exc:
        # Cause visible in the daemon logs (429 vs timeout vs 4xx matter for
        # tuning); the None contract (persist nothing, retry) is unchanged.
        print(f"[spellbook] fetch failed: {exc!r}", flush=True)
        return None

    _CACHE[cache_key] = {"ts": time.time(), "data": data}
    return data


def _parse_combo(combo: dict, deck_set: set) -> dict:
    if (
        not isinstance(combo, dict)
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
