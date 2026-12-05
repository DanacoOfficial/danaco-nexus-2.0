# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/src/nexus_imaging/adjust.py
# Responsibility:   Implements adjust.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Korekty tonalne i barwne: balans bieli, poziomy, ekspozycja, kontrast, nasycenie, szum."""

from __future__ import annotations

import math
from dataclasses import dataclass

import cv2
import numpy as np

from nexus_imaging.arrays import Array, Bgr, downscale
from nexus_imaging.document import estimate_noise_sigma

DENOISE_SIDE = 1024


def _gamma_table(gamma: float) -> Array:
    values = np.arange(256, dtype=np.float64) / 255.0
    return (values**gamma * 255).astype(np.uint8)


def white_balance(image: Bgr, strength: float = 1.0) -> Bgr:
    """Balans bieli: wyrównanie średnich a/b w Lab do neutralnej szarości."""
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB).astype(np.float32)
    luminance = lab[:, :, 0] / 255.0
    for channel in (1, 2):
        shift = lab[:, :, channel].mean() - 128.0
        lab[:, :, channel] -= strength * shift * (0.5 + 0.5 * luminance)
    return cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def auto_levels(image: Bgr, clip_percent: float = 0.5) -> Bgr:
    """Funkcja rozciąga zakres jasności z odcięciem skrajnych percentyli."""
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    luminance = lab[:, :, 0].astype(np.float32)
    low, high = np.percentile(luminance, (clip_percent, 100 - clip_percent))
    if high - low < 10:
        return image
    lab[:, :, 0] = np.clip((luminance - low) * 255.0 / (high - low), 0, 255).astype(np.uint8)
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def adjust_exposure(image: Bgr, stops: float) -> Bgr:
    """Funkcja zmienia ekspozycję o ``stops`` EV krzywą gamma chroniącą światła."""
    if abs(stops) < 1e-3:
        return image
    return cv2.LUT(image, _gamma_table(2.0 ** (-stops * 0.6)))


def auto_exposure(image: Bgr, target_median: float = 118.0) -> Bgr:
    """Funkcja koryguje automatycznie ekspozycję do docelowej mediany jasności."""
    gray = cv2.cvtColor(downscale(image), cv2.COLOR_BGR2GRAY)
    median = max(float(np.median(gray)), 1.0)
    if 0 < median < 255:
        gamma = math.log(target_median / 255.0) / math.log(median / 255.0)
    else:
        gamma = 1.0
    return cv2.LUT(image, _gamma_table(float(np.clip(gamma, 0.55, 1.8))))


def shadows_highlights(image: Bgr, shadows: float, highlights: float) -> Bgr:
    """Rozjaśnienie cieni i przyciemnienie świateł (wartości 0-1)."""
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB).astype(np.float32)
    luminance = lab[:, :, 0] / 255.0
    blurred = cv2.GaussianBlur(luminance, (0, 0), sigmaX=max(image.shape[:2]) / 60)
    lift = shadows * 0.35 * (1.0 - blurred) ** 2
    cut = highlights * 0.30 * blurred**2
    lab[:, :, 0] = np.clip((luminance + lift - cut) * 255.0, 0, 255)
    return cv2.cvtColor(lab.astype(np.uint8), cv2.COLOR_LAB2BGR)


def local_contrast(image: Bgr, strength: float = 1.0) -> Bgr:
    """Funkcja zwiększa kontrast lokalny (CLAHE na kanale jasności)."""
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    clahe = cv2.createCLAHE(clipLimit=1.0 + 1.5 * strength, tileGridSize=(8, 8))
    enhanced = clahe.apply(lab[:, :, 0])
    weight = min(strength, 1.0)
    lab[:, :, 0] = cv2.addWeighted(enhanced, weight, lab[:, :, 0], 1 - weight, 0)
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def adjust_saturation(image: Bgr, factor: float) -> Bgr:
    """Funkcja zwiększa nasycenie z ochroną kolorów już nasyconych (vibrance)."""
    if abs(factor - 1.0) < 1e-3:
        return image
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV).astype(np.float32)
    saturation = hsv[:, :, 1] / 255.0
    weight = 1.0 - saturation if factor > 1 else 1.0
    hsv[:, :, 1] = np.clip(255.0 * saturation * (1 + (factor - 1) * weight), 0, 255)
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)


def sharpen(image: Bgr, amount: float = 0.8, radius: float = 1.2) -> Bgr:
    """Funkcja wyostrza obraz maską wyostrzającą na kanale jasności (bez przebarwień)."""
    if amount <= 0:
        return image
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    luminance = lab[:, :, 0]
    blurred = cv2.GaussianBlur(luminance, (0, 0), radius)
    lab[:, :, 0] = cv2.addWeighted(luminance, 1 + amount, blurred, -amount, 0)
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def denoise(image: Bgr, strength: float = 1.0) -> Bgr:
    """Funkcja odszumia nielokalnymi średnimi, a siłę dopasowuje do zmierzonego szumu."""
    gray = cv2.cvtColor(downscale(image, DENOISE_SIDE), cv2.COLOR_BGR2GRAY)
    sigma = max(estimate_noise_sigma(gray), 2.0)
    h = float(np.clip(sigma * 0.9 * strength, 2, 15))
    return cv2.fastNlMeansDenoisingColored(image, None, h, h * 0.8, 7, 21)


def warm_tone(image: Bgr, amount: float) -> Bgr:
    """Funkcja delikatnie ociepla (wartość dodatnia) lub ochładza (wartość ujemna) tonację."""
    if abs(amount) < 1e-3:
        return image
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB).astype(np.float32)
    lab[:, :, 2] += 6.0 * amount
    lab[:, :, 1] += 1.5 * amount
    return cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


@dataclass(frozen=True, slots=True)
class AdjustOptions:
    """Parametry korekty zdjęcia; wartości domyślne nie zmieniają obrazu."""

    white_balance: float = 0.0
    auto_levels: bool = False
    auto_exposure: bool = False
    exposure_ev: float = 0.0
    shadows: float = 0.0
    highlights: float = 0.0
    local_contrast: float = 0.0
    saturation: float = 1.0
    warmth: float = 0.0
    denoise: float = 0.0
    sharpen: float = 0.0


def adjust_photo(image: Bgr, options: AdjustOptions) -> Bgr:
    """Korekta zdjęcia w stałej kolejności: szum, balans bieli, ton, kolor, ostrość."""
    if options.denoise > 0:
        image = denoise(image, options.denoise)
    if options.white_balance > 0:
        image = white_balance(image, options.white_balance)
    if options.auto_levels:
        image = auto_levels(image)
    if options.auto_exposure:
        image = auto_exposure(image)
    if options.exposure_ev:
        image = adjust_exposure(image, options.exposure_ev)
    if options.shadows or options.highlights:
        image = shadows_highlights(image, options.shadows, options.highlights)
    if options.local_contrast > 0:
        image = local_contrast(image, options.local_contrast)
    image = adjust_saturation(image, options.saturation)
    image = warm_tone(image, options.warmth)
    return sharpen(image, options.sharpen)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
