"""Fit ideal hue geometry for optional wheel overlays."""

import math
from itertools import permutations

from .harmony_classifier import circular_hue_gaps

IDEAL_HUES = {
    2: {"complementary": (0.0, 180.0), "analogous": (0.0, 30.0)},
    3: {"analogous": (0.0, 30.0, 60.0), "triadic": (0.0, 120.0, 240.0)},
}


def fit_ideal_pattern(hues: list[float], pattern: str) -> list[float]:
    """Minimize the largest circular movement of any color to the ideal template.

    Try all assignments. For each, the best common rotation is the midpoint
    of the smallest circular arc containing the required rotations. Return
    ideal hues in input order. This visual fit never changes classification.
    """
    circular_hue_gaps(hues)  # Validate count and finite angles.

    if pattern not in IDEAL_HUES[len(hues)]:
        raise ValueError("Pattern is not available for this palette size")

    best_score = (math.inf, math.inf)
    best_hues = []

    for template in permutations(IDEAL_HUES[len(hues)][pattern]):
        rotations = sorted((hue - target) % 360 for hue, target in zip(hues, template))
        gaps = circular_hue_gaps(rotations)
        largest_gap_index = max(range(len(gaps)), key=gaps.__getitem__)
        arc_start = rotations[(largest_gap_index + 1) % len(rotations)]
        arc_span = 360 - gaps[largest_gap_index]
        rotation = (arc_start + arc_span / 2) % 360

        ideal = [(target + rotation) % 360 for target in template]
        errors = [abs((actual - target + 180) % 360 - 180) for actual, target in zip(hues, ideal)]
        score = (max(errors), sum(error * error for error in errors))

        if score < best_score:
            best_score = score
            best_hues = ideal

    return best_hues
