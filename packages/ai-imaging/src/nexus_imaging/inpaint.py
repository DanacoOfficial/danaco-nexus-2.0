# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/src/nexus_imaging/inpaint.py
# Responsibility:   Implements inpaint.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Gumka: usuwanie obszaru maski i odtwarzanie go z otoczenia (cv2.inpaint)."""

from __future__ import annotations

from typing import Literal

import cv2
import numpy as np
from PIL import Image

from nexus_imaging.arrays import Array
from nexus_imaging.errors import ImageOperationError

InpaintMethod = Literal["telea", "ns"]


def regions_mask(
    size: tuple[int, int], regions: list[tuple[float, float, float, float]]
) -> Image.Image:
    """Funkcja buduje maskę z prostokątów podanych ułamkami wymiarów (x, y, szerokość, wysokość)."""
    width, height = size
    mask = np.zeros((height, width), np.uint8)
    for x, y, w, h in regions:
        left, top = round(x * width), round(y * height)
        right, bottom = round((x + w) * width), round((y + h) * height)
        mask[max(0, top) : min(height, bottom), max(0, left) : min(width, right)] = 255
    return Image.fromarray(mask, "L")


def erase_with_mask(
    image: Image.Image, mask: Image.Image, method: InpaintMethod = "telea", radius: int = 9
) -> Image.Image:
    """Usuwa obszar maski (biel = usuń) i odtwarza go z otoczenia."""
    rgba = image.convert("RGBA")
    alpha = rgba.getchannel("A")
    mask_array = np.asarray(mask.convert("L").resize(rgba.size, Image.Resampling.NEAREST))
    binary: Array = (mask_array > 127).astype(np.uint8) * 255
    if not binary.any():
        raise ImageOperationError("Maska jest pusta - zaznacz obszar do usunięcia.")
    binary = cv2.dilate(binary, np.ones((3, 3), np.uint8), iterations=2)
    bgr = cv2.cvtColor(np.asarray(rgba.convert("RGB")), cv2.COLOR_RGB2BGR)
    flag = cv2.INPAINT_TELEA if method == "telea" else cv2.INPAINT_NS
    repaired = cv2.inpaint(bgr, binary, max(1, min(int(radius), 50)), flag)
    result = Image.fromarray(cv2.cvtColor(repaired, cv2.COLOR_BGR2RGB), "RGB")
    if image.mode in ("RGBA", "LA", "P") and alpha.getextrema() != (255, 255):
        result = result.convert("RGBA")
        result.putalpha(alpha)
    return result

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
