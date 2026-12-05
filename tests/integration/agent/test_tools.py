# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_tools.py
# Responsibility:   Implements test_tools.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Testy narzędzi agenta wykonywanych bezpośrednio (bez modelu)."""

from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

import cv2
import numpy as np
import pymupdf
import pytest
from docx import Document as DocxDocument
from nexus_agent import tools as tools_package
from nexus_agent.tools import registry
from nexus_agent.tools.base import ToolError, ToolResult
from nexus_agent.tools.imaging import analyze_image

from support.harness import ToolHarness
from support.scans import (
    SAMPLE_TEXT,
    character_error_rate,
    render_text_image,
    requires_program,
    requires_tesseract,
    write_image,
    write_scanned_pdf,
    write_text_pdf,
)

NBSP = "\u00a0"


def read_image(path: Path, flags: int = cv2.IMREAD_COLOR) -> np.ndarray:
    return cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), flags)


def call(harness: ToolHarness, tool_name: str, /, **arguments: object) -> ToolResult:
    tool = registry.get(tool_name)
    return tool.handler(harness.context(), tool.parse(arguments))


def test_every_tool_has_valid_definition() -> None:
    definitions = registry.definitions()
    assert len(definitions) >= 20
    for definition in definitions:
        assert definition["description"]
        assert definition["input_schema"]["type"] == "object"
        assert set(definition) == {"name", "description", "input_schema"}
        json.dumps(definition)


def test_invalid_input_is_rejected() -> None:
    with pytest.raises(ToolError, match="Nieprawidłowe parametry"):
        registry.get("create_archive").parse({"file_ids": []})
    with pytest.raises(ToolError):
        registry.get("inspect_files").parse({"file_ids": ["a"], "nieznane": 1})


def test_inspect_files_reports_pdf_and_image_quality(harness: ToolHarness, tmp_path: Path) -> None:
    pdf = harness.add(
        write_scanned_pdf(tmp_path / "skan.pdf", [render_text_image(dpi=100)], dpi=100)
    )
    dark = (render_text_image(dpi=100, skew=3) * 0.3).astype(np.uint8)
    image = harness.add(write_image(tmp_path / "ciemny.jpg", dark))
    result = call(harness, "inspect_files", file_ids=[pdf, image])
    first, second = result.data["files"]
    assert first["kind"] == "pdf" and first["looks_scanned"] is True
    assert second["kind"] == "image"
    assert "obraz niedoświetlony" in second["quality"]["assessment"]
    assert len(result.images) == 2


def test_view_pages_limits_page_count(harness: ToolHarness, tmp_path: Path) -> None:
    pdf = harness.add(write_text_pdf(tmp_path / "a.pdf", [f"Strona {i}" for i in range(1, 10)]))
    result = call(harness, "view_pages", file_id=pdf, pages="1-9", max_side=600)
    assert len(result.images) == 6
    assert result.data["shown_pages"] == [1, 2, 3, 4, 5, 6]


def test_extract_text_from_pdf(harness: ToolHarness, tmp_path: Path) -> None:
    pdf = harness.add(write_text_pdf(tmp_path / "a.pdf", ["Pierwsza strona", "Zażółć gęślą jaźń"]))
    result = call(harness, "extract_text", file_id=pdf, pages="2")
    assert "Zażółć gęślą jaźń" in result.data["text"]
    assert "Pierwsza" not in result.data["text"]


@requires_tesseract
def test_ocr_documents_from_photo_jpeg(harness: ToolHarness, tmp_path: Path) -> None:
    image = harness.add(write_image(tmp_path / "Faktura.jpg", render_text_image(noise=8)))
    result = call(
        harness, "ocr_documents", file_ids=[image], outputs=["pdf", "txt"], language="pol"
    )
    names = sorted(output.name for output in result.files)
    assert names == ["Faktura_OCR.pdf", "Faktura_OCR.txt"]
    entry = result.data["results"][0]
    assert entry["status"] == "done"
    assert character_error_rate(SAMPLE_TEXT, entry["text"]) < 0.03


