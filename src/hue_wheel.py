"""SVG hue wheels in the selected color model, with optional overlays."""

import math
from functools import lru_cache

from coloraide import Color

from .color_converter import normalize_color, validate_color_model
from .pattern_geometry import fit_ideal_pattern

RING_LIGHTNESS = 0.73
CHROMA_SEARCH_STEPS = 24
MARKER_RADIUS = (158 + 205) / 2


def ring_color(hue: float, color_model: str = "oklch") -> Color:
    """Return a background color at this hue in the selected model.

    HSL uses S=1 and L=0.5. OKLCH uses a fixed lightness and binary search
    for the sRGB chroma boundary, without clipping or hue-changing mapping.
    """
    validate_color_model(color_model)

    if color_model == "hsl":
        return Color("hsl", [hue, 1.0, 0.5])

    minimum_chroma = 0.0
    maximum_chroma = 1.0

    for _ in range(CHROMA_SEARCH_STEPS):
        candidate_chroma = (minimum_chroma + maximum_chroma) / 2
        candidate = Color("oklch", [RING_LIGHTNESS, candidate_chroma, hue])

        if candidate.in_gamut("srgb", tolerance=0):
            minimum_chroma = candidate_chroma
        else:
            maximum_chroma = candidate_chroma

    return Color("oklch", [RING_LIGHTNESS, minimum_chroma, hue])


@lru_cache(maxsize=2)
def _ring_colors(color_model: str = "oklch") -> tuple[str, ...]:
    """Cache the fixed background independently of the submitted palette."""
    return tuple(
        ring_color(hue + 0.5, color_model).convert("srgb").to_string(hex=True, fit=False)
        for hue in range(360)
    )


def _point(hue: float, radius: float) -> tuple[float, float]:
    angle = math.radians(hue - 90)

    return 300 + radius * math.cos(angle), 300 + radius * math.sin(angle)


def _gap_annotations(hues: list[float]) -> str:
    """Draw clockwise measurement arcs and keep numeric labels apart."""
    ordered = sorted((hue, index + 1) for index, hue in enumerate(hues))
    labels = []
    arcs = ['<g id="angular-gaps" fill="none" stroke="#64748B" stroke-width="1.5">']
    occupied = []

    for index, (hue, color_number) in enumerate(ordered):
        next_hue, next_number = ordered[(index + 1) % len(ordered)]
        gap = next_hue - hue if index < len(ordered) - 1 else 360 + next_hue - hue
        midpoint = hue + gap / 2
        start, middle, end = [_point(angle, 112) for angle in (hue, midpoint, hue + gap)]

        arcs.append(
            f'<path d="M {start[0]:.2f} {start[1]:.2f} '
            f'A 112 112 0 0 1 {middle[0]:.2f} {middle[1]:.2f} '
            f'A 112 112 0 0 1 {end[0]:.2f} {end[1]:.2f}">'
            f'<title>Color {color_number} to {next_number}: {gap:.2f}° clockwise</title></path>'
        )

        tick_start, tick_end = _point(hue, 107), _point(hue, 117)
        arcs.append(
            f'<path d="M {tick_start[0]:.2f} {tick_start[1]:.2f} '
            f'L {tick_end[0]:.2f} {tick_end[1]:.2f}"/>'
        )

        for radius in (92, 65, 119, 38, 146):
            x, y = _point(midpoint, radius)
            labels_do_not_overlap = all(
                abs(x - previous_x) >= 66 or abs(y - previous_y) >= 24
                for previous_x, previous_y in occupied
            )

            if labels_do_not_overlap:
                break

        occupied.append((x, y))
        labels.append(
            f'<g><rect x="{x-32:.2f}" y="{y-11:.2f}" width="64" height="22" '
            'rx="6" fill="#FFFFFF" stroke="#CBD5E1"/>'
            f'<text x="{x:.2f}" y="{y:.2f}" dy=".35em" '
            f'font-size="12" fill="#334155">{gap:.2f}°</text></g>'
        )

    return "".join(arcs) + '</g><g id="angular-gap-labels">' + "".join(labels) + '</g>'


def _ideal_overlay(hues: list[float], pattern: str) -> str:
    ideal_hues = fit_ideal_pattern(hues, pattern)
    ideal_points = [_point(hue, MARKER_RADIUS) for hue in ideal_hues]
    points = " ".join(f"{x:.2f},{y:.2f}" for x, y in ideal_points)
    shape = "polygon" if len(hues) == 3 else "polyline"
    svg = [
        f'<g id="ideal-pattern" aria-label="Ideal {pattern} pattern">',
        f'<{shape} points="{points}" fill="none" stroke="#7C3AED" '
        'stroke-width="6" stroke-dasharray="7 6"/>',
    ]

    for index, hue in enumerate(ideal_hues, start=1):
        x, y = _point(hue, MARKER_RADIUS)
        svg.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="9" fill="#FFFFFF" '
            f'stroke="#7C3AED" stroke-width="2"><title>Ideal color {index}: {hue:.2f}°</title></circle>'
        )

    return "".join(svg) + '</g>'


