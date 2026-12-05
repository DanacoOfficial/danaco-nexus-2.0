# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/tests/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wspólne obrazy testowe: deterministyczne, syntetyczne, bez plików binarnych."""

from __future__ import annotations

import numpy as np
import pytest
from PIL import Image


def make_photo(width: int = 160, height: int = 120, seed: int = 7) -> Image.Image:
    """Funkcja zwraca gradient z drobnym szumem i jasnym prostokątem."""
    rng = np.random.default_rng(seed)
    xs = np.linspace(40, 200, width, dtype=np.float32)[None, :, None]
    ys = np.linspace(30, 180, height, dtype=np.float32)[:, None, None]
    base = np.concatenate([xs + 0 * ys, ys + 0 * xs, (xs + ys) / 2], axis=2)
    noisy = np.clip(base + rng.normal(0, 4, base.shape), 0, 255).astype(np.uint8)
    noisy[30:60, 50:100] = (230, 210, 190)
    return Image.fromarray(noisy, "RGB")


def make_cutout(size: tuple[int, int] = (80, 60)) -> Image.Image:
    """Funkcja zwraca czerwone koło na przezroczystym tle."""
    width, height = size
    ys, xs = np.mgrid[0:height, 0:width]
    inside = (xs - width / 2) ** 2 + (ys - height / 2) ** 2 < (min(size) / 3) ** 2
    pixels = np.zeros((height, width, 4), np.uint8)
    pixels[inside] = (220, 20, 20, 255)
    return Image.fromarray(pixels, "RGBA")


def make_document(width: int = 400, height: int = 300) -> Image.Image:
    """Funkcja zwraca białą kartkę z poziomymi liniami tekstu."""
    page = np.full((height, width, 3), 245, np.uint8)
    for row in range(40, height - 30, 22):
        page[row : row + 8, 30 : width - 30] = 30
    return Image.fromarray(page, "RGB")


@pytest.fixture
def photo() -> Image.Image:
    return make_photo()


@pytest.fixture
def cutout() -> Image.Image:
    return make_cutout()


@pytest.fixture
def document() -> Image.Image:
    return make_document()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