def test_enhance_document_scan_straightens_and_cleans(harness: ToolHarness, tmp_path: Path) -> None:
    source = render_text_image(dpi=150, skew=3.0, noise=12)
    shadow = np.tile(np.linspace(0.55, 1.0, source.shape[1]), (source.shape[0], 1))
    image = harness.add(write_image(tmp_path / "zdjecie.png", (source * shadow).astype(np.uint8)))
    result = call(harness, "enhance_document_scan", file_ids=[image], unpaper=False)
    entry = result.data["results"][0]
    assert entry["deskew_degrees"] == pytest.approx(3.0, abs=0.4)
    cleaned = read_image(result.files[0].path, cv2.IMREAD_GRAYSCALE)
    assert np.median(cleaned[:, : cleaned.shape[1] // 5]) > 230


def test_enhance_photo_corrects_color_cast(harness: ToolHarness, tmp_path: Path) -> None:
    generator = np.random.default_rng(3)
    base = generator.integers(60, 200, size=(400, 600, 3), dtype=np.uint8)
    base = cv2.GaussianBlur(base, (0, 0), 6)
    tinted = np.clip(base.astype(np.int16) + np.array([-25, 0, 30]), 0, 255).astype(np.uint8)
    image = harness.add(write_image(tmp_path / "pokoj.jpg", tinted))
    before = analyze_image(tinted)
    result = call(
        harness, "enhance_photo", file_ids=[image], white_balance=1.0, auto_levels=True, sharpen=0.5
    )
    after = analyze_image(read_image(result.files[0].path))
    assert abs(after["color_cast_b"]) < abs(before["color_cast_b"]) / 2
    assert result.files[0].name == "pokoj_poprawione.jpg"


def test_retouch_portrait_produces_image(harness: ToolHarness, tmp_path: Path) -> None:
    skin = np.full((300, 300, 3), (150, 170, 220), np.uint8)
    noisy = np.clip(skin + np.random.default_rng(1).normal(0, 12, skin.shape), 0, 255).astype(
        np.uint8
    )
    image = harness.add(write_image(tmp_path / "portret.jpg", noisy))
    result = call(harness, "retouch_portrait", file_ids=[image], skin_smoothing=0.6)
    output = read_image(result.files[0].path)
    assert output.std() < noisy.std()


def test_archive_roundtrip_and_zip_slip_protection(harness: ToolHarness, tmp_path: Path) -> None:
    a = harness.add(write_text_pdf(tmp_path / "a.pdf", ["A"]))
    b = harness.add(write_text_pdf(tmp_path / "b.pdf", ["B"]))
    archive = call(harness, "create_archive", file_ids=[a, b], name="wyniki")
    with zipfile.ZipFile(archive.files[0].path) as handle:
        assert sorted(handle.namelist()) == ["a.pdf", "b.pdf"]
    evil = tmp_path / "zly.zip"
    with zipfile.ZipFile(evil, "w") as handle:
        handle.writestr("../../etc/passwd", "x")
        handle.writestr("katalog/dobry.txt", "ok")
    extracted = call(harness, "extract_archive", file_id=harness.add(evil))
    assert [output.name for output in extracted.files] == ["katalog - dobry.txt"]


def test_write_document_docx_and_markdown(harness: ToolHarness) -> None:
    content = "# Podsumowanie\n\n- **Strony:** 3\n- Kwota: 12 450 zł\n\nTreść akapitu."
    docx = call(harness, "write_document", name="Raport", format="docx", content=content)
    paragraphs = [p.text for p in DocxDocument(str(docx.files[0].path)).paragraphs]
    assert paragraphs[0] == "Podsumowanie"
    assert "Strony: 3" in paragraphs
    markdown = call(harness, "write_document", name="Notatka", format="md", content=content)
    assert markdown.files[0].path.read_text(encoding="utf-8") == content


def test_convert_images_to_single_pdf(harness: ToolHarness, tmp_path: Path) -> None:
    ids = [
        harness.add(write_image(tmp_path / f"s{i}.png", render_text_image(dpi=72)))
        for i in range(3)
    ]
    result = call(
        harness, "convert_images", file_ids=ids, target_format="pdf", combine_into_one_pdf=True
    )
    with pymupdf.open(result.files[0].path) as document:
        assert document.page_count == 3


def test_imagemagick_rejects_unsafe_arguments(harness: ToolHarness, tmp_path: Path) -> None:
    image = harness.add(write_image(tmp_path / "a.png", render_text_image(dpi=50)))
    for arguments in (["-write", "/tmp/x.png"], ["@/etc/passwd"], ["msl:/tmp/x"], ["-script", "x"]):
        with pytest.raises(ToolError):
            call(harness, "imagemagick", file_id=image, arguments=arguments)


@requires_program("magick")
def test_imagemagick_runs_allowed_operations(harness: ToolHarness, tmp_path: Path) -> None:
    image = harness.add(write_image(tmp_path / "a.png", render_text_image(dpi=50)))
    result = call(
        harness,
        "imagemagick",
        file_id=image,
        arguments=["-auto-level", "-resize", "50%"],
        output_format="png",
    )
    assert result.files[0].path.stat().st_size > 0


@requires_program("soffice")
def test_convert_documents_docx_to_pdf(harness: ToolHarness) -> None:
    docx = call(harness, "write_document", name="Pismo", format="docx", content="Treść pisma ąęł")
    pdf = call(
        harness,
        "convert_documents",
        file_ids=[harness.add(docx.files[0].path)],
        target_format="pdf",
    )
    with pymupdf.open(pdf.files[0].path) as document:
        assert "Treść pisma ąęł" in document[0].get_text()


@requires_program("unpaper")
def test_scan_cleanup_with_unpaper(harness: ToolHarness, tmp_path: Path) -> None:
    image = harness.add(write_image(tmp_path / "skan.png", render_text_image(dpi=100)))
    result = call(harness, "enhance_document_scan", file_ids=[image], unpaper=True)
    assert result.data["results"][0]["unpaper"] is True


def test_upscale_image_with_realesrgan(harness: ToolHarness, tmp_path: Path) -> None:
    executable = harness.settings.realesrgan_dir / "realesrgan-ncnn-vulkan"
    if not executable.is_file():
        pytest.skip("Brak Real-ESRGAN w środowisku testów")
    small = cv2.resize(render_text_image(dpi=40), (96, 128))
    image = harness.add(write_image(tmp_path / "maly.png", cv2.cvtColor(small, cv2.COLOR_GRAY2BGR)))
    result = call(harness, "upscale_image", file_ids=[image], scale=2, model="anime")
    output = read_image(result.files[0].path)
    assert output.shape[:2] == (256, 192)
    assert result.files[0].name == "maly_x2.png"


def test_diagnostics_know_every_program_called_by_tools() -> None:
    """Lista programów w `doctor` ma nadążać za narzędziami.

    Narzędzie trafia do rejestru niezależnie od tego, czy jego program jest na ścieżce —
    brak wychodzi dopiero przy wywołaniu, czyli już przy użytkowniku. Tak zniknął cały
    skład dokumentów: `typst` leżał poza `PATH` usług i `typeset_document` odmawiał pracy,
    choć widniał w spisie możliwości.
    """

    from nexus_agent.diagnostics.programs import TOOL_PROGRAMS

    directory = Path(tools_package.__file__).resolve().parent
    pattern = re.compile(r'_program\(\s*"([a-z0-9._-]+)"')
    used = {
        name
        for file in directory.glob("*.py")
        for name in pattern.findall(file.read_text(encoding="utf-8"))
    }

    missing = sorted(used - set(TOOL_PROGRAMS))
    assert missing == [], f"dopisz do TOOL_PROGRAMS w diagnostics/programs.py: {missing}"
    redundant = sorted(set(TOOL_PROGRAMS) - used)
    assert redundant == [], f"te programy nie są już wywoływane przez narzędzia: {redundant}"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
