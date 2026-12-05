# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/src/nexus_imaging/geometry.py
# Responsibility:   Implements geometry.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Operacje geometryczne: kadr, obrót, skala, proporcje, prostowanie pionów i dokumentów."""

from __future__ import annotations

import math
from typing import Literal

import cv2
import numpy as np
from PIL import Image

from nexus_imaging.arrays import Array, Bgr, downscale
from nexus_imaging.errors import ImageOperationError

AspectPreset = Literal["1:1", "4:5", "16:9", "9:16"]
_ASPECTS: dict[str, tuple[int, int]] = {
    "1:1": (1, 1),
    "4:5": (4, 5),
    "16:9": (16, 9),
    "9:16": (9, 16),
}
MAX_VERTICAL_TILT = 12.0
Tilt = tuple[float, float, float]


def crop(image: Image.Image, box: tuple[int, int, int, int]) -> Image.Image:
    """Przycina do prostokąta ``(lewy, górny, prawy, dolny)`` w pikselach."""
    left, top, right, bottom = box
    if not (0 <= left < right <= image.width and 0 <= top < bottom <= image.height):
        raise ImageOperationError("Prostokąt kadru wykracza poza obraz.")
    return image.crop(box)


def rotate(image: Image.Image, degrees_clockwise: float, *, flip: bool = False) -> Image.Image:
    """Obraca zgodnie z ruchem wskazówek zegara; wielokrotności 90 stopni bez strat."""
    result = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if flip else image
    turns = degrees_clockwise % 360
    transposes = {
        90: Image.Transpose.ROTATE_270,
        180: Image.Transpose.ROTATE_180,
        270: Image.Transpose.ROTATE_90,
    }
    if turns == 0:
        return result
    if turns in transposes:
        return result.transpose(transposes[int(turns)])
    return result.rotate(-turns, resample=Image.Resampling.BICUBIC, expand=True)


def resize(image: Image.Image, width: int | None = None, height: int | None = None) -> Image.Image:
    """Zmienia rozmiar; przy jednym wymiarze zachowuje proporcje (Lanczos)."""
    if width and height:
        return image.resize((width, height), Image.Resampling.LANCZOS)
    if width:
        return image.resize(
            (width, max(1, round(image.height * width / image.width))), Image.Resampling.LANCZOS
        )
    if height:
        return image.resize(
            (max(1, round(image.width * height / image.height)), height), Image.Resampling.LANCZOS
        )
    raise ImageOperationError("Podaj szerokość lub wysokość.")


def aspect_crop(image: Image.Image, preset: AspectPreset) -> Image.Image:
    """Przycina środek obrazu do proporcji ``preset``."""
    ratio_w, ratio_h = _ASPECTS[preset]
    target = ratio_w / ratio_h
    if image.width / image.height > target:
        width = round(image.height * target)
        left = (image.width - width) // 2
        return image.crop((left, 0, left + width, image.height))
    height = round(image.width / target)
    top = (image.height - height) // 2
    return image.crop((0, top, image.width, top + height))


