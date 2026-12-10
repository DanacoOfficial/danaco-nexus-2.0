# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/creative/test_images.py
# Responsibility:   Implements test_images.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Obróbka obrazów: kolory, dopasowanie, gradient, nowe tło, gumka, maski i wycinanie tła."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from nexus_agent.creative.images import (
    ImageOpError,
    compose_background,
    cover_fit,
    erase_with_mask,
    has_transparency,
    linear_gradient,
    parse_color,
    regions_mask,
    remove_background,
)


def _cutout() -> Image.Image:
    """Funkcja zwraca wycinek 40×20: czerwony prostokąt w środku, reszta przezroczysta."""
    image = Image.new("RGBA", (40, 20), (0, 0, 0, 0))
    for x in range(15, 25):
        for y in range(5, 15):
            image.putpixel((x, y), (255, 0, 0, 255))
    return image


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("#fff", (255, 255, 255, 255)),
        ("00ff00", (0, 255, 0, 255)),
        ("#11223380", (17, 34, 51, 128)),
    ],
)
def test_parse_color(value: str, expected: tuple[int, int, int, int]) -> None:
    assert parse_color(value) == expected


def test_parse_color_rejects_invalid() -> None:
    with pytest.raises(ImageOpError, match="kolor"):
        parse_color("czerwony")


def test_cover_fit_fills_and_crops_center() -> None:
    wide = Image.new("RGB", (200, 50), "blue")
    fitted = cover_fit(wide, (40, 40))
    assert fitted.size == (40, 40)


def test_linear_gradient_runs_from_start_to_end() -> None:
    gradient = linear_gradient((10, 4), (0, 0, 0, 255), (200, 200, 200, 255), 0)
    assert gradient.getpixel((0, 2))[0] < 30 and gradient.getpixel((9, 2))[0] > 170
    vertical = linear_gradient((4, 10), (0, 0, 0, 255), (200, 200, 200, 255), 90)
    assert vertical.getpixel((2, 0))[0] < vertical.getpixel((2, 9))[0]


@pytest.mark.parametrize("mode", ["color", "gradient", "image", "blur"])
def test_compose_background_keeps_subject(mode: str) -> None:
    original = Image.new("RGB", (80, 40), (0, 120, 0))
    result = compose_background(
        _cutout(),
        mode,  # type: ignore[arg-type]
        color="#0000ff",
        background=Image.new("RGB", (10, 10), "yellow"),
        original=original,
        blur_radius=500,
    )
    assert result.size == (40, 20)
    assert result.getpixel((20, 10))[:3] == (255, 0, 0)
    assert result.getpixel((1, 1))[3] == 255


def test_compose_background_modes_and_errors() -> None:
    cutout = _cutout()
    assert compose_background(cutout, "transparent").getpixel((1, 1))[3] == 0
    assert compose_background(cutout, "color", color="#0000ff").getpixel((1, 1))[
        :3
    ] == (0, 0, 255)
    with pytest.raises(ImageOpError, match="obraz tła"):
        compose_background(cutout, "image")
    with pytest.raises(ImageOpError, match="oryginalnego"):
        compose_background(cutout, "blur")
    with pytest.raises(ImageOpError, match="Nieznany"):
        compose_background(cutout, "neon")  # type: ignore[arg-type]


def test_erase_with_mask_repairs_area_and_keeps_alpha() -> None:
    image = Image.new("RGB", (30, 30), (200, 200, 200))
    for x in range(12, 18):
        for y in range(12, 18):
            image.putpixel((x, y), (0, 0, 0))
    mask = regions_mask((30, 30), [(0.4, 0.4, 0.2, 0.2)])
    repaired = erase_with_mask(image, mask, method="ns", radius=100)
    assert repaired.mode == "RGB" and repaired.getpixel((15, 15))[0] > 100

    transparent = image.convert("RGBA")
    transparent.putpixel((0, 0), (0, 0, 0, 0))
    kept = erase_with_mask(transparent, mask)
    assert kept.mode == "RGBA" and kept.getpixel((0, 0))[3] == 0
    with pytest.raises(ImageOpError, match="pusta"):
        erase_with_mask(image, Image.new("L", (30, 30), 0))


def test_regions_mask_clips_to_image() -> None:
    mask = regions_mask((10, 10), [(0.8, 0.8, 0.5, 0.5), (-0.2, 0, 0.3, 0.1)])
    assert (
        mask.getpixel((9, 9)) == 255
        and mask.getpixel((0, 0)) == 255
        and mask.getpixel((5, 5)) == 0
    )


def test_remove_background_runs_program_and_reads_result(tmp_path: Path) -> None:
    source, target = tmp_path / "in.png", tmp_path / "out.png"
    commands: list[list[str]] = []

    def run(command: list[str]) -> None:
        commands.append(command)
        _cutout().save(command[-1])

    result = remove_background(run, "rembg", "u2net", source, target)
    assert result.mode == "RGBA" and commands == [
        ["rembg", "i", "-m", "u2net", str(source), str(target)]
    ]
    with pytest.raises(ImageOpError, match="nie utworzył"):
        remove_background(
            lambda _command: None, "rembg", "", source, tmp_path / "missing.png"
        )


def test_has_transparency() -> None:
    assert has_transparency(_cutout()) is True
    assert has_transparency(Image.new("RGBA", (2, 2), (1, 2, 3, 255))) is False
    assert has_transparency(Image.new("RGB", (2, 2))) is False
    palette = Image.new("P", (2, 2))
    palette.info["transparency"] = 0
    assert has_transparency(palette) is True


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
