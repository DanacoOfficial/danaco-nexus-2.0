# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/ffmpeg/escaping.py
# Responsibility:   Implements escaping.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zapis wartości w grafie filtrów ffmpeg: dwie warstwy cytowania opisane w dokumentacji ffmpeg."""

from decimal import Decimal


def _escape_option_layer(value: str) -> str:
    return value.replace("\\", "\\\\").replace("'", "\\'").replace(":", "\\:")


def _quote_graph_layer(value: str) -> str:
    return "'" + value.replace("'", "'\\''") + "'"


def quote_option_value(value: str) -> str:
    """Zwraca wartość opcji filtra bezpieczną dla ścieżek i wyrażeń z `:`, `'`, `,` oraz `[]`."""
    return _quote_graph_layer(_escape_option_layer(value))


def format_seconds(milliseconds: int) -> str:
    """Zapisuje czas w milisekundach jako sekundy z trzema miejscami po przecinku."""
    return str((Decimal(milliseconds) / 1000).quantize(Decimal("0.001")))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
