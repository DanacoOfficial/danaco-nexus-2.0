# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/timeline/schema_export.py
# Responsibility:   Implements schema_export.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zapis JSON Schema osi czasu do pliku: python -m nexus_media.timeline.schema_export <plik>."""

import sys
from pathlib import Path

from .schema import render_schema_text


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(
            "Użycie: python -m nexus_media.timeline.schema_export <plik-wyjściowy>", file=sys.stderr
        )
        return 2
    Path(argv[1]).write_text(render_schema_text(), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
