"""Czyszczenie tekstu przed syntezą mowy: bez znaczników Markdown i adresów."""

import re

MARKDOWN = re.compile(
    r"(\*\*|__|`{1,3}|^#{1,6}\s*|^\s*[-*+]\s+|^\s*\d+\.\s+|\[([^\]]*)\]\([^)]*\))", re.MULTILINE
)
URL = re.compile(r"https?://\S+")
WHITESPACE = re.compile(r"\s+")
URL_SPOKEN_FORM = "link"


def spoken_text(text: str) -> str:
    """Tekst do przeczytania: bez znaczników Markdown, adresów i nadmiarowych odstępów."""
    text = MARKDOWN.sub(lambda match: match.group(2) or "", text)
    text = URL.sub(URL_SPOKEN_FORM, text)
    text = text.replace("|", " ").replace("–", ", ").replace("—", ", ")
    return WHITESPACE.sub(" ", text).strip()
