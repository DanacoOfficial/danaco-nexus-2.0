# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/src/nexus_imaging/formats.py
# Responsibility:   Implements formats.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Otwieranie, kodowanie, konwersja, miniatury i usuwanie metadanych obrazów."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Literal

import numpy as np
import pillow_heif
from PIL import Image, ImageOps

from nexus_imaging.errors import ImageOperationError
from nexus_imaging.limits import check_pixel_count

pillow_heif.register_heif_opener()

ImageFormat = Literal["jpeg", "png", "webp", "tiff", "bmp", "avif"]
JPEG_QUALITY = 92
RASTER_SUFFIXES = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}
_PILLOW_NAMES: dict[ImageFormat, str] = {
    "jpeg": "JPEG",
    "png": "PNG",
    "webp": "WEBP",
    "tiff": "TIFF",
    "bmp": "BMP",
    "avif": "AVIF",
}
_CANONICAL: dict[str, ImageFormat] = {
    "jpeg": "jpeg",
    "jpg": "jpeg",
    "png": "png",
    "webp": "webp",
    "tiff": "tiff",
    "tif": "tiff",
    "bmp": "bmp",
    "avif": "avif",
}
_NO_ALPHA = {"jpeg", "bmp"}


def open_image(source: Path | bytes) -> Image.Image:
    """Otwiera obraz (w tym HEIC i AVIF) z uwzględnieniem orientacji EXIF.

    Rozmiar jest sprawdzany przed dekodowaniem pikseli.
    """
    stream: Path | io.BytesIO = io.BytesIO(source) if isinstance(source, bytes) else source
    try:
        with Image.open(stream) as image:
            check_pixel_count(image.width, image.height)
            image.load()
            return ImageOps.exif_transpose(image)
    except (OSError, Image.DecompressionBombError) as error:
        raise ImageOperationError(f"Nie można odczytać obrazu: {error}") from error


def normalize_format(name: str) -> ImageFormat:
    """Sprowadza nazwę formatu lub rozszerzenie (``jpg``, ``.PNG``) do nazwy kanonicznej."""
    canonical = _CANONICAL.get(name.lower().lstrip("."))
    if canonical is None:
        raise ImageOperationError(f"Nieobsługiwany format obrazu: {name}")
    return canonical


def output_suffix(name: str, requested: str | None = None) -> str:
    """Funkcja zwraca rozszerzenie wyniku: żądane albo źródłowe, a dla nieznanego ``.png``."""
    if requested:
        return "." + requested.lower().lstrip(".")
    suffix = Path(name).suffix.lower()
    return suffix if suffix in RASTER_SUFFIXES else ".png"


def has_transparency(image: Image.Image) -> bool:
    """Czy obraz ma kanał alfa z przezroczystymi pikselami."""
    paletted = image.mode == "P" and "transparency" in image.info
    if image.mode not in ("RGBA", "LA", "PA") and not paletted:
        return False
    alpha = np.asarray(image.convert("RGBA").getchannel("A"))
    return bool(alpha.min() < 250)


def strip_metadata(image: Image.Image) -> Image.Image:
    """Funkcja zwraca kopię obrazu z samymi pikselami: bez EXIF, GPS, profilu ICC i komentarzy."""
    clean = image.copy()
    clean.info = {}
    return clean


def encode(
    image: Image.Image,
    image_format: str,
    *,
    quality: int = JPEG_QUALITY,
    dpi: float | None = None,
) -> bytes:
    """Koduje obraz do bajtów; metadane źródła nie są przenoszone."""
    name = normalize_format(image_format)
    if name in _NO_ALPHA and image.mode not in ("RGB", "L"):
        image = image.convert("RGB")
    params: dict[str, object] = {}
    if dpi:
        params["dpi"] = (dpi, dpi)
    if name in ("jpeg", "webp", "avif"):
        params["quality"] = quality
    if name == "jpeg":
        params.update(optimize=True, subsampling=0)
    elif name == "png":
        params["optimize"] = True
    elif name == "tiff":
        params["compression"] = "tiff_lzw"
    buffer = io.BytesIO()
    image.save(buffer, format=_PILLOW_NAMES[name], **params)
    return buffer.getvalue()


def convert(
    image: Image.Image,
    target_format: str,
    *,
    max_side: int | None = None,
    quality: int = 90,
) -> bytes:
    """Zamienia obraz na inny format, opcjonalnie zmniejszając dłuższy bok."""
    if max_side:
        image = image.copy()
        image.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    return encode(image, target_format, quality=quality)


def thumbnail(
    image: Image.Image, side: int, image_format: str = "webp", quality: int = 80
) -> bytes:
    """Funkcja zwraca miniaturę o dłuższym boku co najwyżej ``side`` px (bez powiększania)."""
    if side < 1:
        raise ImageOperationError("Bok miniatury musi być dodatni.")
    return convert(image, image_format, max_side=side, quality=quality)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
