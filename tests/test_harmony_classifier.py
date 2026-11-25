import math
from itertools import permutations

import pytest

from src.harmony_classifier import circular_hue_gaps, classify_harmony, pattern_deviations


@pytest.mark.parametrize("hues,expected", [
    ([0, 180], "complementary"),
    ([350, 170], "complementary"),
    ([0, 30], "analogous"),
    ([350, 20], "analogous"),
    ([0, 0], "no_matching_pattern"),
    ([0, 120], "no_matching_pattern"),
    ([0, 0, 0], "no_matching_pattern"),
    ([0, 30, 60], "analogous"),
    ([350, 20, 50], "analogous"),
    ([0, 120, 240], "triadic"),
    ([29.924243, 150.060603, 269.769766], "triadic"),
    ([0, 150, 210], "no_matching_pattern"),
    ([0, 0, 180], "no_matching_pattern"),
    ([0, 180, 270], "no_matching_pattern"),
    ([0, 0, 30], "no_matching_pattern"),
])
def test_patterns(hues, expected):
    assert classify_harmony(hues) == expected


@pytest.mark.parametrize("hues", [
    [0, 180], [0, 30], [0, 120, 240], [0, 30, 60],
    [29.924243, 150.060603, 269.769766], [0, 150, 210],
    [10, 44, 78], [0, 176],
])
def test_arbitrary_rotations_and_permutations_preserve_result(hues):
    expected = classify_harmony(hues)

    for rotation in [0.01, 0.3, 17.8, 29.9999, 30, 119.7, 270.1, 359.999, -720.3]:
        rotated = [(hue + rotation) % 360 for hue in hues]

        for reordered in permutations(rotated):
            assert classify_harmony(list(reordered)) == expected
            assert sum(circular_hue_gaps(list(reordered))) == pytest.approx(360)


@pytest.mark.parametrize("hues,expected", [
    ([0, 175], "complementary"),
    ([0, 185], "complementary"),
    ([0, 174.999999], "no_matching_pattern"),
    ([0, 185.000001], "no_matching_pattern"),
    ([0, 25], "analogous"),
    ([0, 35], "analogous"),
    ([0, 24.999999], "no_matching_pattern"),
    ([0, 35.000001], "no_matching_pattern"),
    ([0, 125, 240], "triadic"),
    ([0, 125.000001, 240], "no_matching_pattern"),
    ([0, 115, 240], "triadic"),
    ([0, 114.999999, 240], "no_matching_pattern"),
    ([0, 32.5, 65], "analogous"),
    ([0, 32.5, 65.000001], "no_matching_pattern"),
    ([0, 34, 68], "no_matching_pattern"),
])
def test_every_gap_including_closing_gap_must_meet_tolerance(hues, expected):
    assert classify_harmony(hues) == expected


def test_normalization_and_exact_mode():
    assert classify_harmony([-10, 110, 590], tolerance_degrees=0) == "triadic"
    assert classify_harmony([0, 120.1, 240], tolerance_degrees=0) == "no_matching_pattern"
    assert classify_harmony([0, 120.1, 240], tolerance_degrees=0.2) == "triadic"


def test_pattern_deviation_is_worst_gap_error():
    errors = pattern_deviations([0, 122, 239])

    assert errors["triadic"] == pytest.approx(3)


def test_float_epsilon_cannot_turn_identical_hues_into_analogous():
    tolerance = math.nextafter(30.0, 0.0)

    assert classify_harmony([0, 0], tolerance_degrees=tolerance) == "no_matching_pattern"


@pytest.mark.parametrize("hues", [
    [], [0], [0, 1, 2, 3], [None, 0], [False, 1], ["0", 180],
    [float("nan"), 120, 240], [0, float("inf")], [0, -float("inf")], "012", None,
])
def test_invalid_hues(hues):
    with pytest.raises(ValueError):
        classify_harmony(hues)


@pytest.mark.parametrize("tolerance", [-1, 30, 100, True, None, "5", float("nan"), float("inf")])
def test_invalid_tolerance(tolerance):
    with pytest.raises(ValueError):
        classify_harmony([0, 180], tolerance_degrees=tolerance)
