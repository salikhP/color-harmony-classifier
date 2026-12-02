"""Strict opaque sRGB validation and OKLCH / HSL conversion."""

import math
import re
from typing import TypeAlias

from coloraide import Color

ColorInput: TypeAlias = str | tuple[int, int, int] | list[int]
CHROMA_THRESHOLD = 0.01
SATURATION_THRESHOLD = 0.01

_HEX = re.compile(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})\Z")


def normalize_color(color: ColorInput) -> str:
    """Return #RRGGBB from #RGB/#RRGGBB or three integer RGB channels (0–255)."""
    if isinstance(color, str) and _HEX.fullmatch(color):
        digits = color[1:]

        if len(digits) == 3:
            digits = "".join(channel * 2 for channel in digits)

        return f"#{digits.upper()}"

    if isinstance(color, (list, tuple)) and len(color) == 3 and all(
        type(channel) is int and 0 <= channel <= 255 for channel in color
    ):
        return "#" + "".join(f"{channel:02X}" for channel in color)

    raise ValueError("Expected #RGB, #RRGGBB, or three integer RGB channels in [0, 255]")


def rgb_to_oklch(hex_color: ColorInput) -> dict[str, float | None]:
    """Convert opaque sRGB to OKLCH; H is None when C < 0.01 or hue is undefined.

    L is in [0, 1], C is unscaled OKLCH chroma, H is degrees in [0, 360).
    The chroma cutoff is an engineering heuristic.
    """
    lightness, chroma, hue = Color(normalize_color(hex_color)).convert("oklch").coords()

    return {
        "L": lightness,
        "C": chroma,
        "H": hue % 360 if chroma >= CHROMA_THRESHOLD and math.isfinite(hue) else None,
    }


def rgb_to_hsl(hex_color: ColorInput) -> dict[str, float | None]:
    """Convert sRGB to HSL; S/L are fractions and H is an angle in degrees.

    Treat S < 0.01 or nonfinite hue as undefined. This saturation cutoff is
    an engineering heuristic in HSL units, separate from OKLCH chroma.
    """
    hue, saturation, lightness = Color(normalize_color(hex_color)).convert("hsl").coords()

    return {
        "H": hue % 360 if saturation >= SATURATION_THRESHOLD and math.isfinite(hue) else None,
        "S": saturation,
        "L": lightness,
    }


CONVERTERS = {
    "oklch": rgb_to_oklch,
    "hsl": rgb_to_hsl,
}


def validate_color_model(color_model: str) -> None:
    if not isinstance(color_model, str) or color_model not in CONVERTERS:
        raise ValueError("Color model must be 'oklch' or 'hsl'")
