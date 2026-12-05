# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/creative/translation.py
# Responsibility:   Implements translation.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Tłumaczenie tekstu i dokumentów z zachowaniem układu.

Treść tłumaczy Claude (Claude Code CLI, ``claude -p`` bez narzędzi) w partiach segmentów.
Dokumenty są rozbierane na segmenty (akapity), tłumaczone i składane z powrotem:

- DOCX (python-docx): akapity treści, tabel, pól tekstowych, nagłówków i stopek; formatowanie
  fragmentów akapitu zachowują znaczniki ``<n>…</n>`` obejmujące grupy przebiegów (runs),
- PPTX (python-pptx): pola tekstowe, grupy, tabele i notatki slajdów – tak samo po akapitach,
- PDF (PyMuPDF): bloki tekstu są redagowane (usuwany jest tylko tekst – grafika i obrazy
  zostają), a tłumaczenie trafia w te same prostokąty z dopasowaniem wielkości czcionki,
- TXT/MD: akapity oddzielone pustymi wierszami.
"""

from __future__ import annotations

import html
import re
from collections import Counter
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from nexus_agent.creative.translation_engine import (
    ANY_TAG,
    LETTER,
    Translate,
    TranslationError,
    distribute,
    encode_parts,
)

DOCUMENT_SUFFIXES = frozenset({".docx", ".pptx", ".pdf", ".txt", ".md"})


class _Paragraph:
    """Akapit dokumentu: grupy przebiegów o jednakowym formatowaniu i ich teksty."""

    def __init__(
        self,
        groups: list[list[Any]],
        getter: Callable[[Any], str],
        setter: Callable[[Any, str], None],
    ):
        self.groups = groups
        self.getter = getter
        self.setter = setter

    @property
    def parts(self) -> list[str]:
        return ["".join(self.getter(run) for run in group) for group in self.groups]

    def apply(self, translated: str) -> None:
        for group, text in zip(self.groups, distribute(translated, len(self.groups)), strict=True):
            self.setter(group[0], text)
            for run in group[1:]:
                self.setter(run, "")


def _group_runs(
    runs: Iterable[Any], key: Callable[[Any], bytes], text: Callable[[Any], str]
) -> list[list[Any]]:
    groups: list[list[Any]] = []
    last_key: bytes | None = None
    for run in runs:
        if not text(run):
            continue
        run_key = key(run)
        if groups and run_key == last_key:
            groups[-1].append(run)
        else:
            groups.append([run])
        last_key = run_key
    return groups


def _translate_paragraphs(paragraphs: list[_Paragraph], translate: Translate) -> int:
    paragraphs = [item for item in paragraphs if item.groups and LETTER.search("".join(item.parts))]
    segments = [encode_parts(item.parts) for item in paragraphs]
    for paragraph, translated in zip(paragraphs, translate(segments), strict=True):
        paragraph.apply(translated)
    return len(paragraphs)


# --- DOCX -----------------------------------------------------------------------------------------


def _docx_paragraphs(document: Any) -> list[_Paragraph]:
    from docx.oxml.ns import qn
    from docx.text.run import Run
    from lxml import etree

    skip = {
        qn(tag) for tag in ("w:drawing", "w:pict", "w:object", "w:fldChar", "w:instrText", "w:sym")
    }
    skip.add("{http://schemas.openxmlformats.org/markup-compatibility/2006}AlternateContent")

    def text_run(element: Any) -> bool:
        return not any(child.tag in skip for child in element)

    def key(run: Any) -> bytes:
        properties = run._r.rPr
        return etree.tostring(properties) if properties is not None else b""

    roots = [document.element.body]
    seen: set[int] = set()
    for section in document.sections:
        for part in (
            section.header,
            section.footer,
            section.first_page_header,
            section.first_page_footer,
            section.even_page_header,
            section.even_page_footer,
        ):
            if part.is_linked_to_previous:
                continue
            element = part._element
            if id(element) not in seen:
                seen.add(id(element))
                roots.append(element)
    paragraphs = []
    run_path = "./w:r | ./w:hyperlink/w:r | ./w:ins/w:r | ./w:smartTag/w:r | ./w:fldSimple/w:r"
    for root in roots:
        for p in root.iter(qn("w:p")):
            runs = [Run(element, None) for element in p.xpath(run_path) if text_run(element)]
            groups = _group_runs(runs, key, lambda run: run.text)
            paragraphs.append(_Paragraph(groups, lambda run: run.text, _set_docx_text))
    return paragraphs


def _set_docx_text(run: Any, text: str) -> None:
    run.text = text


def translate_docx(source: Path, target: Path, translate: Translate) -> int:
    """Tłumaczy DOCX po akapitach z zachowaniem formatowania; zwraca liczbę akapitów."""
    from docx import Document

    document = Document(str(source))
    count = _translate_paragraphs(_docx_paragraphs(document), translate)
    document.save(str(target))
    return count


# --- PPTX -----------------------------------------------------------------------------------------


def _pptx_text_frames(presentation: Any) -> Iterable[Any]:
    def from_shapes(shapes: Any) -> Iterable[Any]:
        for shape in shapes:
            if getattr(shape, "shape_type", None) == 6 or hasattr(
                shape, "shapes"
            ):  # grupa kształtów
                yield from from_shapes(shape.shapes)
                continue
            if getattr(shape, "has_text_frame", False) and shape.has_text_frame:
                yield shape.text_frame
            if getattr(shape, "has_table", False) and shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        yield cell.text_frame

    for slide in presentation.slides:
        yield from from_shapes(slide.shapes)
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame is not None:
            yield slide.notes_slide.notes_text_frame


def translate_pptx(source: Path, target: Path, translate: Translate) -> int:
    """Tłumaczy prezentację PPTX (slajdy, tabele, notatki) po akapitach."""
    from lxml import etree
    from pptx import Presentation

    def key(run: Any) -> bytes:
        properties = run._r.find("{http://schemas.openxmlformats.org/drawingml/2006/main}rPr")
        return etree.tostring(properties) if properties is not None else b""

    def set_text(run: Any, text: str) -> None:
        run.text = text

    presentation = Presentation(str(source))
    paragraphs = [
        _Paragraph(
            _group_runs(paragraph.runs, key, lambda run: run.text), lambda run: run.text, set_text
        )
        for frame in _pptx_text_frames(presentation)
        for paragraph in frame.paragraphs
    ]
    count = _translate_paragraphs(paragraphs, translate)
    presentation.save(str(target))
    return count


# --- PDF ------------------------------------------------------------------------------------------


def _join_lines(lines: list[str]) -> str:
    text = ""
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if text.endswith("-") and len(text) > 1 and text[-2].isalpha():
            text = text[:-1] + line
        else:
            text = f"{text} {line}" if text else line
    return text


def pdf_blocks(page: Any) -> list[dict[str, Any]]:
    """Bloki tekstu strony PDF z położeniem, wielkością, kolorem i grubością czcionki."""
    blocks = []
    for block in page.get_text("dict")["blocks"]:
        if block.get("type") != 0:
            continue
        lines, sizes, colors, bold = [], [], Counter(), 0
        horizontal = True
        for line in block["lines"]:
            direction = line.get("dir", (1, 0))
            if abs(direction[0] - 1) > 0.01:
                horizontal = False
            lines.append("".join(span["text"] for span in line["spans"]))
            for span in line["spans"]:
                weight = len(span["text"].strip())
                if not weight:
                    continue
                sizes.append(span["size"])
                colors[span["color"]] += weight
                if span["flags"] & 16 or "bold" in span["font"].lower():
                    bold += weight
        text = _join_lines(lines)
        if not horizontal or not sizes or not LETTER.search(text):
            continue
        total = sum(colors.values())
        blocks.append(
            {
                "bbox": tuple(block["bbox"]),
                "text": text,
                "size": sorted(sizes)[len(sizes) // 2],
                "color": colors.most_common(1)[0][0],
                "bold": bold > total / 2,
            }
        )
    return blocks


def _css(block: dict[str, Any]) -> str:
    color = f"#{block['color']:06x}"
    weight = "bold" if block["bold"] else "normal"
    return (
        f"* {{font-family: sans-serif; font-size: {block['size']:.1f}pt; color: {color}; "
        f"font-weight: {weight}; line-height: 1.15; margin: 0; padding: 0;}}"
    )


def available_rect(index: int, blocks: list[dict[str, Any]], page_rect: Any) -> Any:
    """Prostokąt na tłumaczenie: blok poszerzony w prawo i w dół do sąsiednich bloków lub marginesu.

    Tłumaczenie bywa dłuższe od oryginału – wolne miejsce obok bloku pozwala zachować wielkość
    czcionki zamiast ją zmniejszać.
    """
    import pymupdf

    x0, y0, x1, y1 = blocks[index]["bbox"]
    margin = max(24.0, min(block["bbox"][0] for block in blocks) - page_rect.x0)
    right = page_rect.x1 - margin
    bottom = min(page_rect.y1 - margin, y1 + (y1 - y0) + blocks[index]["size"] * 2)
    for other_index, other in enumerate(blocks):
        if other_index == index:
            continue
        ox0, oy0, ox1, oy1 = other["bbox"]
        if oy0 < y1 and oy1 > y0 and ox0 >= x1 - 1:
            right = min(right, ox0 - 4)
        if ox0 < max(x1, right) and ox1 > x0 and oy0 >= y1 - 1:
            bottom = min(bottom, oy0 - 2)
    return pymupdf.Rect(x0, y0, max(x1, right), max(y1, bottom))


def translate_pdf(source: Path, target: Path, translate: Translate) -> int:
    """Tłumaczy PDF z tekstem cyfrowym: tekst bloków zastępowany tłumaczeniem w tych samych
    miejscach."""
    import pymupdf

    with pymupdf.open(source) as document:
        pages = [(page, pdf_blocks(page)) for page in document]
        segments = [block["text"] for _, blocks in pages for block in blocks]
        if not segments:
            raise TranslationError(
                "PDF nie zawiera tekstu cyfrowego (to skan?) – najpierw wykonaj OCR."
            )
        translations = iter(translate(segments))
        for page, blocks in pages:
            if not blocks:
                continue
            for block in blocks:
                page.add_redact_annot(pymupdf.Rect(block["bbox"]), fill=False)
            page.apply_redactions(
                images=pymupdf.PDF_REDACT_IMAGE_NONE,
                graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                text=pymupdf.PDF_REDACT_TEXT_REMOVE,
            )
            for index, block in enumerate(blocks):
                text = ANY_TAG.sub("", next(translations))
                # Zbyt długi tekst (mimo poszerzenia ramki) jest proporcjonalnie zmniejszany.
                rect = available_rect(index, blocks, page.rect)
                content = html.escape(text).replace("\n", "<br>")
                page.insert_htmlbox(rect, content, css=_css(block), scale_low=0)
        document.save(target, garbage=3, deflate=True)
    return len(segments)


# --- tekst ----------------------------------------------------------------------------------------


def translate_plain(source: Path, target: Path, translate: Translate) -> int:
    """Tłumaczy plik tekstowy (TXT, Markdown) akapitami oddzielonymi pustymi wierszami."""
    content = source.read_text(encoding="utf-8", errors="replace")
    pieces = re.split(r"(\n\s*\n)", content)
    indices = [
        index for index, piece in enumerate(pieces) if index % 2 == 0 and LETTER.search(piece)
    ]
    for index, translated in zip(indices, translate([pieces[i] for i in indices]), strict=True):
        pieces[index] = ANY_TAG.sub("", translated)
    target.write_text("".join(pieces), encoding="utf-8")
    return len(indices)


def translate_document(source: Path, target: Path, translate: Translate) -> int:
    """Tłumaczy dokument według rozszerzenia (DOCX, PPTX, PDF, TXT, MD)."""
    suffix = source.suffix.lower()
    handlers = {
        ".docx": translate_docx,
        ".pptx": translate_pptx,
        ".pdf": translate_pdf,
        ".txt": translate_plain,
        ".md": translate_plain,
    }
    if suffix not in handlers:
        raise TranslationError(
            f"Nieobsługiwany format {suffix or '(brak)'}: tłumaczę DOCX, PPTX, PDF, TXT i MD "
            "(inne formaty najpierw przekonwertuj, np. DOC → DOCX)."
        )
    return handlers[suffix](source, target, translate)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
