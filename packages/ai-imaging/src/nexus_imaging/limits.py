# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/src/nexus_imaging/limits.py
# Responsibility:   Implements limits.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Limity rozmiaru obrazów i masek oraz ochrona przed bombą dekompresyjną."""

from __future__ import annotations

import base64
import binascii
import io

from PIL import Image

from nexus_imaging.errors import ImageLimitError, ImageOperationError

MAX_PIXELS = 40_000_000
MAX_MASK_BYTES = 20 * 1024 * 1024
MAX_MASK_PIXELS = 60_000_000


def check_pixel_count(width: int, height: int, limit: int | None = None) -> None:
    """Odrzuca obraz o liczbie pikseli większej niż ``limit`` (domyślnie ``MAX_PIXELS``)."""
    if width * height > (MAX_PIXELS if limit is None else limit):
        raise ImageLimitError(f"Obraz jest zbyt duży ({width}×{height}).")


def decode_mask(data_url: str) -> Image.Image:
    """Dekoduje maskę gumki z data URL (albo samego base64) do obrazu ``L``.

    Maska z płótna edytora oznacza zamalowany obszar nieprzezroczystością, więc
    gdy ma kanał alfa z przezroczystymi pikselami, to alfa jest maską.
    """
    _, _, encoded = data_url.partition("base64,")
    try:
        raw = base64.b64decode(encoded or data_url, validate=True)
    except (binascii.Error, ValueError) as error:
        raise ImageOperationError("Nieprawidłowa maska.") from error
    if len(raw) > MAX_MASK_BYTES:
        raise ImageLimitError("Maska jest zbyt duża.")
    try:
        with Image.open(io.BytesIO(raw)) as mask:
            check_pixel_count(mask.width, mask.height, MAX_MASK_PIXELS)
            mask.load()
            if mask.mode in ("RGBA", "LA") and mask.getchannel("A").getextrema() != (255, 255):
                return mask.getchannel("A")
            return mask.convert("L")
    except OSError as error:
        raise ImageOperationError("Maska nie jest obrazem.") from error

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
