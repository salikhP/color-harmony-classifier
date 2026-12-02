"""Streamlit interface for two- and three-color harmony analysis."""

import json
import math
from pathlib import Path

import streamlit as st

from src.color_converter import CONVERTERS
from src.harmony_classifier import DEFAULT_TOLERANCE_DEGREES
from src.hue_wheel import render_hue_wheel
from src.main import analyze_harmony
from src.pattern_geometry import IDEAL_HUES

DEFAULT_COLORS = ("#E74C3C", "#2ECC71", "#3498DB")

LABELS = {
    "complementary": "Complementary",
    "analogous": "Analogous",
    "triadic": "Triadic",
    "no_matching_pattern": "No matching pattern",
    "cannot_classify": "Cannot classify",
}

EXPLANATIONS = {
    "complementary": "The two hue angles are approximately 180° apart.",
    "analogous": "The hues follow a neighboring-tone pattern with approximately 30° steps.",
    "triadic": "The three hue angles are approximately 120° apart around the wheel.",
}


def show_conclusion(result: dict, *, show_closest: bool = False) -> None:
    """Explain the classification using the exact angular measurements."""
    st.subheader("Result")

    harmony_type = result["harmony_type"]
    title = LABELS[harmony_type]

    if harmony_type == "cannot_classify":
        positions = ", ".join(str(i + 1) for i in result["undefined_color_indices"])

        st.warning(title)
        st.write(
            f"Color(s) {positions} have undefined hue because they are too close to neutral. "
            "Every color needs a defined hue to classify the palette."
        )
        return

    tolerance = result["tolerance_degrees"]

    if result["matches_pattern"]:
        st.success(title)
        st.write(EXPLANATIONS[harmony_type])
    else:
        checked_patterns = (
            "the complementary or analogous pattern"
            if len(result["input_colors"]) == 2
            else "the analogous or triadic pattern"
        )

        st.info(title)
        st.write(f"The hue angles do not match {checked_patterns} within the ±{tolerance:g}° tolerance.")

    model_label = result["color_model"].upper()
    st.caption(f"Based on exact {model_label} hue angles, with a ±{tolerance:g}° tolerance per gap.")

    if show_closest:
        errors = result["pattern_deviations_degrees"]
        smallest_error = min(errors.values())
        closest = [
            name for name, error in errors.items()
            if math.isclose(error, smallest_error, abs_tol=1e-9, rel_tol=0)
        ]
        names = ", ".join(LABELS[name] for name in closest)
        label = "Closest patterns (tie)" if len(closest) > 1 else "Closest pattern"

        st.write(f"{label}: {names}")
        st.caption(f"Maximum gap error: {smallest_error:.2f}° · Allowed: {tolerance:g}°")

        if not result["matches_pattern"]:
            st.caption("This is the nearest template, not a match within the selected tolerance.")

    with st.expander("Calculation details"):
        gaps_text = ", ".join(f"{gap:.2f}°" for gap in result["angular_gaps_degrees"])

        st.write(f"Angular gaps around the wheel: {gaps_text}.")
        st.caption("Gaps are measured clockwise from the smallest hue, including the return to the first.")

        for name, deviation in result["pattern_deviations_degrees"].items():
            st.write(
                f"{LABELS[name]} — maximum gap error: {deviation:.2f}° "
                f"(allowed: {tolerance:g}°)."
            )

        st.caption(
            "Maximum gap error is the largest difference between a measured gap and its ideal value. "
            "A pattern matches only when this error is within the selected tolerance. "
            "Sector indices are visual guides only "
            "and do not affect the result."
        )


