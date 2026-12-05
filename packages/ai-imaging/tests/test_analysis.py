# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/tests/test_analysis.py
# Responsibility:   Implements test_analysis.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Metryki jakości i wnioski słowne."""

import numpy as np
from nexus_imaging import analyze_image
from nexus_imaging.analysis import assess
from nexus_imaging.arrays import bgr_to_pil, downscale, pil_to_bgr
from PIL import Image


def test_dark_image_is_reported_as_underexposed() -> None:
    dark = np.full((100, 100, 3), 30, np.uint8)
    metrics = analyze_image(dark)
    assert "obraz niedoświetlony" in metrics["assessment"]
    assert metrics["brightness_median"] == 30.0
    assert metrics["document_like"] is False


def test_bright_photo_is_reported_as_overexposed_and_low_contrast() -> None:
    bright = np.full((100, 100, 3), 230, np.uint8)
    metrics = analyze_image(bright)
    assert {"obraz prześwietlony", "niski kontrast"} <= set(metrics["assessment"])


def test_color_cast_is_detected() -> None:
    blue = np.zeros((80, 80, 3), np.uint8)
    blue[:, :] = (200, 100, 60)
    assert "zafarb kolorystyczny (balans bieli)" in analyze_image(blue)["assessment"]


def test_document_is_recognised_with_skew_measurement(document: Image.Image) -> None:
    metrics = analyze_image(pil_to_bgr(document))
    assert metrics["document_like"] is True
    assert abs(metrics["text_skew_degrees"]) < 0.4


def test_skewed_document_is_flagged(document: Image.Image) -> None:
    rotated = document.rotate(3, fillcolor=(245, 245, 245), resample=Image.Resampling.BICUBIC)
    metrics = analyze_image(pil_to_bgr(rotated))
    assert "przekrzywiony tekst" in metrics["assessment"]


def test_sharp_noise_free_image_has_no_problems() -> None:
    assert assess(
        {
            "brightness_median": 120,
            "document_like": False,
            "contrast_std": 60,
            "highlights_clipped_pct": 0,
            "sharpness_laplacian_var": 500,
            "noise_sigma": 1,
            "color_cast_a": 0,
            "color_cast_b": 0,
        }
    ) == ["brak wyraźnych problemów"]


def test_blurry_noisy_image_is_flagged() -> None:
    rng = np.random.default_rng(1)
    noisy = rng.integers(100, 140, (120, 120, 3), dtype=np.uint8)
    assert "wyraźny szum" in analyze_image(noisy)["assessment"]


def test_downscale_and_conversions_roundtrip(photo: Image.Image) -> None:
    bgr = pil_to_bgr(photo)
    assert downscale(bgr, 80).shape[1] == 80
    assert downscale(bgr, 1000) is bgr
    assert bgr_to_pil(bgr).tobytes() == photo.tobytes()
    gray = np.zeros((4, 4), np.uint8)
    assert bgr_to_pil(gray).mode == "L"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
