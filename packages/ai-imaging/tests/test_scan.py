# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/tests/test_scan.py
# Responsibility:   Implements test_scan.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Czyszczenie skanów dokumentów i pomocniki OCR."""

import cv2
import numpy as np
import pytest
from nexus_imaging import ScanOptions, clean_scan
from nexus_imaging.arrays import pil_to_bgr
from nexus_imaging.document import (
    adaptive_threshold,
    binarize_for_analysis,
    estimate_noise_sigma,
    estimate_skew_angle,
    normalize_background,
    remove_scanner_edges,
)
from PIL import Image


def _gray(document: Image.Image) -> np.ndarray:
    return cv2.cvtColor(pil_to_bgr(document), cv2.COLOR_BGR2GRAY)


def test_noise_sigma_zero_for_tiny_and_flat_images() -> None:
    assert estimate_noise_sigma(np.zeros((2, 2), np.uint8)) == 0.0
    assert estimate_noise_sigma(np.full((50, 50), 100, np.uint8)) == 0.0


def test_noise_sigma_grows_with_noise() -> None:
    rng = np.random.default_rng(2)
    calm = np.clip(128 + rng.normal(0, 2, (100, 100)), 0, 255).astype(np.uint8)
    loud = np.clip(128 + rng.normal(0, 20, (100, 100)), 0, 255).astype(np.uint8)
    assert estimate_noise_sigma(loud) > estimate_noise_sigma(calm)


def test_skew_angle_matches_rotation(document: Image.Image) -> None:
    straight = binarize_for_analysis(_gray(document))
    assert abs(estimate_skew_angle(straight)) < 0.3
    tilted = binarize_for_analysis(
        _gray(document.rotate(4, fillcolor=(245, 245, 245), resample=Image.Resampling.BICUBIC))
    )
    assert estimate_skew_angle(tilted) == pytest.approx(-4, abs=1.0)


def test_skew_angle_of_blank_page_is_zero() -> None:
    assert estimate_skew_angle(np.zeros((100, 100), np.uint8)) == 0.0


def test_scanner_edges_are_whitened() -> None:
    page = np.full((200, 200), 240, np.uint8)
    page[:, :12] = 5
    page[80:90, 80:120] = 10
    cleaned = remove_scanner_edges(page, binarize_for_analysis(page))
    assert cleaned[100, 3] == 255 and cleaned[85, 100] == 10
    clean_page = np.full((100, 100), 240, np.uint8)
    assert remove_scanner_edges(clean_page, binarize_for_analysis(clean_page)) is clean_page


def test_background_normalization_flattens_shadow() -> None:
    page = np.tile(np.linspace(120, 250, 200, dtype=np.uint8), (200, 1))
    page[90:100, 50:150] = 40
    normalized = normalize_background(page)
    assert float(normalized[:, 0].mean()) > 200 and float(normalized[:, -1].mean()) > 200
    assert normalized[95, 100] < 120


def test_adaptive_threshold_is_binary(document: Image.Image) -> None:
    binary = adaptive_threshold(_gray(document), 300)
    assert set(np.unique(binary)) <= {0, 255}


@pytest.mark.parametrize("mode", ["color", "grayscale", "black_white"])
def test_clean_scan_output_modes(document: Image.Image, mode: str) -> None:
    result, _ = clean_scan(pil_to_bgr(document), ScanOptions(output_mode=mode))  # type: ignore[arg-type]
    assert result.ndim == (3 if mode == "color" else 2)
    if mode == "black_white":
        assert set(np.unique(result)) <= {0, 255}


def test_clean_scan_straightens_and_reports(document: Image.Image) -> None:
    tilted = document.rotate(4, fillcolor=(245, 245, 245), resample=Image.Resampling.BICUBIC)
    result, applied = clean_scan(pil_to_bgr(tilted))
    assert applied["deskew_degrees"] == pytest.approx(4, abs=1.0)
    remaining = estimate_skew_angle(binarize_for_analysis(result))
    assert abs(remaining) < 1.0


def test_clean_scan_crops_photographed_page() -> None:
    table = np.full((600, 800, 3), 60, np.uint8)
    corners = np.array([[150, 80], [650, 120], [620, 520], [120, 480]], np.int32)
    cv2.fillConvexPoly(table, corners, (250, 250, 250))
    _, applied = clean_scan(table, ScanOptions(denoise=False, deskew=False))
    assert applied["perspective_corrected"] is True


def test_clean_scan_without_optional_steps(document: Image.Image) -> None:
    options = ScanOptions(
        crop_document=False,
        deskew=False,
        denoise=False,
        normalize_background=False,
        remove_scanner_borders=False,
        sharpen=0.0,
    )
    result, applied = clean_scan(pil_to_bgr(document), options)
    assert applied == {} and result.ndim == 2


def test_clean_scan_color_without_background_normalization(document: Image.Image) -> None:
    options = ScanOptions(
        crop_document=False,
        deskew=False,
        denoise=False,
        normalize_background=False,
        output_mode="color",
        sharpen=0.0,
    )
    result, _ = clean_scan(pil_to_bgr(document), options)
    assert np.array_equal(result, pil_to_bgr(document))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
