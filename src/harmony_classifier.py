"""Classify exact OKLCH hue angles using explicit angular tolerances."""

import math
from numbers import Real

DEFAULT_TOLERANCE_DEGREES = 5.0
NUMERICAL_EPSILON = 1e-9

# Sorted clockwise gaps, in degrees, including the return to the first hue.
PATTERNS = {
    2: {
        "complementary": (180.0, 180.0),
        "analogous": (30.0, 330.0),
    },
    3: {
        "analogous": (30.0, 30.0, 300.0),
        "triadic": (120.0, 120.0, 120.0),
    },
}


def validate_tolerance(tolerance_degrees: float) -> None:
    """Keep tolerances finite and below 30° so coincident hues cannot match."""
    if (
        isinstance(tolerance_degrees, bool)
        or not isinstance(tolerance_degrees, Real)
        or not math.isfinite(tolerance_degrees)
        or not 0 <= tolerance_degrees < 30
    ):
        raise ValueError("Tolerance must be a finite number in [0, 30) degrees")


def circular_hue_gaps(hues: list[float]) -> list[float]:
    """Return clockwise angular gaps starting at the smallest normalized hue."""
    if not isinstance(hues, (list, tuple)) or len(hues) not in (2, 3):
        raise ValueError("Expected two or three finite hue angles in degrees")

    if any(
        isinstance(hue, bool) or not isinstance(hue, Real) or not math.isfinite(hue)
        for hue in hues
    ):
        raise ValueError("Expected two or three finite hue angles in degrees")

    ordered = sorted(float(hue) % 360 for hue in hues)
    gaps = [right - left for left, right in zip(ordered, ordered[1:])]
    closing_gap = 360 + ordered[0] - ordered[-1]

    return gaps + [closing_gap]


def pattern_deviations(hues: list[float]) -> dict[str, float]:
    """Report the largest gap error for each applicable geometric pattern."""
    gaps = sorted(circular_hue_gaps(hues))
    deviations = {}

    for name, expected_gaps in PATTERNS[len(hues)].items():
        errors = [abs(actual - expected) for actual, expected in zip(gaps, expected_gaps)]
        deviations[name] = max(errors)

    return deviations


def classify_harmony(
    hues: list[float],
    *,
    tolerance_degrees: float = DEFAULT_TOLERANCE_DEGREES,
) -> str:
    """Require every angular gap to match a template within the tolerance.

    Sectors are not used. The 5° default is an explicit engineering choice,
    not a universal definition of harmony. A 1e-9° epsilon absorbs float noise.
    """
    validate_tolerance(tolerance_degrees)
    deviations = pattern_deviations(hues)

    for name, deviation in deviations.items():
        within_tolerance = deviation <= tolerance_degrees
        at_boundary = deviation < 30 and math.isclose(
            deviation, tolerance_degrees, rel_tol=0, abs_tol=NUMERICAL_EPSILON
        )

        if within_tolerance or at_boundary:
            return name

    return "no_matching_pattern"
