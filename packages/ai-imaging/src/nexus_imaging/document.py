# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/src/nexus_imaging/document.py
# Responsibility:   Implements document.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Pomiary i czyszczenie obrazów dokumentów: szum, pochylenie, tło, krawędzie skanera."""

from __future__ import annotations

import math

import cv2
import numpy as np

from nexus_imaging.arrays import Array

ANALYSIS_WIDTH = 1200
MAX_SKEW_DEGREES = 10.0
MIN_SKEW_DEGREES = 0.2
BACKGROUND_KERNEL = 15
BACKGROUND_MEDIAN = 21


def binarize_for_analysis(gray: Array) -> Array:
    """Funkcja zwraca maskę atramentu (tekst = 255) wyznaczoną metodą Otsu."""
    _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    return mask


def estimate_noise_sigma(gray: Array) -> float:
    """Szacuje odchylenie standardowe szumu metodą Immerkæra."""
    height, width = gray.shape
    if height < 3 or width < 3:
        return 0.0
    crop = gray[: min(height, 1024), : min(width, 1024)].astype(np.float32)
    kernel = np.array([[1, -2, 1], [-2, 4, -2], [1, -2, 1]], dtype=np.float32)
    response = np.abs(cv2.filter2D(crop, -1, kernel))[1:-1, 1:-1]
    rows, cols = response.shape
    return float(response.sum() * math.sqrt(math.pi / 2) / (6 * rows * cols))


def estimate_skew_angle(ink_mask: Array) -> float:
    """Funkcja wyznacza kąt pochylenia tekstu metodą profilu projekcji.

    Zwraca kąt w stopniach (przeciwnie do ruchu wskazówek zegara), o który należy
    obrócić obraz, aby wiersze tekstu były poziome.
    """
    width = ink_mask.shape[1]
    scale = min(1.0, ANALYSIS_WIDTH / max(width, 1))
    small = cv2.resize(ink_mask, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    if np.count_nonzero(small) < 0.002 * small.size:
        return 0.0
    center = (small.shape[1] / 2, small.shape[0] / 2)

    def score(angle: float) -> float:
        matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(
            small, matrix, (small.shape[1], small.shape[0]), flags=cv2.INTER_NEAREST, borderValue=0
        )
        profile = rotated.sum(axis=1, dtype=np.float64)
        return float(np.sum(np.diff(profile) ** 2))

    coarse = np.arange(-MAX_SKEW_DEGREES, MAX_SKEW_DEGREES + 0.01, 0.5)
    best = max(coarse, key=score)
    fine = np.arange(best - 0.5, best + 0.501, 0.05)
    best = max(fine, key=score)
    return float(round(best, 2))


def remove_scanner_edges(gray: Array, ink_mask: Array) -> Array:
    """Wybiela ciemne pasy przy krawędziach skanu."""
    height, width = ink_mask.shape
    count, labels, stats, _ = cv2.connectedComponentsWithStats(ink_mask, connectivity=8)
    result = gray
    for label in range(1, count):
        x, y, w, h, area = stats[label]
        touches_edge = x == 0 or y == 0 or x + w >= width or y + h >= height
        long_band = w > 0.3 * width or h > 0.3 * height
        dense = area > 0.5 * w * h or min(w, h) < 0.02 * max(width, height)
        if touches_edge and long_band and dense:
            if result is gray:
                result = gray.copy()
            result[labels == label] = 255
    return result


def normalize_background(gray: Array) -> Array:
    """Wyrównuje oświetlenie i podnosi kontrast tekstu względem tła."""
    height, width = gray.shape
    small = cv2.resize(
        gray, (max(1, width // 4), max(1, height // 4)), interpolation=cv2.INTER_AREA
    )
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (BACKGROUND_KERNEL, BACKGROUND_KERNEL))
    background = cv2.dilate(small, kernel)
    median_size = BACKGROUND_MEDIAN if min(background.shape) > BACKGROUND_MEDIAN else 3
    background = cv2.medianBlur(background, median_size)
    background = cv2.resize(background, (width, height), interpolation=cv2.INTER_LINEAR)
    normalized = cv2.divide(gray, np.maximum(background, 1), scale=255)
    low = float(np.percentile(normalized, 0.5))
    if low >= 250:
        return normalized
    stretched = (normalized.astype(np.float32) - low) * (255.0 / (255.0 - low))
    result: Array = np.clip(stretched, 0, 255).astype(np.uint8)
    return result


def adaptive_threshold(gray: Array, dpi: int) -> Array:
    """Funkcja stosuje progowanie adaptacyjne z oknem dopasowanym do rozdzielczości."""
    block = max(15, int(dpi / 10)) | 1
    return cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, block, 12
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
