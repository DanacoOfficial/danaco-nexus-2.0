# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/support/scans.py
# Responsibility:   Implements scans.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Syntetyczne skany i dokumenty dla testów OCR i narzędzi."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import cv2
import numpy as np
import pymupdf
import pytest
from nexus_agent.ocr.pdf_processor import find_text_layer_font

SAMPLE_TEXT = (
    "Umowa o świadczenie usług nr 17/2026\n"
    "zawarta w dniu 12 września 2026 r. w Łodzi pomiędzy:\n"
    "Przedsiębiorstwem Handlowym Żuraw Sp. z o.o. z siedzibą w Gdańsku,\n"
    "a firmą Ćma Grzegorz Łęcki, zwaną dalej Wykonawcą.\n"
    "§ 1. Przedmiot umowy\n"
    "Wykonawca zobowiązuje się do przeprowadzenia przeglądu technicznego.\n"
    "Łączne wynagrodzenie wynosi 12 450,00 zł brutto.\n"
    "Zażółć gęślą jaźń, pchnąć w tę łódź jeża lub ośm skrzyń fig.\n"
)
FONT_FILE = str(find_text_layer_font())
HAS_TESSERACT = (
    shutil.which("tesseract") is not None
    or Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe").is_file()
)

requires_tesseract = pytest.mark.skipif(not HAS_TESSERACT, reason="Brak programu Tesseract")


def requires_program(name: str) -> pytest.MarkDecorator:
    """Pomija test, gdy program narzędziowy nie jest zainstalowany."""
    return pytest.mark.skipif(shutil.which(name) is None, reason=f"Brak programu {name}")


def character_error_rate(expected: str, actual: str) -> float:
    """Funkcja zwraca współczynnik błędów znakowych (odległość Levenshteina / długość wzorca)."""
    a = re.sub(r"\s+", " ", expected).strip()
    b = re.sub(r"\s+", " ", actual).strip()
    previous = list(range(len(b) + 1))
    for i, char_a in enumerate(a, 1):
        current = [i]
        for j, char_b in enumerate(b, 1):
            current.append(
                min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (char_a != char_b))
            )
        previous = current
    return previous[-1] / max(len(a), 1)


def render_text_image(
    text: str = SAMPLE_TEXT,
    dpi: int = 300,
    skew: float = 0.0,
    rotate_clockwise: int = 0,
    noise: float = 0.0,
    font_size: float = 12,
) -> np.ndarray:
    """Funkcja zwraca stronę A4 z tekstem jako obraz w skali szarości (symulacja skanu)."""
    with pymupdf.open() as document:
        page = document.new_page(width=595, height=842)
        page.insert_font(fontname="doc", fontfile=FONT_FILE)
        page.insert_textbox(
            pymupdf.Rect(60, 70, 540, 800), text, fontname="doc", fontsize=font_size, lineheight=1.6
        )
        pixmap = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY)
        image = np.frombuffer(pixmap.samples, np.uint8).reshape(pixmap.height, pixmap.width).copy()
    if skew:
        height, width = image.shape
        matrix = cv2.getRotationMatrix2D((width / 2, height / 2), skew, 1.0)
        image = cv2.warpAffine(image, matrix, (width, height), borderValue=255)
    if noise:
        generator = np.random.default_rng(7)
        image = np.clip(image + generator.normal(0, noise, image.shape), 0, 255).astype(np.uint8)
    if rotate_clockwise:
        image = np.ascontiguousarray(np.rot90(image, k=-(rotate_clockwise // 90)))
    return image


def write_image(path: Path, image: np.ndarray, quality: int = 92) -> Path:
    """Zapisuje obraz (obsługuje ścieżki ze znakami spoza ASCII)."""
    params = [cv2.IMWRITE_JPEG_QUALITY, quality] if path.suffix.lower() in {".jpg", ".jpeg"} else []
    ok, data = cv2.imencode(path.suffix, image, params)
    assert ok
    path.write_bytes(data.tobytes())
    return path


def write_scanned_pdf(path: Path, images: list[np.ndarray], dpi: int = 300) -> Path:
    """PDF, którego strony zawierają wyłącznie obrazy."""
    with pymupdf.open() as document:
        for image in images:
            ok, encoded = cv2.imencode(".png", image)
            assert ok
            height, width = image.shape[:2]
            page = document.new_page(width=width * 72 / dpi, height=height * 72 / dpi)
            page.insert_image(page.rect, stream=encoded.tobytes())
        document.save(path)
    return path


def write_text_pdf(path: Path, pages: list[str]) -> Path:
    """PDF z widocznym tekstem cyfrowym (jedna pozycja listy = jedna strona)."""
    with pymupdf.open() as document:
        for text in pages:
            page = document.new_page(width=595, height=842)
            page.insert_font(fontname="doc", fontfile=FONT_FILE)
            page.insert_textbox(pymupdf.Rect(60, 60, 540, 800), text, fontname="doc", fontsize=12)
        document.save(path)
    return path

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
