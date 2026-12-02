import math
import xml.etree.ElementTree as ET

import pytest

from coloraide import Color

from src.hue_wheel import MARKER_RADIUS, RING_LIGHTNESS, render_hue_wheel, ring_color
from src.main import analyze_harmony


@pytest.mark.parametrize("color_count", [2, 3])
def test_wheel_retains_coincident_markers(color_count):
    root = ET.fromstring(render_hue_wheel(analyze_harmony(["#F00"] * color_count)))

    ns = {"svg": "http://www.w3.org/2000/svg"}
    markers = root.findall(".//svg:g[svg:title]", ns)
    assert len(markers) == color_count

    positions = [marker.find("svg:rect", ns).attrib["y"] for marker in markers]
    assert len(set(positions)) == 1


def test_undefined_hues_have_no_marker():
    root = ET.fromstring(render_hue_wheel(analyze_harmony(["#FFF", "#808080", "#F00"])))
    ns = {"svg": "http://www.w3.org/2000/svg"}
    titles = root.findall(".//svg:title", ns)
    assert len(titles) == 1
    assert titles[0].text.startswith("Color 3: #FF0000")
    assert root.find(".//*[@id='palette-connections']") is None


@pytest.mark.parametrize("colors,shape", [
    (["#F00", "#00F"], "polyline"),
    (["#F00", "#0F0", "#00F"], "polygon"),
    (["#F00", "#FFF", "#00F"], "polyline"),
])
def test_connections_join_visible_marker_centers(colors, shape):
    root = ET.fromstring(render_hue_wheel(analyze_harmony(colors)))
    ns = {"svg": "http://www.w3.org/2000/svg"}
    connection = root.find(".//*[@id='palette-connections']")

    assert connection.tag == f"{{{ns['svg']}}}{shape}"
    assert connection.attrib["fill"] == "none"

    points = [tuple(map(float, point.split(","))) for point in connection.attrib["points"].split()]
    markers = root.findall(".//svg:g[svg:title]", ns)

    assert len(points) == len(markers)

    for (x, y), marker in zip(points, markers):
        square = marker.find("svg:rect", ns)

        assert x == pytest.approx(float(square.attrib["x"]) + 14, abs=0.01)
        assert y == pytest.approx(float(square.attrib["y"]) + 14, abs=0.01)
        assert math.hypot(x - 300, y - 300) == pytest.approx(MARKER_RADIUS, abs=0.01)
        assert marker.find("svg:path", ns) is None


def test_ring_colors_reach_srgb_boundary_without_changing_lightness_or_hue():
    for hue in range(360):
        color = ring_color(hue + 0.5)
        lightness, chroma, actual_hue = color.coords()

        assert lightness == RING_LIGHTNESS
        assert actual_hue == hue + 0.5
        assert color.in_gamut("srgb", tolerance=0)

        more_chromatic = Color("oklch", [lightness, chroma + 1e-6, actual_hue])

        assert not more_chromatic.in_gamut("srgb", tolerance=0)


def test_overlays_are_opt_in_and_can_be_enabled_independently():
    result = analyze_harmony(["#DF8071", "#63B376", "#819AE9"])
    plain = ET.fromstring(render_hue_wheel(result))
    gaps = ET.fromstring(render_hue_wheel(result, show_gaps=True))
    ideal = ET.fromstring(render_hue_wheel(result, ideal_pattern="triadic"))

    assert plain.find(".//*[@id='angular-gaps']") is None
    assert plain.find(".//*[@id='ideal-pattern']") is None
    assert gaps.find(".//*[@id='angular-gaps']") is not None
    assert gaps.find(".//*[@id='ideal-pattern']") is None
    assert ideal.find(".//*[@id='angular-gaps']") is None
    assert ideal.find(".//*[@id='ideal-pattern']") is not None

    labels = gaps.find(".//*[@id='angular-gap-labels']")

    assert [text.text for text in labels.iter() if text.tag.endswith('}text')] == ["120.14°", "119.71°", "120.15°"]


@pytest.mark.parametrize("colors", [["#FFF", "#F00"], ["#FFF", "#F00", "#00F"]])
def test_overlays_are_omitted_when_any_hue_is_undefined(colors):
    pattern = "triadic" if len(colors) == 3 else "complementary"
    root = ET.fromstring(render_hue_wheel(analyze_harmony(colors), show_gaps=True, ideal_pattern=pattern))

    assert root.find(".//*[@id='angular-gaps']") is None
    assert root.find(".//*[@id='ideal-pattern']") is None


@pytest.mark.parametrize("hue,expected", [
    (0, "#ff0000"), (60, "#ffff00"), (120, "#00ff00"),
    (180, "#00ffff"), (240, "#0000ff"), (300, "#ff00ff"),
])
def test_hsl_ring_matches_standard_hue_positions(hue, expected):
    assert ring_color(hue, "hsl").convert("srgb").to_string(hex=True) == expected


def test_hsl_wheel_uses_hsl_hues_and_labels_with_optional_overlays():
    result = analyze_harmony(["#FF0000", "#00FF00", "#0000FF"], color_model="hsl")
    svg = render_hue_wheel(result, show_gaps=True, ideal_pattern="triadic")
    root = ET.fromstring(svg)
    ns = {"svg": "http://www.w3.org/2000/svg"}
    first_square = root.find(".//svg:g[svg:title]/svg:rect", ns)

    assert float(first_square.attrib["x"]) + 14 == pytest.approx(300)
    assert float(first_square.attrib["y"]) + 14 == pytest.approx(300 - MARKER_RADIUS)
    assert "Hue · HSL" in svg
    assert "OKLCH" not in svg
    assert svg.count(">120.00°</text>") == 3
