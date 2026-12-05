# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/src/nexus_imaging/analysis.py
# Responsibility:   Implements analysis.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Metryki jakości obrazu przydatne do doboru korekt."""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np

from nexus_imaging.arrays import Bgr, downscale
from nexus_imaging.document import (
    binarize_for_analysis,
    estimate_noise_sigma,
    estimate_skew_angle,
)

DOCUMENT_BACKGROUND_MIN = 0.55
DOCUMENT_INK_RANGE = (0.01, 0.35)


def analyze_image(image: Bgr) -> dict[str, Any]:
    """Funkcja zwraca metryki jakości: jasność, kontrast, przepalenia, ostrość, szum, zafarbowanie.

    Dla dokumentów dodaje pochylenie tekstu.
    """
    small = downscale(image)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    lab = cv2.cvtColor(small, cv2.COLOR_BGR2LAB).astype(np.float32)
    luminance = gray.astype(np.float32)
    ink = binarize_for_analysis(gray)
    ink_ratio = float(np.count_nonzero(ink) / ink.size)
    low_ink, high_ink = DOCUMENT_INK_RANGE
    bright_background = float(np.mean(gray > 200))
    document_like = bright_background > DOCUMENT_BACKGROUND_MIN and low_ink < ink_ratio < high_ink
    saturation = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)[:, :, 1]
    metrics: dict[str, Any] = {
        "brightness_mean": round(float(luminance.mean()), 1),
        "brightness_median": round(float(np.median(luminance)), 1),
        "contrast_std": round(float(luminance.std()), 1),
        "shadows_clipped_pct": round(100 * float(np.mean(gray <= 3)), 2),
        "highlights_clipped_pct": round(100 * float(np.mean(gray >= 252)), 2),
        "sharpness_laplacian_var": round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 1),
        "noise_sigma": round(estimate_noise_sigma(gray), 2),
        "color_cast_a": round(float(lab[:, :, 1].mean() - 128), 2),
        "color_cast_b": round(float(lab[:, :, 2].mean() - 128), 2),
        "saturation_mean": round(float(saturation.mean()), 1),
        "document_like": bool(document_like),
    }
    if document_like:
        metrics["text_skew_degrees"] = round(-estimate_skew_angle(ink), 2)
    metrics["assessment"] = assess(metrics)
    return metrics


def _is_underexposed(m: dict[str, Any]) -> bool:
    return bool(m["brightness_median"] < 85)


def _is_overexposed(m: dict[str, Any]) -> bool:
    return bool(m["brightness_median"] > 200 and not m["document_like"])


def _has_color_cast(m: dict[str, Any]) -> bool:
    return bool(abs(m["color_cast_a"]) > 6 or abs(m["color_cast_b"]) > 8)


def _is_skewed(m: dict[str, Any]) -> bool:
    skew = m.get("text_skew_degrees")
    return bool(skew and abs(skew) > 0.4)


_RULES = (
    (_is_underexposed, "obraz niedoświetlony"),
    (_is_overexposed, "obraz prześwietlony"),
    (lambda m: m["contrast_std"] < 35, "niski kontrast"),
    (lambda m: m["highlights_clipped_pct"] > 3, "przepalone światła"),
    (lambda m: m["sharpness_laplacian_var"] < 60, "obraz nieostry lub rozmyty"),
    (lambda m: m["noise_sigma"] > 6, "wyraźny szum"),
    (_has_color_cast, "zafarb kolorystyczny (balans bieli)"),
    (_is_skewed, "przekrzywiony tekst"),
)


def assess(metrics: dict[str, Any]) -> list[str]:
    """Funkcja zwraca słowne wnioski z metryk."""
    notes = [text for rule, text in _RULES if rule(metrics)]
    return notes or ["brak wyraźnych problemów"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