def show_color_details(result: dict) -> None:
    """Display one card per submitted color, in the original order."""
    columns = st.columns(len(result["input_colors"]))
    color_details = zip(
        columns,
        result["input_colors"],
        result["coordinates"],
        result["sectors"],
    )

    for index, (column, color, coords, sector) in enumerate(color_details, start=1):
        with column:
            # Colors are validated and normalized to #RRGGBB before rendering.
            st.markdown(
                f'<div style="height:64px;background:{color};border-radius:8px" '
                f'role="img" aria-label="Color {color}"></div>',
                unsafe_allow_html=True,
            )

            st.write(color)
            st.caption(f"Color {index}")

            hue_text = f"{coords['H']:.2f}°" if coords["H"] is not None else "—"
            sector_text = str(sector) if sector is not None else "—"

            st.write(f"{result['color_model'].upper()} Hue: {hue_text}")
            st.write(f"Sector: {sector_text}")

            if result["color_model"] == "hsl":
                st.caption(f"S: {coords['S']:.1%} · L: {coords['L']:.1%}")
            else:
                st.caption(f"L: {coords['L']:.3f} · C: {coords['C']:.4f}")


def show_result(
    result: dict,
    *,
    show_gaps: bool = False,
    ideal_pattern: str | None = None,
    show_closest: bool = False,
) -> None:
    show_conclusion(result, show_closest=show_closest)

    color_count = len(result["input_colors"])

    st.subheader("Colors on the hue wheel")
    st.image(render_hue_wheel(result, show_gaps=show_gaps, ideal_pattern=ideal_pattern), width=600)

    if result["harmony_type"] != "cannot_classify":
        if show_gaps:
            st.caption("Inner arcs show clockwise angular gaps between consecutive hue positions.")

        if ideal_pattern is not None:
            st.caption(
                f"Purple dashed geometry: ideal {LABELS[ideal_pattern]} pattern. "
                "It is rotated to minimize the largest movement of any color; "
                "solid lines and filled squares show your actual palette."
            )
    st.caption(
        f"Squares 1–{color_count} mark the selected colors at their exact hue angles. "
        "Numbers inside the ring are sector indices; angles increase clockwise from the top. "
        "All squares sit on the same circle at the middle of the ring; "
        "only hue determines their position. Identical hues overlap."
    )
    st.caption(
        "Two markers form a line; three form a closed triangle. "
        "Connections show the selected hue arrangement regardless of the classification."
    )

    if result["harmony_type"] == "cannot_classify":
        st.caption("Colors with undefined hue are not plotted on the wheel.")

        if show_gaps or ideal_pattern is not None or show_closest:
            st.caption("Gap measurements, ideal patterns, and nearest-pattern comparisons require every hue to be defined.")

    show_color_details(result)

    with st.expander("Result JSON"):
        st.json(result)

    st.download_button(
        "Download JSON",
        data=json.dumps(result, indent=2, allow_nan=False),
        file_name="harmony.json",
        mime="application/json",
    )


def show_rules(tolerance_degrees: float, color_model: str) -> None:
    with st.expander("How classification works"):
        diagram_path = Path(__file__).resolve().parent / "assets" / "classification-flow.svg"
        diagram = diagram_path.read_text()

        if color_model == "hsl":
            diagram = diagram.replace("OKLCH", "HSL")
            diagram = diagram.replace(
                "Get lightness (L), chroma (C), and hue (H).",
                "Get hue (H), saturation (S), and lightness (L).",
            )
            diagram = diagram.replace("chroma is sufficient", "saturation is sufficient")

        st.image(diagram, width=600)
        threshold = "OKLCH chroma" if color_model == "oklch" else "HSL saturation"
        st.caption(
            f"If any color has {threshold} below 0.01 or undefined hue, the result is Cannot classify. "
            "Classification uses exact hue angles; the 12 sectors are visual guides only."
        )

        st.table([
            {
                "Pattern": "Complementary",
                "Colors": "2",
                "Rule": "Angular gaps: 180°, 180°.",
            },
            {
                "Pattern": "Analogous",
                "Colors": "2 or 3",
                "Rule": "Angular gaps: 30°, 330° (pair) or 30°, 30°, 300° (triple).",
            },
            {
                "Pattern": "Triadic",
                "Colors": "3",
                "Rule": "Angular gaps: 120°, 120°, 120°.",
            },
        ])

        ring_description = (
            "The ring uses fixed OKLCH lightness L = 0.73 and the maximum in-gamut sRGB "
            "chroma for each hue. "
            if color_model == "oklch"
            else "The HSL ring uses saturation S = 100% and lightness L = 50%. "
        )

        st.caption(
            f"Every gap must be within ±{tolerance_degrees:g}° of its target. "
            "This tolerance is an engineering choice, not a universal harmony standard. "
            "All calculations use unrounded hue angles; sectors do not affect matching. "
            f"{ring_description}Its background is independent of your palette; "
            "the squares retain your original HEX colors."
        )


