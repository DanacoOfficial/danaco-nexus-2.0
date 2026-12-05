# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/src/nexus_imaging/retouch.py
# Responsibility:   Implements retouch.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Retusz portretu: maska skóry, naturalne wygładzenie, ocieplenie."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from nexus_imaging.adjust import shadows_highlights, sharpen, warm_tone
from nexus_imaging.arrays import Array, Bgr


def skin_mask(image: Bgr) -> Array:
    """Funkcja zwraca miękką maskę odcieni skóry (YCrCb), o wartościach 0-1."""
    ycrcb = cv2.cvtColor(image, cv2.COLOR_BGR2YCrCb)
    mask: Array = cv2.inRange(ycrcb, (0, 135, 85), (255, 180, 135)).astype(np.float32) / 255.0
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    return cv2.GaussianBlur(mask, (0, 0), sigmaX=max(image.shape[:2]) / 300 + 2)


def smooth_skin(image: Bgr, strength: float = 0.5) -> Bgr:
    """Funkcja wygładza skórę naturalnie, z zachowaniem krawędzi i tekstury."""
    strength = float(np.clip(strength, 0.0, 1.0))
    if strength == 0:
        return image
    diameter = max(5, int(max(image.shape[:2]) / 250) | 1)
    smoothed = cv2.bilateralFilter(image, diameter, 30 + 40 * strength, diameter * 2)
    detail = cv2.subtract(image, cv2.GaussianBlur(image, (0, 0), 1.2))
    smoothed = cv2.add(smoothed, (detail * 0.35).astype(np.uint8))
    mask = skin_mask(image)[:, :, None] * (0.35 + 0.5 * strength)
    blended = image.astype(np.float32) * (1 - mask) + smoothed.astype(np.float32) * mask
    return np.clip(blended, 0, 255).astype(np.uint8)


@dataclass(frozen=True, slots=True)
class RetouchOptions:
    """Klasa przechowuje parametry retuszu portretu."""

    skin_smoothing: float = 0.4
    warmth: float = 0.1
    brighten: float = 0.15
    sharpen: float = 0.3


def retouch_portrait(image: Bgr, options: RetouchOptions | None = None) -> Bgr:
    """Wygładzenie skóry, rozjaśnienie cieni, ocieplenie i wyostrzenie bez zmiany rysów."""
    options = options or RetouchOptions()
    image = smooth_skin(image, options.skin_smoothing)
    if options.brighten:
        image = shadows_highlights(image, options.brighten, 0.0)
    image = warm_tone(image, options.warmth)
    return sharpen(image, options.sharpen, radius=1.0)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
