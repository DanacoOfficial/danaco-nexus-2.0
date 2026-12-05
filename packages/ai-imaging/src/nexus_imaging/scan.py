# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/src/nexus_imaging/scan.py
# Responsibility:   Implements scan.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Czyszczenie skanu lub zdjęcia dokumentu do postaci czytelnej i gotowej do OCR."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

import cv2

from nexus_imaging.adjust import denoise
from nexus_imaging.arrays import Array, Bgr
from nexus_imaging.document import (
    MIN_SKEW_DEGREES,
    adaptive_threshold,
    binarize_for_analysis,
    estimate_skew_angle,
    normalize_background,
    remove_scanner_edges,
)
from nexus_imaging.geometry import find_document_quad, warp_document


@dataclass(frozen=True, slots=True)
class ScanOptions:
    """Klasa przechowuje ustawienia czyszczenia skanu dokumentu."""

    crop_document: bool = True
    deskew: bool = True
    denoise: bool = True
    normalize_background: bool = True
    remove_scanner_borders: bool = True
    output_mode: Literal["color", "grayscale", "black_white"] = "grayscale"
    sharpen: float = 0.4


def _deskew(image: Bgr, gray: Array) -> tuple[Bgr, float]:
    angle = estimate_skew_angle(binarize_for_analysis(gray))
    if abs(angle) < MIN_SKEW_DEGREES:
        return image, 0.0
    height, width = gray.shape
    matrix = cv2.getRotationMatrix2D((width / 2, height / 2), angle, 1.0)
    rotated = cv2.warpAffine(
        image, matrix, (width, height), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255)
    )
    return rotated, round(-angle, 2)


def _to_output_mode(image: Bgr, options: ScanOptions) -> Array:
    if options.output_mode == "color":
        if not options.normalize_background:
            return image
        return cv2.merge([normalize_background(image[:, :, c]) for c in range(3)])
    result = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    if options.normalize_background:
        result = normalize_background(result)
    if options.remove_scanner_borders:
        result = remove_scanner_edges(result, binarize_for_analysis(result))
    return result


def clean_scan(
    image: Bgr, options: ScanOptions | None = None, dpi: int = 300
) -> tuple[Array, dict[str, Any]]:
    """Doprowadza skan lub zdjęcie dokumentu do postaci czytelnej i gotowej do OCR.

    Zwraca obraz (BGR albo skala szarości) i słownik zastosowanych korekt.
    """
    options = options or ScanOptions()
    applied: dict[str, Any] = {}
    if options.crop_document:
        quad = find_document_quad(image)
        if quad is not None:
            image = warp_document(image, quad)
            applied["perspective_corrected"] = True
    if options.denoise:
        image = denoise(image, 0.8)
    if options.deskew:
        image, degrees = _deskew(image, cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))
        if degrees:
            applied["deskew_degrees"] = degrees
    result = _to_output_mode(image, options)
    if options.sharpen > 0:
        blurred = cv2.GaussianBlur(result, (0, 0), 1.0)
        result = cv2.addWeighted(result, 1 + options.sharpen, blurred, -options.sharpen, 0)
    if options.output_mode == "black_white":
        result = adaptive_threshold(
            result if result.ndim == 2 else cv2.cvtColor(result, cv2.COLOR_BGR2GRAY), dpi
        )
    return result, applied

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
