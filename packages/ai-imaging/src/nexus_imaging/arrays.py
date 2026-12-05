# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/src/nexus_imaging/arrays.py
# Responsibility:   Implements arrays.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Konwersje między obrazami Pillow a tablicami OpenCV (BGR ``uint8``)."""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np
from numpy.typing import NDArray
from PIL import Image

Bgr = NDArray[Any]
Array = NDArray[Any]


def pil_to_bgr(image: Image.Image) -> Bgr:
    """Konwersja obrazu Pillow do BGR ``uint8``."""
    rgb = np.asarray(image.convert("RGB"))
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def bgr_to_rgb(image: Bgr) -> Bgr:
    """Konwersja BGR do RGB."""
    return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)


def bgr_to_pil(image: Bgr) -> Image.Image:
    """Funkcja zamienia tablicę BGR albo skali szarości na obraz Pillow."""
    if image.ndim == 2:
        return Image.fromarray(image)
    return Image.fromarray(bgr_to_rgb(image))


ANALYSIS_SIDE = 1600


def downscale(image: Bgr, side: int = ANALYSIS_SIDE) -> Bgr:
    """Zmniejsza obraz tak, by dłuższy bok miał co najwyżej ``side`` px."""
    height, width = image.shape[:2]
    scale = min(1.0, side / max(height, width))
    if scale >= 1.0:
        return image
    return cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
