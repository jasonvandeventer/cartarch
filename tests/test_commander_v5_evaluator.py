"""Pure evaluator boundary tests; legacy estimator remains unchanged."""

import pytest

from app.brackets.evaluator import evaluate

NORMAL = [
    "Rhystic Study",
    "Demonic Tutor",
    "Mana Drain",
    "Entomb",
    "Griselbrand",
    "Sylvan Primordial",
    "The One Ring",
]
FAST = ["Ancient Tomb", "Chrome Mox", "Mox Amber", "Mox Opal"]


@pytest.mark.parametrize(
    ("names", "floor"),
    [
        ([], 2),
        (["Sol Ring"], 2),
        (NORMAL[:1], 3),
        (NORMAL[:3], 3),
        (NORMAL[:4], 4),
        (NORMAL[:6], 4),
        (NORMAL, 5),
        (FAST[:1], 4),
        (FAST[:3] + NORMAL[:3], 4),
        (FAST + NORMAL[:2], 5),
        (["Coalition Victory", "Panoptic Mirror", "Consecrated Sphinx", "Biorhythm"], 2),
        (["ancient tomb", "Ancient Tomb"], 4),
    ],
)
def test_thresholds(names, floor):
    assert evaluate(names).floor == floor


def test_intent_unknown_is_not_verified_violation():
    result = evaluate([], detected_two_card_combos=["A + B"], evidence_complete=True)
    assert result.floor == 2
    assert not result.complete
    assert result.findings[0].code == "combo_intent_review"


def test_intent_confirmed():
    assert evaluate([], combo_intent=True).floor == 4
    assert evaluate([], extra_turn_intent=True).floor == 4


def test_single_extra_turn_without_recurrence_intent():
    assert evaluate(["Time Warp"], extra_turn_intent=False).floor == 2


def test_confirmed_mass_land_denial():
    assert evaluate(["Armageddon"], mass_land_denial=["Armageddon"]).floor == 5


def test_untracked_deck():
    result = evaluate([], contents_tracked=False)
    assert result.floor is None
    assert not result.complete


def test_missing_evidence_is_not_complete():
    assert not evaluate([]).complete
    assert not evaluate([], evidence_complete=True).complete
    assert evaluate(
        [],
        evidence_complete=True,
        combo_intent=False,
        extra_turn_intent=False,
        land_denial_intent=False,
    ).complete


def test_category_counts_are_unique():
    result = evaluate(["Ancient Tomb", "ancient tomb", "Mana Drain", "Sol Ring"])
    assert result.game_changers == ("Ancient Tomb", "Mana Drain")
    assert result.permanent_fast_mana == ("Ancient Tomb",)
