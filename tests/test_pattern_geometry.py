from itertools import permutations

import pytest

from src.harmony_classifier import circular_hue_gaps
from src.pattern_geometry import fit_ideal_pattern


def movement(actual, ideal):
    return abs((actual - ideal + 180) % 360 - 180)


@pytest.mark.parametrize("hues,pattern", [
    ([10, 190], "complementary"),
    ([350, 20], "analogous"),
    ([350, 20, 50], "analogous"),
    ([30, 150, 270], "triadic"),
])
def test_exact_patterns_do_not_move_with_any_color_order(hues, pattern):
    for ordered in permutations(hues):
        ideal = fit_ideal_pattern(list(ordered), pattern)

        assert all(movement(actual, target) < 1e-9 for actual, target in zip(ordered, ideal))


@pytest.mark.parametrize("hues,expected_error", [
    ([0, 130, 240], 5),
    ([359, 121, 239], 1),
    ([0, 150, 210], 30),
])
def test_triad_fit_finds_minimum_worst_color_movement(hues, expected_error):
    for rotation in (0, 19.3, 285.7):
        rotated = [(hue + rotation) % 360 for hue in hues]
        ideal = fit_ideal_pattern(rotated, "triadic")

        assert circular_hue_gaps(ideal) == pytest.approx([120, 120, 120])
        assert max(movement(actual, target) for actual, target in zip(rotated, ideal)) == pytest.approx(expected_error)


def test_unavailable_pattern_is_rejected():
    with pytest.raises(ValueError):
        fit_ideal_pattern([0, 180], "triadic")