def render_hue_wheel(
    result: dict,
    *,
    show_gaps: bool = False,
    ideal_pattern: str | None = None,
) -> str:
    """Draw the selected model's hue wheel, with exact-angle markers.

    Hue increases clockwise from the top. All markers share the mid-ring
    radius, so only their angle changes with the submitted color.
    """
    color_model = result["color_model"]
    model_label = color_model.upper()

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600" '
        f'role="img" aria-label="{model_label} hue wheel: 12 sectors and selected colors">',
        '<rect width="600" height="600" rx="24" fill="#F8FAFC"/>',
        '<g font-family="Arial, sans-serif" text-anchor="middle">',
    ]

    for hue, fill in enumerate(_ring_colors(color_model)):
        # Small overlap prevents seams between adjacent wedges at screen resolution.
        p1, p2 = _point(hue, 205), _point(hue + 1.2, 205)
        p3, p4 = _point(hue + 1.2, 158), _point(hue, 158)

        svg.append(
            f'<path d="M {p1[0]:.3f} {p1[1]:.3f} A 205 205 0 0 1 {p2[0]:.3f} {p2[1]:.3f} '
            f'L {p3[0]:.3f} {p3[1]:.3f} A 158 158 0 0 0 {p4[0]:.3f} {p4[1]:.3f} Z" fill="{fill}"/>'
        )

    for sector in range(12):
        hue = sector * 30
        start, end = _point(hue, 151), _point(hue, 212)
        degrees, number = _point(hue, 245), _point(hue + 15, 132)

        svg.extend([
            f'<path d="M {start[0]:.2f} {start[1]:.2f} L {end[0]:.2f} {end[1]:.2f}" '
            'stroke="#FFFFFF" stroke-width="2"/>',
            f'<text x="{degrees[0]:.2f}" y="{degrees[1]:.2f}" dy=".35em" '
            f'font-size="16" fill="#475569">{hue}°</text>',
            f'<text x="{number[0]:.2f}" y="{number[1]:.2f}" dy=".35em" '
            f'font-size="15" fill="#64748B">{sector}</text>',
        ])

    all_hues_defined = all(hue is not None for hue in result["hues"])

    if ideal_pattern is not None and all_hues_defined:
        svg.append(_ideal_overlay(result["hues"], ideal_pattern))

    marker_points = [
        _point(hue, MARKER_RADIUS)
        for hue in result["hues"]
        if hue is not None
    ]

    if len(marker_points) >= 2:
        # Draw behind the squares so line ends meet their centers cleanly.
        points = " ".join(f"{x:.2f},{y:.2f}" for x, y in marker_points)
        shape = "polygon" if len(marker_points) == 3 else "polyline"

        svg.append(
            f'<{shape} id="palette-connections" points="{points}" '
            'fill="none" stroke="#334155" stroke-width="2.5" '
            'stroke-linejoin="round" stroke-linecap="round"/>'
        )

    if show_gaps and all_hues_defined:
        svg.append(_gap_annotations(result["hues"]))

    # Keep the center clear: a complementary connection passes through it.
    svg.append(
        '<text x="300" y="581" font-size="17" fill="#64748B">'
        f'Hue · {model_label} · 12 sectors of 30°</text>'
    )

    for index, (color, hue) in enumerate(
        zip(result["input_colors"], result["hues"]), start=1
    ):
        if hue is None:
            continue

        color = normalize_color(color)
        x, y = _point(hue, MARKER_RADIUS)
        luminance = Color(color).luminance()
        dark_contrast = (luminance + 0.05) / 0.05
        light_contrast = 1.05 / (luminance + 0.05)
        text_color = "#000000" if dark_contrast > light_contrast else "#FFFFFF"

        svg.extend([
            f'<g><title>Color {index}: {color}, Hue {hue:.2f}°</title>',
            f'<rect x="{x-14:.2f}" y="{y-14:.2f}" width="28" height="28" rx="5" '
            f'fill="{color}" stroke="#FFFFFF" stroke-width="5"/>',
            f'<rect x="{x-14:.2f}" y="{y-14:.2f}" width="28" height="28" rx="5" '
            'fill="none" stroke="#0F172A" stroke-width="1.5"/>',
            f'<text x="{x:.2f}" y="{y:.2f}" dy=".35em" font-size="15" '
            f'font-weight="700" fill="{text_color}">{index}</text></g>',
        ])

    svg.append('</g></svg>')

    return "".join(svg)
