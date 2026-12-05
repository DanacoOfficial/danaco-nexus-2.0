# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/tests/test_geometry.py
# Responsibility:   Implements test_geometry.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Geometria: kadr, obrót, skala, proporcje, piony, dokument."""

import cv2
import numpy as np
import pytest
from nexus_imaging import (
    ImageOperationError,
    aspect_crop,
    crop,
    resize,
    rotate,
    straighten_verticals,
)
from nexus_imaging.arrays import pil_to_bgr
from nexus_imaging.geometry import cover_fit, find_document_quad, warp_document
from PIL import Image


def test_crop_validates_box(photo: Image.Image) -> None:
    assert crop(photo, (10, 10, 50, 40)).size == (40, 30)
    for box in [(-1, 0, 10, 10), (10, 10, 10, 20), (0, 0, 500, 10)]:
        with pytest.raises(ImageOperationError):
            crop(photo, box)


def test_rotate_right_angles_and_free_angle(photo: Image.Image) -> None:
    assert rotate(photo, 90).size == (120, 160)
    assert rotate(photo, 180).size == photo.size
    assert rotate(photo, 270).size == (120, 160)
    assert rotate(photo, 0) is photo
    assert rotate(photo, 20).size[0] > photo.width
    assert rotate(photo, 0, flip=True).getpixel((0, 0)) == photo.getpixel((159, 0))


def test_rotate_90_is_clockwise() -> None:
    image = Image.new("RGB", (2, 1))
    image.putpixel((0, 0), (255, 0, 0))
    assert rotate(image, 90).getpixel((0, 0)) == (255, 0, 0)
    assert rotate(image, 90).size == (1, 2)


def test_resize_keeps_aspect_with_one_dimension(photo: Image.Image) -> None:
    assert resize(photo, width=80).size == (80, 60)
    assert resize(photo, height=60).size == (80, 60)
    assert resize(photo, 50, 50).size == (50, 50)
    with pytest.raises(ImageOperationError):
        resize(photo)


@pytest.mark.parametrize(
    ("preset", "ratio"), [("1:1", 1.0), ("4:5", 0.8), ("16:9", 16 / 9), ("9:16", 9 / 16)]
)
def test_aspect_crop_matches_preset(photo: Image.Image, preset: str, ratio: float) -> None:
    result = aspect_crop(photo, preset)  # type: ignore[arg-type]
    assert abs(result.width / result.height - ratio) < 0.03


def test_aspect_crop_wide_source() -> None:
    wide = Image.new("RGB", (400, 100))
    assert aspect_crop(wide, "1:1").size == (100, 100)


def test_cover_fit_fills_target(photo: Image.Image) -> None:
    assert cover_fit(photo, (50, 200)).size == (50, 200)


def _building(tilt: float) -> np.ndarray:
    canvas = np.full((400, 600, 3), 230, np.uint8)
    for x in range(60, 560, 70):
        cv2.line(canvas, (x, 20), (x, 380), (20, 20, 20), 3)
    for y in range(40, 380, 60):
        cv2.line(canvas, (0, y), (600, y), (120, 120, 120), 2)
    matrix = cv2.getRotationMatrix2D((300, 200), tilt, 1.0)
    return cv2.warpAffine(canvas, matrix, (600, 400), borderValue=(230, 230, 230))


def test_straighten_verticals_corrects_rotation() -> None:
    result, applied = straighten_verticals(_building(3.0))
    assert abs(applied["rotation"]) > 1.0
    assert result.shape == (400, 600, 3)


def test_straighten_verticals_without_lines_changes_nothing() -> None:
    blank = np.full((200, 200, 3), 128, np.uint8)
    result, applied = straighten_verticals(blank)
    assert result is blank and applied == {"rotation": 0.0, "keystone": 0.0}


def test_straighten_without_keystone() -> None:
    _, applied = straighten_verticals(_building(2.0), keystone=False)
    assert applied["keystone"] == 0.0


def test_keystone_correction_is_applied_to_converging_verticals() -> None:
    canvas = np.full((400, 600, 3), 230, np.uint8)
    for x in range(80, 530, 50):
        top_x = x + (x - 300) // 8
        cv2.line(canvas, (top_x, 20), (x, 380), (20, 20, 20), 3)
    result, applied = straighten_verticals(canvas)
    assert result.shape == canvas.shape
    assert applied["keystone"] != 0.0 or applied["rotation"] != 0.0


def test_document_quad_found_and_warped() -> None:
    table = np.full((600, 800, 3), 60, np.uint8)
    corners = np.array([[150, 80], [650, 120], [620, 520], [120, 480]], np.int32)
    cv2.fillConvexPoly(table, corners, (250, 250, 250))
    quad = find_document_quad(table)
    assert quad is not None
    flat = warp_document(table, quad)
    assert 400 < flat.shape[1] < 600 and flat.mean() > 200


def test_document_quad_missing_on_plain_image(photo: Image.Image) -> None:
    assert find_document_quad(np.full((300, 300, 3), 128, np.uint8)) is None
    assert pil_to_bgr(photo).ndim == 3

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
