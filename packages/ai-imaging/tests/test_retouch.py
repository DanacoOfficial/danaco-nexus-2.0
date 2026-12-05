# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/tests/test_retouch.py
# Responsibility:   Implements test_retouch.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Retusz portretu."""

import numpy as np
from nexus_imaging import RetouchOptions, retouch_portrait
from nexus_imaging.retouch import skin_mask, smooth_skin


def _skin_patch() -> np.ndarray:
    rng = np.random.default_rng(5)
    base = np.zeros((120, 120, 3), np.uint8)
    base[:, :] = (120, 150, 200)
    return np.clip(base + rng.normal(0, 10, base.shape), 0, 255).astype(np.uint8)


def test_skin_mask_covers_skin_tones_only() -> None:
    patch = _skin_patch()
    blue = np.zeros((120, 120, 3), np.uint8)
    blue[:, :] = (220, 40, 20)
    assert skin_mask(patch).mean() > 0.5
    assert skin_mask(blue).mean() < 0.05


def test_smooth_skin_reduces_texture_variance() -> None:
    patch = _skin_patch()
    assert smooth_skin(patch, 0.8).std() < patch.std()
    assert smooth_skin(patch, 0.0) is patch


def test_retouch_portrait_defaults_and_custom_options() -> None:
    patch = _skin_patch()
    default = retouch_portrait(patch)
    assert default.shape == patch.shape and not np.array_equal(default, patch)
    off = RetouchOptions(skin_smoothing=0, brighten=0, warmth=0, sharpen=0)
    plain = retouch_portrait(patch, off)
    assert np.array_equal(plain, patch)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
