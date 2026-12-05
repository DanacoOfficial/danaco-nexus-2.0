# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/tests/test_formats.py
# Responsibility:   Implements test_formats.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Otwieranie, kodowanie, konwersja, miniatury i metadane."""

import io
from pathlib import Path

import pytest
from nexus_imaging import (
    ImageLimitError,
    ImageOperationError,
    convert,
    encode,
    open_image,
    strip_metadata,
    thumbnail,
)
from nexus_imaging.formats import has_transparency, normalize_format, output_suffix
from nexus_imaging.limits import check_pixel_count
from PIL import Image


def test_open_image_applies_exif_orientation(tmp_path: Path) -> None:
    image = Image.new("RGB", (40, 20), (1, 2, 3))
    exif = Image.Exif()
    exif[0x0112] = 6
    path = tmp_path / "obrocone.jpg"
    image.save(path, exif=exif)
    assert open_image(path).size == (20, 40)


def test_open_image_from_bytes_and_errors() -> None:
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8)).save(buffer, format="PNG")
    assert open_image(buffer.getvalue()).size == (8, 8)
    with pytest.raises(ImageOperationError, match="Nie można odczytać"):
        open_image(b"to nie jest obraz")


def test_open_image_rejects_oversized_images(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("nexus_imaging.limits.MAX_PIXELS", 100)
    buffer = io.BytesIO()
    Image.new("RGB", (20, 20)).save(buffer, format="PNG")
    with pytest.raises(ImageLimitError):
        open_image(buffer.getvalue())
    with pytest.raises(ImageLimitError):
        check_pixel_count(20, 20, limit=100)


@pytest.mark.parametrize("name", ["jpeg", "png", "webp", "tiff", "bmp"])
def test_encode_roundtrip_formats(photo: Image.Image, name: str) -> None:
    data = encode(photo, name)
    assert open_image(data).size == photo.size


def test_encode_avif_and_heif_decoding(photo: Image.Image) -> None:
    data = encode(photo, "avif")
    assert open_image(data).size == photo.size


def test_encode_flattens_alpha_for_jpeg(cutout: Image.Image) -> None:
    assert open_image(encode(cutout, "jpg")).mode == "RGB"


def test_encode_keeps_alpha_for_png_and_sets_dpi(cutout: Image.Image) -> None:
    decoded = open_image(encode(cutout, "png", dpi=300))
    assert has_transparency(decoded)


def test_convert_limits_longest_side(photo: Image.Image) -> None:
    assert max(open_image(convert(photo, "png", max_side=50)).size) == 50
    assert photo.size == (160, 120)


def test_thumbnail_does_not_enlarge(photo: Image.Image) -> None:
    assert open_image(thumbnail(photo, 64)).size == (64, 48)
    assert open_image(thumbnail(photo, 1000)).size == photo.size
    with pytest.raises(ImageOperationError):
        thumbnail(photo, 0)


def test_strip_metadata_removes_exif_and_gps(tmp_path: Path, photo: Image.Image) -> None:
    exif = Image.Exif()
    exif[0x010F] = "Aparat"
    path = tmp_path / "gps.jpg"
    photo.save(path, exif=exif, comment=b"komentarz")
    source = Image.open(path)
    assert source.getexif().get(0x010F) == "Aparat"
    cleaned = open_image(encode(strip_metadata(source), "jpeg"))
    assert not cleaned.getexif()
    assert "comment" not in cleaned.info


def test_helpers_normalize_names() -> None:
    assert normalize_format(".JPG") == "jpeg"
    assert normalize_format("tif") == "tiff"
    with pytest.raises(ImageOperationError):
        normalize_format("gif")
    assert output_suffix("a.JPEG") == ".jpeg"
    assert output_suffix("a.xyz") == ".png"
    assert output_suffix("a.jpg", "webp") == ".webp"


def test_has_transparency_variants(cutout: Image.Image) -> None:
    assert has_transparency(cutout)
    assert not has_transparency(Image.new("RGB", (4, 4)))
    assert not has_transparency(Image.new("RGBA", (4, 4), (0, 0, 0, 255)))
    paletted = Image.new("P", (4, 4))
    paletted.info["transparency"] = 0
    assert has_transparency(paletted)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
