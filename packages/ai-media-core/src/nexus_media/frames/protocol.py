# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/frames/protocol.py
# Responsibility:   Implements protocol.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Nazwy protokołu strony renderowanej klatka po klatce.

Strona ustawia `window.__gotowe = true`, gdy jest gotowa do renderu, udostępnia `window.__plan`
(opis materiału), `window.__scena.czas` (czas trwania w ms) oraz `window.__seek(ms)`, które
ustawia stan strony dla podanego czasu. Nazwy pochodzą z istniejących stron i nie podlegają
przemianowaniu na angielskie (zobacz naming-proposals.md, krok „nexus_media.frames” planu video).
"""

READY_FLAG = "__gotowe"
SEEK_FUNCTION = "__seek"
PLAN_PROPERTY = "__plan"
SCENE_DURATION_PROPERTY = "__scena.czas"

READY_MARKER_NAME = "ready"
FRAME_NAME_DIGITS = 5

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
