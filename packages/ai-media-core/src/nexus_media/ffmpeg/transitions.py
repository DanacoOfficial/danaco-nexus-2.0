# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/ffmpeg/transitions.py
# Responsibility:   Implements transitions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Przejścia między ujęciami: wbudowane przejścia `xfade` i własne wyrażenia z katalogu mediów."""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from .escaping import format_seconds, quote_option_value

BUILTIN_TRANSITIONS: tuple[str, ...] = (
    "fade", "wipeleft", "wiperight", "wipeup", "wipedown", "slideleft", "slideright",
    "slideup", "slidedown", "circlecrop", "rectcrop", "distance", "fadeblack", "fadewhite",
    "radial", "smoothleft", "smoothright", "smoothup", "smoothdown", "circleopen",
    "circleclose", "vertopen", "vertclose", "horzopen", "horzclose", "dissolve", "pixelize",
    "diagtl", "diagtr", "diagbl", "diagbr", "hlslice", "hrslice", "vuslice", "vdslice",
    "hblur", "fadegrays", "wipetl", "wipetr", "wipebl", "wipebr", "squeezeh", "squeezev",
    "zoomin", "fadefast", "fadeslow", "hlwind", "hrwind", "vuwind", "vdwind", "coverleft",
    "coverright", "coverup", "coverdown", "revealleft", "revealright", "revealup",
    "revealdown",
)  # fmt: skip

TSV_HEADER = ("nazwa", "wyrazenie", "opis")


class UnknownTransition(ValueError):
    """Przejście o podanym identyfikatorze nie jest ani wbudowane, ani własne."""


@dataclass(frozen=True)
class CustomTransition:
    name: str
    expression: str
    description: str


def parse_custom_transitions(tsv_text: str) -> dict[str, CustomTransition]:
    """Czyta katalog przejść `xfade-danaco` (TSV z nagłówkiem nazwa, wyrazenie, opis)."""
    lines = [line for line in tsv_text.splitlines() if line.strip()]
    if not lines or tuple(lines[0].split("\t")) != TSV_HEADER:
        raise ValueError("Katalog przejść musi zaczynać się nagłówkiem: nazwa, wyrazenie, opis.")
    transitions: dict[str, CustomTransition] = {}
    for number, line in enumerate(lines[1:], start=2):
        columns = line.split("\t")
        if len(columns) != len(TSV_HEADER) or not columns[0] or not columns[1]:
            raise ValueError(f"Wiersz {number} katalogu przejść ma niepoprawną liczbę kolumn.")
        name, expression, description = columns
        if name in BUILTIN_TRANSITIONS or name in transitions:
            raise ValueError(f"Nazwa przejścia powtarza się: {name}.")
        transitions[name] = CustomTransition(name, expression, description)
    return transitions


def load_custom_transitions(path: Path) -> dict[str, CustomTransition]:
    return parse_custom_transitions(path.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class TransitionCatalog:
    custom: Mapping[str, CustomTransition]

    def names(self) -> list[str]:
        return [*BUILTIN_TRANSITIONS, *self.custom]

    def xfade_filter(self, transition_id: str, duration_ms: int, offset_ms: int) -> str:
        """Buduje filtr `xfade` łączący dwa strumienie wideo."""
        timing = f"duration={format_seconds(duration_ms)}:offset={format_seconds(offset_ms)}"
        if transition_id in BUILTIN_TRANSITIONS:
            return f"xfade=transition={transition_id}:{timing}"
        custom = self.custom.get(transition_id)
        if custom is None:
            raise UnknownTransition(f"Nieznane przejście: {transition_id}.")
        return f"xfade=transition=custom:{timing}:expr={quote_option_value(custom.expression)}"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
