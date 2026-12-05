# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/tests/determinism_runner.py
# Responsibility:   Implements determinism_runner.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wykonuje 12 operacji i wypisuje SHA-256 wyniku każdej (uruchamiany w osobnym procesie)."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import nexus_imaging as ni
import numpy as np
from nexus_imaging.arrays import bgr_to_pil, pil_to_bgr
from nexus_imaging.inpaint import regions_mask
from PIL import Image

_spec = importlib.util.spec_from_file_location("samples", Path(__file__).with_name("conftest.py"))
if _spec is None or _spec.loader is None:
    raise RuntimeError("Nie można wczytać conftest.py z obrazami próbnymi.")
_samples = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_samples)
make_cutout, make_document, make_photo = (
    _samples.make_cutout,
    _samples.make_document,
    _samples.make_photo,
)


def digest(value: Image.Image | np.ndarray | bytes) -> str:
    if isinstance(value, Image.Image):
        value = ni.encode(value, "png")
    elif isinstance(value, np.ndarray):
        value = value.tobytes()
    return hashlib.sha256(value).hexdigest()


def operations() -> dict[str, str]:
    photo = make_photo()
    bgr = pil_to_bgr(photo)
    document = pil_to_bgr(make_document())
    mask = regions_mask(photo.size, [(0.3, 0.25, 0.3, 0.25)])
    adjust = ni.AdjustOptions(
        white_balance=0.8,
        auto_levels=True,
        shadows=0.3,
        local_contrast=0.5,
        saturation=1.2,
        sharpen=0.5,
    )
    return {
        "crop": digest(ni.crop(photo, (10, 10, 100, 90))),
        "rotate": digest(ni.rotate(photo, 33)),
        "resize": digest(ni.resize(photo, width=77)),
        "aspect_crop": digest(ni.aspect_crop(photo, "1:1")),
        "adjust": digest(ni.adjust_photo(bgr, adjust)),
        "straighten_verticals": digest(ni.straighten_verticals(bgr)[0]),
        "retouch_portrait": digest(ni.retouch_portrait(bgr)),
        "erase_simple": digest(ni.erase_with_mask(photo, mask)),
        "background_replace": digest(ni.compose_background(make_cutout(), "gradient", angle=45)),
        "convert": digest(ni.convert(photo, "webp", max_side=100)),
        "metadata_strip": digest(ni.encode(ni.strip_metadata(photo), "jpeg")),
        "thumbnail": digest(ni.thumbnail(photo, 64)),
        "clean_scan": digest(ni.clean_scan(document)[0]),
        "analyze_image": digest(json.dumps(ni.analyze_image(bgr), sort_keys=True).encode()),
        "bgr_roundtrip": digest(bgr_to_pil(bgr)),
    }


if __name__ == "__main__":
    print(json.dumps(operations(), sort_keys=True))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
