# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/tests/test_inpaint.py
# Responsibility:   Implements test_inpaint.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Gumka (przeniesione z test_tworczy.py i test_obrazy_gumka.py)."""

import base64
import io

import numpy as np
import pytest
from nexus_imaging import ImageLimitError, ImageOperationError, erase_with_mask
from nexus_imaging.inpaint import regions_mask
from nexus_imaging.limits import MAX_MASK_BYTES, decode_mask
from PIL import Image


def _mask_data_url(size: tuple[int, int], rectangle: tuple[int, int, int, int]) -> str:
    """Funkcja zwraca maskę jak z płótna edytora: tło jest przezroczyste, a zamalowany obszar
    nieprzezroczysty."""
    mask = Image.new("RGBA", size, (0, 0, 0, 0))
    mask.paste((255, 45, 85, 255), rectangle)
    buffer = io.BytesIO()
    mask.save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def test_erase_with_mask_restores_surroundings() -> None:
    image = Image.new("RGB", (120, 90), (40, 160, 90))
    image.paste((250, 250, 250), (50, 35, 70, 55))
    mask = regions_mask(image.size, [(50 / 120, 35 / 90, 20 / 120, 20 / 90)])
    result = np.asarray(erase_with_mask(image, mask)).astype(int)
    assert np.abs(result[38:52, 53:67] - np.array([40, 160, 90])).max() < 25


def test_erase_rejects_empty_mask() -> None:
    image = Image.new("RGB", (120, 90), (40, 160, 90))
    with pytest.raises(ImageOperationError, match="pusta"):
        erase_with_mask(image, Image.new("L", image.size, 0))


def test_erase_keeps_alpha_and_supports_ns_method(cutout: Image.Image) -> None:
    mask = regions_mask(cutout.size, [(0.4, 0.4, 0.2, 0.2)])
    result = erase_with_mask(cutout, mask, method="ns", radius=3)
    assert result.mode == "RGBA"
    assert result.getchannel("A").tobytes() == cutout.getchannel("A").tobytes()


def test_mask_from_canvas_data_url_is_decoded_and_erases() -> None:
    mask = decode_mask(_mask_data_url((80, 60), (35, 25, 45, 35)))
    assert mask.mode == "L" and mask.getpixel((40, 30)) == 255 and mask.getpixel((1, 1)) == 0
    image = Image.new("RGB", (80, 60), (10, 90, 200))
    assert np.asarray(erase_with_mask(image, mask, radius=5)).shape == (60, 80, 3)


def test_opaque_mask_is_converted_to_grayscale() -> None:
    buffer = io.BytesIO()
    Image.new("RGB", (4, 4), (255, 255, 255)).save(buffer, format="PNG")
    mask = decode_mask(base64.b64encode(buffer.getvalue()).decode())
    assert mask.getpixel((0, 0)) == 255


def test_invalid_masks_are_rejected() -> None:
    with pytest.raises(ImageOperationError):
        decode_mask("data:image/png;base64,AAAA")
    with pytest.raises(ImageOperationError):
        decode_mask("data:image/png;base64,@@@")
    too_big = base64.b64encode(b"\0" * (MAX_MASK_BYTES + 1)).decode()
    with pytest.raises(ImageLimitError):
        decode_mask(too_big)


def test_mask_with_too_many_pixels_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("nexus_imaging.limits.MAX_MASK_PIXELS", 10)
    with pytest.raises(ImageLimitError):
        decode_mask(_mask_data_url((80, 60), (1, 1, 5, 5)))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
