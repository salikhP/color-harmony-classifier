import math

import pytest

from src.hue_mapper import hue_to_sector


@pytest.mark.parametrize("hue,expected", [
    (0, 0), (29.999, 0), (30, 1), (359.9, 11), (360, 0), (-1, 11),
    (720, 0), (-360, 0), (-390, 11), (-1e-320, 11),
])
def test_mapping(hue, expected):
    assert hue_to_sector(hue) == expected


@pytest.mark.parametrize("sector", range(12))
def test_every_boundary(sector):
    boundary = sector * 30.0
    assert hue_to_sector(boundary) == sector
    if sector:
        assert hue_to_sector(math.nextafter(boundary, -math.inf)) == sector - 1


@pytest.mark.parametrize("hue", [float("nan"), float("inf"), -float("inf"), None, "30", True])
def test_undefined_or_invalid_hue(hue):
    with pytest.raises(ValueError):
        hue_to_sector(hue)
