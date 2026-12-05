# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/frames/errors.py
# Responsibility:   Implements errors.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wyjątki renderu klatek."""


class FrameRenderError(Exception):
    """Render klatek zakończył się błędem."""


class RenderEnvironmentError(FrameRenderError):
    """Wyjątek oznacza brak wymaganego programu (node, chrome, Playwright) albo zły katalog
    wyjściowy."""


class ChromeVersionMismatch(RenderEnvironmentError):
    """Wersja chrome różni się od przypiętej w artefakcie wydania."""


class PageProtocolError(FrameRenderError):
    """Strona nie spełnia protokołu renderu albo zgłosiła błąd w trakcie renderu."""

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
