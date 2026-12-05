# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/src/nexus_imaging/compose.py
# Responsibility:   Implements compose.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kompozycja tła: kolor, gradient, obraz i rozmycie dla wycinka z kanałem alfa."""

from __future__ import annotations

import re
from typing import Literal

import cv2
import numpy as np
from PIL import Image, ImageFilter

from nexus_imaging.arrays import Array
from nexus_imaging.errors import ImageOperationError
from nexus_imaging.geometry import cover_fit

BackgroundMode = Literal["transparent", "color", "gradient", "image", "blur"]
Rgba = tuple[int, int, int, int]
HEX_COLOR = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
INPAINT_WORK_SIDE = 640
MAX_BLUR_RADIUS = 200.0


def parse_color(value: str) -> Rgba:
    """Funkcja zamienia kolor ``#rgb``, ``#rrggbb`` lub ``#rrggbbaa`` na RGBA."""
    match = HEX_COLOR.fullmatch((value or "").strip())
    if not match:
        raise ImageOperationError(f"Nieprawidłowy kolor: {value!r} (oczekiwano np. #ffffff).")
    digits = match.group(1)
    if len(digits) == 3:
        digits = "".join(char * 2 for char in digits)
    if len(digits) == 6:
        digits += "ff"
    red, green, blue, alpha = (int(digits[i : i + 2], 16) for i in range(0, 8, 2))
    return red, green, blue, alpha


def linear_gradient(size: tuple[int, int], start: Rgba, end: Rgba, angle: float) -> Image.Image:
    """Funkcja tworzy gradient liniowy RGBA; kąt podaje się w stopniach (0 = z lewej do prawej, 90 =
    z góry na dół)."""
    width, height = size
    radians = np.deg2rad(angle)
    direction = np.array([np.cos(radians), np.sin(radians)])
    ys, xs = np.mgrid[0:height, 0:width].astype(np.float32)
    projection = (xs - width / 2) * direction[0] + (ys - height / 2) * direction[1]
    extent = abs(width / 2 * direction[0]) + abs(height / 2 * direction[1]) or 1.0
    t = np.clip((projection / extent + 1) / 2, 0, 1)[..., None]
    pixels = np.array(start, np.float32) * (1 - t) + np.array(end, np.float32) * t
    return Image.fromarray(np.round(pixels).astype(np.uint8), "RGBA")


def _subject_free_background(original: Image.Image, alpha: Array) -> Image.Image:
    """Funkcja zwraca tło bez obiektu: obszar obiektu wypełnia inpaintingiem (mniej poświaty po
    rozmyciu)."""
    rgb = np.asarray(original.convert("RGB"))
    height, width = alpha.shape
    scale = min(1.0, INPAINT_WORK_SIDE / max(width, height))
    small_size = (max(1, round(width * scale)), max(1, round(height * scale)))
    small = cv2.resize(rgb, small_size, interpolation=cv2.INTER_AREA)
    subject = (alpha > 32).astype(np.uint8) * 255
    mask = cv2.resize(subject, small_size, interpolation=cv2.INTER_NEAREST)
    mask = cv2.dilate(mask, np.ones((5, 5), np.uint8), iterations=2)
    filled = cv2.inpaint(small, mask, 7, cv2.INPAINT_TELEA)
    restored = cv2.resize(filled, (width, height), interpolation=cv2.INTER_CUBIC)
    return Image.fromarray(restored, "RGB")


def _blurred_original(
    original: Image.Image | None, cutout: Image.Image, blur_radius: float
) -> Image.Image:
    if original is None:
        raise ImageOperationError("Rozmycie tła wymaga oryginalnego zdjęcia.")
    source = original.convert("RGB")
    if source.size != cutout.size:
        source = source.resize(cutout.size, Image.Resampling.LANCZOS)
    filled = _subject_free_background(source, np.asarray(cutout.getchannel("A")))
    radius = max(0.0, min(float(blur_radius), MAX_BLUR_RADIUS))
    return filled.filter(ImageFilter.GaussianBlur(radius)).convert("RGBA")


def compose_background(
    cutout: Image.Image,
    mode: BackgroundMode,
    *,
    color: str = "#ffffff",
    color2: str = "#E0E3EC",
    angle: float = 90.0,
    background: Image.Image | None = None,
    original: Image.Image | None = None,
    blur_radius: float = 18.0,
) -> Image.Image:
    """Nakłada wycinek (RGBA z maską obiektu w kanale alfa) na nowe tło."""
    cutout = cutout.convert("RGBA")
    if mode == "transparent":
        return cutout
    if mode == "color":
        base = Image.new("RGBA", cutout.size, parse_color(color))
    elif mode == "gradient":
        base = linear_gradient(cutout.size, parse_color(color), parse_color(color2), angle)
    elif mode == "image":
        if background is None:
            raise ImageOperationError("Wskaż obraz tła.")
        base = cover_fit(background.convert("RGBA"), cutout.size)
    elif mode == "blur":
        base = _blurred_original(original, cutout, blur_radius)
    else:
        raise ImageOperationError(f"Nieznany rodzaj tła: {mode}")
    return Image.alpha_composite(base, cutout)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
