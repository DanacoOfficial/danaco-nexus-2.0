# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/tests/test_compose.py
# Responsibility:   Implements test_compose.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kompozycja tła (przeniesione z test_tworczy.py)."""

import pytest
from nexus_imaging import ImageOperationError, compose_background
from nexus_imaging.compose import parse_color
from PIL import Image


def _pixel(image: Image.Image, xy: tuple[int, int]) -> tuple[int, ...]:
    value = image.getpixel(xy)
    assert isinstance(value, tuple)
    return value


def test_compose_background_color_gradient_image_and_blur(cutout: Image.Image) -> None:
    colored = compose_background(cutout, "color", color="#00ff00")
    assert _pixel(colored, (1, 1)) == (0, 255, 0, 255)
    assert _pixel(colored, (40, 30)) == (220, 20, 20, 255)

    gradient = compose_background(cutout, "gradient", color="#000000", color2="#ffffff", angle=90)
    assert _pixel(gradient, (1, 0))[0] < 20 and _pixel(gradient, (1, 59))[0] > 235

    photo = Image.new("RGB", (400, 100), (0, 0, 255))
    placed = compose_background(cutout, "image", background=photo)
    assert placed.size == cutout.size and _pixel(placed, (0, 0)) == (0, 0, 255, 255)

    original = Image.new("RGB", cutout.size, (255, 255, 255))
    original.paste((0, 0, 0), (0, 0, 40, 60))
    blurred = compose_background(cutout, "blur", original=original, blur_radius=10)
    assert 20 < _pixel(blurred, (38, 2))[0] < 235
    assert _pixel(blurred, (40, 30)) == (220, 20, 20, 255)


def test_transparent_mode_returns_cutout(cutout: Image.Image) -> None:
    assert _pixel(compose_background(cutout, "transparent"), (0, 0))[3] == 0


def test_invalid_arguments_are_rejected(cutout: Image.Image) -> None:
    with pytest.raises(ImageOperationError):
        compose_background(cutout, "color", color="zielony")
    with pytest.raises(ImageOperationError, match="obraz tła"):
        compose_background(cutout, "image")
    with pytest.raises(ImageOperationError, match="oryginalnego"):
        compose_background(cutout, "blur")
    with pytest.raises(ImageOperationError, match="Nieznany"):
        compose_background(cutout, "nieznany")  # type: ignore[arg-type]


def test_blur_resizes_original_to_cutout(cutout: Image.Image) -> None:
    original = Image.new("RGB", (160, 120), (10, 200, 10))
    result = compose_background(cutout, "blur", original=original)
    assert result.size == cutout.size


def test_parse_color_variants() -> None:
    assert parse_color("#abc") == (170, 187, 204, 255)
    assert parse_color("112233") == (17, 34, 51, 255)
    assert parse_color("#11223380") == (17, 34, 51, 128)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
