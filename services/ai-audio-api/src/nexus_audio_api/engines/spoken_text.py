# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/src/nexus_audio_api/engines/spoken_text.py
# Responsibility:   Implements spoken_text.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Czyszczenie tekstu przed syntezą mowy: bez znaczników Markdown i adresów."""

import re

MARKDOWN = re.compile(
    r"(\*\*|__|`{1,3}|^#{1,6}\s*|^\s*[-*+]\s+|^\s*\d+\.\s+|\[([^\]]*)\]\([^)]*\))", re.MULTILINE
)
URL = re.compile(r"https?://\S+")
WHITESPACE = re.compile(r"\s+")
URL_SPOKEN_FORM = "link"


def spoken_text(text: str) -> str:
    """Funkcja zwraca tekst do przeczytania: bez znaczników Markdown, adresów i nadmiarowych
    odstępów."""
    text = MARKDOWN.sub(lambda match: match.group(2) or "", text)
    text = URL.sub(URL_SPOKEN_FORM, text)
    text = text.replace("|", " ").replace("–", ", ").replace("—", ", ")
    return WHITESPACE.sub(" ", text).strip()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
