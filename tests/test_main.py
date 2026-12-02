import json
import subprocess
import sys
from itertools import permutations

import pytest
from coloraide import Color

from src.main import analyze_harmony


def colors_in_sectors(sectors):
    colors = []

    for sector in sectors:
        color = Color("oklch", [0.65, 0.08, sector * 30 + 15])
        colors.append(color.convert("srgb").to_string(hex=True))

    return colors


@pytest.mark.parametrize("sectors,expected", [
    ([0, 6], "complementary"),
    ([11, 0], "analogous"),
    ([0, 4], "no_matching_pattern"),
    ([11, 0, 1], "analogous"),
    ([0, 4, 8], "triadic"),
    ([0, 5, 7], "no_matching_pattern"),
    ([0, 2, 7], "no_matching_pattern"),
    ([0, 2, 6], "no_matching_pattern"),
])
def test_real_color_pipeline(sectors, expected):
    colors = colors_in_sectors(sectors)
    result = analyze_harmony(colors)

    assert result["sectors"] == sectors
    assert result["harmony_type"] == expected
    assert result["matches_pattern"] == (expected != "no_matching_pattern")

    for reordered in permutations(colors):
        assert analyze_harmony(list(reordered))["harmony_type"] == expected

    json.dumps(result, allow_nan=False)


def test_achromatic_result_preserves_defined_colors():
    result = analyze_harmony(["#808080", "#F00", "#FFF"])

    assert result["harmony_type"] == "cannot_classify"
    assert result["matches_pattern"] is False
    assert result["sectors"] == [None, 0, None]
    assert result["undefined_color_indices"] == [0, 2]
    assert result["reason"]

    json.dumps(result, allow_nan=False)


@pytest.mark.parametrize("colors", [[], ["#FFF"], ["#FFF"] * 4, "#FFF", None,
    ["#FFF", "invalid", "#000"]])
def test_invalid_palette(colors):
    with pytest.raises(ValueError):
        analyze_harmony(colors)


def test_mixed_rgb_and_hex():
    result = analyze_harmony([(255, 0, 0), "#f00", [255, 0, 0]])

    assert result["input_colors"] == ["#FF0000"] * 3
    assert result["harmony_type"] == "no_matching_pattern"


@pytest.mark.parametrize("colors", [["#F00", "#F00"], ["#F00", "#F00", "#F00"]])
def test_cli(colors):
    result = subprocess.run(
        [sys.executable, "-m", "src.main", *colors],
        capture_output=True,
        text=True,
        check=True,
    )

    assert json.loads(result.stdout)["harmony_type"] == "no_matching_pattern"

    invalid = subprocess.run(
        [sys.executable, "-m", "src.main", "bad", "#F00", "#F00"],
        capture_output=True,
        text=True,
    )

    assert invalid.returncode == 2
    assert "Color 1" in invalid.stderr


@pytest.mark.parametrize("colors", [["#F00"], ["#F00"] * 4])
def test_cli_rejects_invalid_count(colors):
    result = subprocess.run(
        [sys.executable, "-m", "src.main", *colors],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 2
    assert "two or three" in result.stderr


def test_two_color_neutral_palette():
    result = analyze_harmony(["#FFF", "#F00"])

    assert result["harmony_type"] == "cannot_classify"
    assert result["sectors"] == [None, 0]
    assert result["angular_gaps_degrees"] is None
    assert result["pattern_deviations_degrees"] is None


def test_screenshot_palette_is_triadic_despite_sector_boundaries():
    colors = ["#DF8071", "#63B376", "#819AE9"]
    result = analyze_harmony(colors)

    assert result["sectors"] == [0, 5, 8]
    assert result["harmony_type"] == "triadic"
    assert result["pattern_deviations_degrees"]["triadic"] < 0.3
    assert result["angular_gaps_degrees"] == pytest.approx([120.13636, 119.70916, 120.15448])
    assert result["tolerance_degrees"] == 5

    strict_result = analyze_harmony(colors, tolerance_degrees=0.1)

    assert strict_result["harmony_type"] == "no_matching_pattern"


def test_cli_tolerance_is_reported_and_changes_classification():
    command = [sys.executable, "-m", "src.main", "#DF8071", "#63B376", "#819AE9"]
    default = subprocess.run(command, capture_output=True, text=True, check=True)
    strict = subprocess.run(command + ["--tolerance", "0.1"], capture_output=True, text=True, check=True)
    invalid = subprocess.run(command + ["--tolerance", "30"], capture_output=True, text=True)

    assert json.loads(default.stdout)["harmony_type"] == "triadic"
    assert json.loads(strict.stdout)["harmony_type"] == "no_matching_pattern"
    assert invalid.returncode == 2


def test_hsl_and_oklch_classifiers_use_their_own_hues():
    colors = ["#FF0000", "#00FF00", "#0000FF"]
    hsl = analyze_harmony(colors, color_model="hsl")
    oklch = analyze_harmony(colors)

    assert hsl["color_model"] == "hsl"
    assert hsl["coordinates"] == hsl["hsl"]
    assert "oklch" not in hsl
    assert hsl["hues"] == pytest.approx([0, 120, 240])
    assert hsl["harmony_type"] == "triadic"
    assert oklch["color_model"] == "oklch"
    assert oklch["coordinates"] == oklch["oklch"]
    assert oklch["harmony_type"] == "no_matching_pattern"


@pytest.mark.parametrize("colors,expected", [
    (["#F00", "#0FF"], "complementary"),
    (["#F00", "#FF8000"], "analogous"),
    (["#F00", "#FF8000", "#FF0"], "analogous"),
    (["#FFF", "#F00"], "cannot_classify"),
])
def test_hsl_pipeline_results(colors, expected):
    result = analyze_harmony(colors, color_model="hsl")

    assert result["harmony_type"] == expected
    json.dumps(result, allow_nan=False)


@pytest.mark.parametrize("model", ["rgb", "HSL", None, [], 1])
def test_unknown_model_is_rejected(model):
    with pytest.raises(ValueError, match="Color model"):
        analyze_harmony(["#F00", "#0FF"], color_model=model)


def test_cli_color_model():
    command = [sys.executable, "-m", "src.main", "#F00", "#0F0", "#00F"]
    result = subprocess.run(command + ["--color-model", "hsl"], capture_output=True, text=True, check=True)

    assert json.loads(result.stdout)["color_model"] == "hsl"
    assert json.loads(result.stdout)["harmony_type"] == "triadic"
