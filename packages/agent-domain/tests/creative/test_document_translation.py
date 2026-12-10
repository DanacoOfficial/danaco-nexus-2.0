# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/creative/test_document_translation.py
# Responsibility:   Implements test_document_translation.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Tłumaczenie dokumentów DOCX, PPTX, PDF i tekstu z zachowaniem formatowania i układu."""

from __future__ import annotations

from pathlib import Path

import docx
import pymupdf
import pytest
from pptx import Presentation
from pptx.util import Inches

from nexus_agent.creative.translation import (
    _join_lines,
    available_rect,
    pdf_blocks,
    translate_document,
)
from nexus_agent.creative.translation_engine import TranslationError


def upper(segments: list[str]) -> list[str]:
    """Funkcja udaje tłumacza: zamienia litery na wielkie i zachowuje znaczniki fragmentów."""
    return [segment.upper() for segment in segments]


def test_docx_keeps_run_formatting_tables_and_headers(tmp_path: Path) -> None:
    source, target = tmp_path / "contract.docx", tmp_path / "contract-en.docx"
    document = docx.Document()
    paragraph = document.add_paragraph()
    paragraph.add_run("Ważne: ").bold = True
    paragraph.add_run("termin ")
    paragraph.add_run("płatności")
    document.add_paragraph("12 345")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Kwota"
    table.cell(0, 1).text = "netto"
    section = document.sections[0]
    section.header.is_linked_to_previous = False
    section.header.paragraphs[0].text = "Nagłówek firmy"
    document.save(str(source))

    count = translate_document(source, target, upper)
    result = docx.Document(str(target))
    first = result.paragraphs[0]
    assert first.text == "WAŻNE: TERMIN PŁATNOŚCI"
    assert first.runs[0].bold is True and first.runs[0].text == "WAŻNE: "
    assert first.runs[1].text == "TERMIN PŁATNOŚCI" and first.runs[2].text == ""
    assert result.paragraphs[1].text == "12 345"
    assert result.tables[0].cell(0, 0).text == "KWOTA"
    assert result.sections[0].header.paragraphs[0].text == "NAGŁÓWEK FIRMY"
    assert count == 4


def test_docx_with_lost_markers_puts_text_in_first_group(tmp_path: Path) -> None:
    source, target = tmp_path / "a.docx", tmp_path / "b.docx"
    document = docx.Document()
    paragraph = document.add_paragraph()
    paragraph.add_run("Pierwszy ").italic = True
    paragraph.add_run("drugi")
    document.save(str(source))
    translate_document(
        source, target, lambda segments: ["First second" for _ in segments]
    )
    runs = docx.Document(str(target)).paragraphs[0].runs
    assert [run.text for run in runs] == ["First second", ""]


def test_pptx_translates_shapes_tables_and_notes(tmp_path: Path) -> None:
    source, target = tmp_path / "slides.pptx", tmp_path / "slides-en.pptx"
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[6])
    box = slide.shapes.add_textbox(Inches(1), Inches(1), Inches(4), Inches(1))
    box.text_frame.text = "Wyniki kwartału"
    table = slide.shapes.add_table(
        1, 2, Inches(1), Inches(3), Inches(4), Inches(1)
    ).table
    table.cell(0, 0).text = "Przychód"
    table.cell(0, 1).text = "100"
    slide.notes_slide.notes_text_frame.text = "Notatka prelegenta"
    presentation.save(str(source))

    assert translate_document(source, target, upper) == 3
    result = Presentation(str(target)).slides[0]
    texts = [shape.text_frame.text for shape in result.shapes if shape.has_text_frame]
    assert texts == ["WYNIKI KWARTAŁU"]
    table_shape = next(shape for shape in result.shapes if shape.has_table)
    assert (
        table_shape.table.cell(0, 0).text == "PRZYCHÓD"
        and table_shape.table.cell(0, 1).text == "100"
    )
    assert result.notes_slide.notes_text_frame.text == "NOTATKA PRELEGENTA"


def _pdf(path: Path, blocks: list[tuple[tuple[float, float], str, str]]) -> None:
    document = pymupdf.open()
    page = document.new_page()
    for point, text, font in blocks:
        page.insert_text(point, text, fontsize=12, fontname=font)
    document.save(path)
    document.close()


def test_pdf_replaces_text_blocks_in_place(tmp_path: Path) -> None:
    source, target = tmp_path / "report.pdf", tmp_path / "report-en.pdf"
    _pdf(
        source,
        [
            ((72, 72), "Raport roczny", "hebo"),
            ((72, 200), "Sprzedaz wzrosla", "helv"),
            ((72, 300), "2024", "helv"),
        ],
    )
    with pymupdf.open(source) as document:
        blocks = pdf_blocks(document[0])
    assert [block["text"] for block in blocks] == ["Raport roczny", "Sprzedaz wzrosla"]
    assert blocks[0]["bold"] is True and blocks[1]["bold"] is False

    assert translate_document(source, target, upper) == 2
    with pymupdf.open(target) as document:
        text = document[0].get_text()
    assert "RAPORT ROCZNY" in text and "SPRZEDAZ WZROSLA" in text
    assert "Raport roczny" not in text and "2024" in text


def test_pdf_without_digital_text_asks_for_ocr(tmp_path: Path) -> None:
    source = tmp_path / "scan.pdf"
    document = pymupdf.open()
    document.new_page()
    document.save(source)
    document.close()
    with pytest.raises(TranslationError, match="OCR"):
        translate_document(source, tmp_path / "out.pdf", upper)


def test_available_rect_grows_to_neighbours_and_margin() -> None:
    page = pymupdf.Rect(0, 0, 600, 800)
    blocks = [
        {"bbox": (50, 100, 200, 120), "size": 10},
        {"bbox": (300, 100, 500, 120), "size": 10},
        {"bbox": (50, 130, 200, 150), "size": 10},
    ]
    rect = available_rect(0, blocks, page)
    assert rect.x1 == 296 and rect.y1 == 128
    lonely = available_rect(0, [blocks[1]], page)
    assert lonely.x1 == 500 and lonely.y1 == 160


def test_join_lines_merges_hyphenation() -> None:
    assert (
        _join_lines(["Prze-", "  tłumaczenie", "", "dokumentu"])
        == "Przetłumaczenie dokumentu"
    )
    assert _join_lines(["A -", "B"]) == "A - B"


def test_plain_text_keeps_blank_lines_and_rejects_unknown_formats(
    tmp_path: Path,
) -> None:
    source, target = tmp_path / "notes.md", tmp_path / "notes-en.md"
    source.write_text("# Tytuł\n\nAkapit <b>pierwszy</b>\n\n\n123\n", encoding="utf-8")
    assert (
        translate_document(
            source, target, lambda segs: [f"<1>{s.upper()}</1>" for s in segs]
        )
        == 2
    )
    assert (
        target.read_text(encoding="utf-8")
        == "# TYTUŁ\n\nAKAPIT <B>PIERWSZY</B>\n\n\n123\n"
    )
    with pytest.raises(TranslationError, match=r"\.odt"):
        translate_document(tmp_path / "file.odt", tmp_path / "x.odt", upper)
    with pytest.raises(TranslationError, match="brak"):
        translate_document(tmp_path / "file", tmp_path / "x", upper)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