def main() -> None:
    st.set_page_config(page_title="Color Harmony Analyzer", page_icon="🎨", layout="centered")

    st.title("Color Harmony Analyzer")

    color_model = st.radio(
        "Classification model",
        options=list(CONVERTERS),
        format_func=str.upper,
        horizontal=True,
        key="color_model",
        help="Switching models immediately rechecks the last analyzed palette using that model's hue angles.",
    )

    st.write(f"2 or 3 colors · {color_model.upper()} · Angular pattern matching")
    st.caption("Find the geometric pattern formed by your colors on the hue wheel.")

    # Outside the form so switching modes immediately changes the picker count.
    color_count = st.radio(
        "Number of colors",
        options=[2, 3],
        index=1,
        horizontal=True,
        key="color_count",
    )

    with st.expander("Advanced settings"):
        tolerance = st.slider(
            "Gap tolerance (± degrees)",
            min_value=0.0,
            max_value=29.9,
            value=DEFAULT_TOLERANCE_DEGREES,
            step=0.1,
            format="%.1f°",
            key="gap_tolerance",
            help=(
                "Allowed error for each angular gap. 0° requires an exact pattern; "
                "larger values accept greater deviations from the ideal geometry."
            ),
        )
        st.caption(
            "Changing tolerance immediately rechecks the last analyzed palette. "
            "Submit the form to apply new colors."
        )

        show_gaps = st.toggle("Show angular gaps", key="show_gaps")
        show_ideal = st.toggle("Show ideal pattern", key="show_ideal")
        show_closest = st.toggle("Show closest pattern", key="show_closest")

        requested_pattern = None

        if show_ideal:
            requested_pattern = st.selectbox(
                "Ideal pattern",
                options=[None, *IDEAL_HUES[color_count]],
                format_func=lambda name: "Automatic (closest pattern)" if name is None else LABELS[name],
                key=f"ideal_pattern_{color_count}",
            )

    with st.form("palette"):
        colors = []
        columns = st.columns(color_count)

        for index, column in enumerate(columns, start=1):
            color = column.color_picker(
                f"Color {index}",
                DEFAULT_COLORS[index - 1],
                key=f"palette_{color_count}_color_{index}",
            )
            colors.append(color)

        submitted = st.form_submit_button("Analyze Harmony", type="primary")

    if submitted:
        st.session_state["analysis"] = analyze_harmony(
            colors, color_model=color_model, tolerance_degrees=tolerance
        )

    result = st.session_state.get("analysis")

    # A result from the other mode must not look like analysis of this palette.
    if (
        result is not None
        and "angular_gaps_degrees" in result
        and len(result["input_colors"]) == color_count
    ):
        if result["tolerance_degrees"] != tolerance or result.get("color_model") != color_model:
            result = analyze_harmony(
                result["input_colors"], color_model=color_model, tolerance_degrees=tolerance
            )
            st.session_state["analysis"] = result

        ideal_pattern = None

        if show_ideal:
            errors = result["pattern_deviations_degrees"]
            ideal_pattern = requested_pattern

            if ideal_pattern is None:
                if errors:
                    ideal_pattern = min(errors, key=errors.get)
                else:
                    ideal_pattern = next(iter(IDEAL_HUES[color_count]))

        show_result(
            result,
            show_gaps=show_gaps,
            ideal_pattern=ideal_pattern,
            show_closest=show_closest,
        )
    else:
        st.info("Choose your colors and click Analyze Harmony.")

    show_rules(tolerance, color_model)


if __name__ == "__main__":
    main()
