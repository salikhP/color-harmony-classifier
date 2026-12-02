"""Public analysis function and JSON command-line interface."""

import argparse
import json

from .color_converter import CONVERTERS, ColorInput, normalize_color, validate_color_model
from .harmony_classifier import (
    DEFAULT_TOLERANCE_DEGREES,
    circular_hue_gaps,
    classify_harmony,
    pattern_deviations,
    validate_tolerance,
)
from .hue_mapper import hue_to_sector


def analyze_harmony(
    colors: list[ColorInput],
    *,
    color_model: str = "oklch",
    tolerance_degrees: float = DEFAULT_TOLERANCE_DEGREES,
) -> dict:
    """Analyze two or three HEX/RGB colors, returning a JSON-safe result.

    Invalid inputs raise ValueError. Undefined hues return cannot_classify,
    with null hue/sector for each affected color and a human-readable reason.
    The chosen color model supplies hue angles to the shared geometric matcher.
    """
    validate_tolerance(tolerance_degrees)
    validate_color_model(color_model)

    if not isinstance(colors, (list, tuple)) or len(colors) not in (2, 3):
        raise ValueError("Expected two or three HEX/RGB colors")

    normalized = []

    for index, color in enumerate(colors, start=1):
        try:
            normalized.append(normalize_color(color))
        except ValueError as error:
            raise ValueError(f"Color {index}: {error}") from error

    convert = CONVERTERS[color_model]
    coordinates = [convert(color) for color in normalized]

    hues = [color["H"] for color in coordinates]

    sectors = [hue_to_sector(hue) if hue is not None else None for hue in hues]

    undefined = [index for index, sector in enumerate(sectors) if sector is None]

    if undefined:
        harmony = "cannot_classify"
        angular_gaps = None
        deviations = None
    else:
        harmony = classify_harmony(hues, tolerance_degrees=tolerance_degrees)
        angular_gaps = circular_hue_gaps(hues)
        deviations = pattern_deviations(hues)

    result = {
        "input_colors": normalized,
        "color_model": color_model,
        "coordinates": coordinates,
        color_model: coordinates,
        "hues": hues,
        "sectors": sectors,
        "harmony_type": harmony,
        "matches_pattern": harmony not in ("no_matching_pattern", "cannot_classify"),
        "angular_gaps_degrees": angular_gaps,
        "pattern_deviations_degrees": deviations,
        "tolerance_degrees": tolerance_degrees,
    }

    if undefined:
        result["undefined_color_indices"] = undefined
        threshold = "OKLCH chroma" if color_model == "oklch" else "HSL saturation"
        result["reason"] = (
            f"Hue is undefined or {threshold} is below 0.01 for color(s): "
            + ", ".join(str(index + 1) for index in undefined)
        )

    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "colors",
        nargs="+",
        metavar="HEX",
        help="Two or three #RGB / #RRGGBB colors (quote # values)",
    )

    parser.add_argument(
        "--color-model",
        choices=tuple(CONVERTERS),
        default="oklch",
        help="Model used for hue conversion and classification (default: oklch)",
    )

    parser.add_argument(
        "--tolerance",
        type=float,
        default=DEFAULT_TOLERANCE_DEGREES,
        metavar="DEGREES",
        help="Maximum error per angular gap (default: 5; range: 0 to less than 30)",
    )

    args = parser.parse_args()

    try:
        result = analyze_harmony(
            args.colors,
            color_model=args.color_model,
            tolerance_degrees=args.tolerance,
        )
    except ValueError as error:
        parser.error(str(error))

    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
