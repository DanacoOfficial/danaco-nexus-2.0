"""Zapisuje opis API wygenerowany z aplikacji do openapi/openapi.json."""

import json
from pathlib import Path

from home_api.config import Settings
from home_api.main import create_app

OPENAPI_PATH = Path(__file__).resolve().parents[1] / "openapi" / "openapi.json"


def main() -> None:
    document = create_app(Settings()).openapi()
    OPENAPI_PATH.write_text(
        json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
