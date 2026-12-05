# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/tests/test_adjust.py
# Responsibility:   Implements test_adjust.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Korekty tonalne i barwne."""

import numpy as np
import pytest
from nexus_imaging import AdjustOptions, adjust_photo
from nexus_imaging.adjust import (
    adjust_exposure,
    adjust_saturation,
    auto_exposure,
    auto_levels,
    denoise,
    local_contrast,
    shadows_highlights,
    sharpen,
    warm_tone,
    white_balance,
)
from nexus_imaging.arrays import pil_to_bgr
from PIL import Image


def _mean(image: np.ndarray) -> float:
    return float(image.mean())


def test_default_options_do_not_change_image(photo: Image.Image) -> None:
    bgr = pil_to_bgr(photo)
    assert np.array_equal(adjust_photo(bgr, AdjustOptions()), bgr)


def test_exposure_brightens_and_darkens(photo: Image.Image) -> None:
    bgr = pil_to_bgr(photo)
    assert _mean(adjust_exposure(bgr, 1.0)) > _mean(bgr) > _mean(adjust_exposure(bgr, -1.0))
    assert adjust_exposure(bgr, 0.0) is bgr


def test_auto_exposure_moves_median_toward_target() -> None:
    dark = np.full((50, 50, 3), 40, np.uint8)
    assert _mean(auto_exposure(dark)) > 40
    white = np.full((50, 50, 3), 255, np.uint8)
    assert np.array_equal(auto_exposure(white), white)


def test_white_balance_removes_color_cast() -> None:
    tinted = np.zeros((60, 60, 3), np.uint8)
    tinted[:, :] = (160, 120, 100)
    corrected = white_balance(tinted)
    spread_before = float(np.ptp(tinted[0, 0].astype(int)))
    assert float(np.ptp(corrected[0, 0].astype(int))) < spread_before


def test_auto_levels_stretches_range_but_skips_flat_images() -> None:
    gradient = np.tile(np.linspace(100, 140, 80, dtype=np.uint8), (40, 1))
    bgr = np.dstack([gradient] * 3)
    stretched = auto_levels(bgr)
    assert float(np.ptp(stretched)) > float(np.ptp(bgr))
    flat = np.full((10, 10, 3), 90, np.uint8)
    assert auto_levels(flat) is flat


def test_shadows_lift_and_highlights_cut(photo: Image.Image) -> None:
    bgr = pil_to_bgr(photo)
    assert _mean(shadows_highlights(bgr, 1.0, 0.0)) > _mean(bgr)
    assert _mean(shadows_highlights(bgr, 0.0, 1.0)) < _mean(bgr)


def test_saturation_scales_both_directions() -> None:
    color = np.zeros((20, 20, 3), np.uint8)
    color[:, :] = (120, 90, 200)
    boosted = adjust_saturation(color, 1.5)
    assert float(np.ptp(boosted[0, 0].astype(int))) > float(np.ptp(color[0, 0].astype(int)))
    assert float(np.ptp(adjust_saturation(color, 0.0)[0, 0].astype(int))) == 0
    assert adjust_saturation(color, 1.0) is color


def test_local_contrast_sharpen_and_warm_tone(photo: Image.Image) -> None:
    bgr = pil_to_bgr(photo)
    assert local_contrast(bgr, 0.5).shape == bgr.shape
    assert sharpen(bgr, 0.0) is bgr
    assert not np.array_equal(sharpen(bgr, 1.0), bgr)
    warmer = warm_tone(bgr, 1.0)
    assert warmer[:, :, 2].mean() > bgr[:, :, 2].mean() - 1
    assert warm_tone(bgr, 0.0) is bgr


def test_denoise_reduces_noise() -> None:
    rng = np.random.default_rng(3)
    noisy = np.clip(128 + rng.normal(0, 12, (64, 64, 3)), 0, 255).astype(np.uint8)
    assert float(denoise(noisy).std()) < float(noisy.std())


def test_full_pipeline_changes_image_and_keeps_shape(photo: Image.Image) -> None:
    bgr = pil_to_bgr(photo)
    options = AdjustOptions(
        white_balance=1.0,
        auto_levels=True,
        auto_exposure=True,
        exposure_ev=0.3,
        shadows=0.2,
        highlights=0.2,
        local_contrast=0.5,
        saturation=1.3,
        warmth=0.2,
        denoise=0.5,
        sharpen=0.4,
    )
    result = adjust_photo(bgr, options)
    assert result.shape == bgr.shape and not np.array_equal(result, bgr)


@pytest.mark.parametrize("strength", [0.0, 1.0])
def test_local_contrast_strength_bounds(photo: Image.Image, strength: float) -> None:
    assert local_contrast(pil_to_bgr(photo), strength).dtype == np.uint8

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
