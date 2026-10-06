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
