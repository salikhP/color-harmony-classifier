"""Map finite hue angles onto twelve half-open 30-degree sectors."""

import math
from numbers import Real


def hue_to_sector(hue: float) -> int:
    """Normalize hue modulo 360; reject undefined and nonfinite angles."""
    if isinstance(hue, bool) or not isinstance(hue, Real) or not math.isfinite(hue):
        raise ValueError("Hue must be a finite number")

    normalized = hue % 360

    # Modulo may round a very small negative float to exactly 360.
    if normalized == 360:
        normalized = math.nextafter(360.0, 0.0)

    return int(normalized // 30)
