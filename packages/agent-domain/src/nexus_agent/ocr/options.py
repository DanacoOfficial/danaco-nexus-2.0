# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/ocr/options.py
# Responsibility:   Implements options.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Parametry procesu OCR dobierane przez agenta dla konkretnego zadania."""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from nexus_agent.ocr.models import ExportFormat

THRESHOLD_MODES: tuple[str, ...] = ("auto", "always", "never")


@dataclass(slots=True)
class PreprocessingSettings:
    """Klasa opisuje wstępne przetwarzanie obrazu przed OCR.

    Pole ``adaptive_threshold`` przyjmuje ``auto`` (progowanie dla Tesseract), ``always`` albo
    ``never``.
    """

    rotation_detection: bool = True
    deskew: bool = True
    denoise: bool = True
    contrast_enhancement: bool = True
    adaptive_threshold: str = "auto"
    border_crop: bool = True


@dataclass(slots=True)
class OcrOptions:
    """Klasa przechowuje ustawienia jednego zlecenia OCR."""

    language: str = "pol+eng"
    render_dpi: int = 300
    min_confidence: float = 0.5
    formats: list[ExportFormat] = field(default_factory=lambda: [ExportFormat.PDF])
    force_ocr: bool = False
    rotate_pages: bool = True
    image_default_dpi: int = 300
    threads: int = 0
    tesseract_executable: str = ""
    page_segmentation_mode: int = 3
    timeout_seconds: int = 300
    preprocessing: PreprocessingSettings = field(default_factory=PreprocessingSettings)

    def thread_count(self) -> int:
        """Pole zawiera liczbę równoległych procesów Tesseract."""
        if self.threads > 0:
            return self.threads
        return max(1, min(8, (os.cpu_count() or 2) // 2))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
