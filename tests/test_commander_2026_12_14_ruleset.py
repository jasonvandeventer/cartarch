"""Regression contract for the December 14, 2026 official Commander data."""

import json
from pathlib import Path

import pytest

RULESET_PATH = (
    Path(__file__).resolve().parents[1] / "app" / "data" / "commander" / "2026-12-14.json"
)


@pytest.fixture
def ruleset():
    return json.loads(RULESET_PATH.read_text(encoding="utf-8"))


EXPECTED_CATEGORIES = {
    "disruption": {
        "Aura Shards",
        "Braids, Cabal Minion",
        "Cyclonic Rift",
        "Drannith Magistrate",
        "Farewell",
        "Fierce Guardianship",
        "Force of Will",
        "Glacial Chasm",
        "Grand Arbiter Augustin IV",
        "Humility",
        "Narset, Parter of Veils",
        "Notion Thief",
        "Opposition Agent",
        "Orcish Bowmasters",
        "Teferi's Protection",
        "Tergrid, God of Fright",
        "The Tabernacle at Pendrell Vale",
    },
    "tutors": {
        "Crop Rotation",
        "Demonic Consultation",
        "Demonic Tutor",
        "Enlightened Tutor",
        "Entomb",
        "Gamble",
        "Gifts Ungiven",
        "Imperial Seal",
        "Intuition",
        "Mystical Tutor",
        "Natural Order",
        "Survival of the Fittest",
        "Tainted Pact",
        "Vampiric Tutor",
        "Worldly Tutor",
    },
    "resource_advantage": {
        "Bolas's Citadel",
        "Field of the Dead",
        "Griselbrand",
        "Jeska's Will",
        "Mana Drain",
        "Necropotence",
        "Rhystic Study",
        "Seedborn Muse",
        "Smothering Tithe",
        "Sylvan Primordial",
        "The One Ring",
    },
    "permanent_fast_mana": {
        "Ancient Tomb",
        "Chrome Mox",
        "Gaea's Cradle",
        "Gemstone Caverns",
        "Grim Monolith",
        "Lion's Eye Diamond",
        "Mana Vault",
        "Mishra's Workshop",
        "Mox Amber",
        "Mox Diamond",
        "Mox Opal",
        "Serra's Sanctum",
    },
    "combo_pieces": {
        "Ad Nauseam",
        "Displacer Kitten",
        "Thassa's Oracle",
        "Underworld Breach",
    },
}


def test_official_categories_and_unique_membership(ruleset):
    categories = ruleset["game_changers"]
    assert {key: set(names) for key, names in categories.items()} == EXPECTED_CATEGORIES
    names = [name for group in categories.values() for name in group]
    assert len(names) == len(set(names)) == 59
    assert "Sol Ring" not in names


def test_ruleset_identity(ruleset):
    assert ruleset["schema_version"] == 1
    assert ruleset["ruleset_id"] == "2026-12-14"
    assert ruleset["game_changer_list_version"] == "2026-12-14"
    assert ruleset["source"] == (
        "https://magic.wizards.com/en/news/announcements/"
        "commander-brackets-beta-update-december-14-2026"
    )


@pytest.mark.parametrize(
    ("number", "name", "gc", "fast", "combos", "turns", "mld", "setup"),
    [
        (1, "Exhibition", 0, 0, False, False, False, 9),
        (2, "Battlecruiser", 0, 0, False, False, False, 8),
        (3, "Clash", 3, 0, False, False, False, 7),
        (4, "High-Power", 6, 3, True, True, False, 5),
        (5, "Unlimited", None, None, True, True, True, None),
    ],
)
def test_bracket_policy(ruleset, number, name, gc, fast, combos, turns, mld, setup):
    tiers = ruleset["brackets"]
    assert [tier["bracket"] for tier in tiers] == [1, 2, 3, 4, 5]
    assert tiers[number - 1] == {
        "bracket": number,
        "name": name,
        "max_game_changers": gc,
        "max_permanent_fast_mana_game_changers": fast,
        "allows_intentional_two_card_combos": combos,
        "allows_intended_multiple_extra_turns": turns,
        "allows_mass_land_denial": mld,
        "approximate_setup_turns_before_losing": setup,
    }


def test_list_changes_and_unbans(ruleset):
    added = {
        "Griselbrand",
        "Sylvan Primordial",
        "Entomb",
        "Demonic Consultation",
        "Tainted Pact",
        "Displacer Kitten",
        "Mana Drain",
        "Mox Opal",
        "Mox Amber",
        "Gemstone Caverns",
    }
    removed = {"Biorhythm", "Coalition Victory", "Consecrated Sphinx", "Panoptic Mirror"}
    assert len(ruleset["added"]) == 10
    assert len(ruleset["removed"]) == 4
    assert set(ruleset["added"]) == added
    assert set(ruleset["removed"]) == removed
    assert set(ruleset["unbanned"]) == {"Griselbrand", "Sylvan Primordial"}
    names = set().union(*EXPECTED_CATEGORIES.values())
    assert added <= names
    assert not removed & names
