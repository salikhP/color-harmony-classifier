import pytest

from src.color_converter import normalize_color, rgb_to_oklch


def test_red_reference_coordinates():
    result = rgb_to_oklch("#FF0000")
    assert result["L"] == pytest.approx(0.627955, abs=1e-5)
    assert result["C"] == pytest.approx(0.257683, abs=1e-5)
    assert result["H"] == pytest.approx(29.2339, abs=1e-3)


@pytest.mark.parametrize("color", ["#000", "#FFF", "#808080", "#808081"])
def test_neutral_hue_is_undefined(color):
    result = rgb_to_oklch(color)
    assert result["C"] < 0.01
    assert result["H"] is None


@pytest.mark.parametrize("color", ["red", "FF0000", "#GG0000", "#1234", "#12345678",
    "#12", "#123456\n", None, (256, 0, 0), (-1, 0, 0), (True, 0, 0), (1.0, 0, 0)])
def test_invalid_input(color):
    with pytest.raises(ValueError):
        rgb_to_oklch(color)


@pytest.mark.parametrize("color", ["#f00", "#ff0000", (255, 0, 0), [255, 0, 0]])
def test_rgb_and_hex_equivalence(color):
    assert normalize_color(color) == "#FF0000"
    assert rgb_to_oklch(color) == rgb_to_oklch("#FF0000")