def cover_fit(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Skaluje obraz tak, by wypełnił ``size`` bez zniekształceń, i przycina środek."""
    width, height = size
    scale = max(width / image.width, height / image.height)
    resized = image.resize(
        (max(width, round(image.width * scale)), max(height, round(image.height * scale))),
        Image.Resampling.LANCZOS,
    )
    left = (resized.width - width) // 2
    top = (resized.height - height) // 2
    return resized.crop((left, top, left + width, top + height))


def _points(rows: list[list[float]]) -> Array:
    return np.array(rows, dtype=np.float32)


def _vertical_tilts(small: Bgr) -> list[Tilt]:
    """Funkcja zwraca odcinki Hougha bliskie pionowi: (kąt, położenie poziome 0-1, długość)."""
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 50, 150)
    segments = cv2.HoughLinesP(
        edges, 1, np.pi / 720, threshold=60, minLineLength=small.shape[0] // 8, maxLineGap=10
    )
    if segments is None:
        return []
    tilts: list[Tilt] = []
    for x1, y1, x2, y2 in segments.reshape(-1, 4):
        dx, dy = float(x2 - x1), float(y2 - y1)
        if abs(dy) < 1:
            continue
        angle = math.degrees(math.atan2(dx, dy))
        angle = angle - 180 if angle > 90 else angle + 180 if angle < -90 else angle
        if abs(angle) < MAX_VERTICAL_TILT:
            tilts.append((angle, (x1 + x2) / 2 / small.shape[1], math.hypot(dx, dy)))
    return tilts


def _keystone_degrees(tilts: list[Tilt], rotation: float) -> float:
    angles = np.array([t[0] for t in tilts])
    positions = np.array([t[1] for t in tilts])
    left = angles[positions < 0.4] - rotation
    right = angles[positions > 0.6] - rotation
    if len(left) < 2 or len(right) < 2:
        return 0.0
    degrees = float((np.median(left) - np.median(right)) / 2)
    return degrees if 0.3 < abs(degrees) < 8 else 0.0


def _apply_keystone(image: Bgr, degrees: float) -> Bgr:
    height, width = image.shape[:2]
    offset = min(math.tan(math.radians(abs(degrees))) * height, width * 0.12)
    if degrees > 0:
        source = _points([[offset, 0], [width - offset, 0], [width, height], [0, height]])
    else:
        source = _points([[0, 0], [width, 0], [width - offset, height], [offset, height]])
    target = _points([[0, 0], [width, 0], [width, height], [0, height]])
    transform = cv2.getPerspectiveTransform(source, target)
    return cv2.warpPerspective(
        image, transform, (width, height), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT
    )


def straighten_verticals(image: Bgr, keystone: bool = True) -> tuple[Bgr, dict[str, float]]:
    """Prostuje pionowe linie (architektura, wnętrza): obrót i korekta zbieżności.

    Zwraca obraz i zastosowane parametry.
    """
    tilts = _vertical_tilts(downscale(image, 1200))
    if len(tilts) < 3:
        return image, {"rotation": 0.0, "keystone": 0.0}
    rotation = float(np.average([t[0] for t in tilts], weights=[t[2] for t in tilts]))
    height, width = image.shape[:2]
    result = image
    if abs(rotation) > 0.15:
        matrix = cv2.getRotationMatrix2D((width / 2, height / 2), -rotation, 1.0)
        result = cv2.warpAffine(
            image, matrix, (width, height), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT
        )
    degrees = _keystone_degrees(tilts, rotation) if keystone else 0.0
    if degrees:
        result = _apply_keystone(result, degrees)
    return result, {"rotation": round(rotation, 2), "keystone": round(degrees, 2)}


def find_document_quad(image: Bgr) -> Array | None:
    """Funkcja zwraca czworokąt dokumentu sfotografowanego na tle (lub ``None``)."""
    small = downscale(image, 1000)
    scale = image.shape[1] / small.shape[1]
    gray = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    edges = cv2.dilate(cv2.Canny(gray, 40, 120), np.ones((3, 3), np.uint8), iterations=2)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    area_total = small.shape[0] * small.shape[1]
    for contour in sorted(contours, key=cv2.contourArea, reverse=True)[:5]:
        area = cv2.contourArea(contour)
        if area < 0.2 * area_total or area > 0.98 * area_total:
            continue
        approx = cv2.approxPolyDP(contour, 0.02 * cv2.arcLength(contour, True), True)
        if len(approx) == 4 and cv2.isContourConvex(approx):
            quad: Array = approx.reshape(4, 2).astype(np.float32) * scale
            return quad
    return None


def warp_document(image: Bgr, quad: Array) -> Bgr:
    """Prostuje perspektywę dokumentu do prostokąta."""
    total = quad.sum(axis=1)
    diff = np.diff(quad, axis=1).ravel()
    corners = (np.argmin(total), np.argmin(diff), np.argmax(total), np.argmax(diff))
    ordered = _points([quad[index] for index in corners])
    top, bottom = np.linalg.norm(ordered[0] - ordered[1]), np.linalg.norm(ordered[3] - ordered[2])
    left, right = np.linalg.norm(ordered[0] - ordered[3]), np.linalg.norm(ordered[1] - ordered[2])
    width, height = int(max(top, bottom)), int(max(left, right))
    target = _points([[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]])
    transform = cv2.getPerspectiveTransform(ordered, target)
    return cv2.warpPerspective(image, transform, (width, height), flags=cv2.INTER_CUBIC)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
