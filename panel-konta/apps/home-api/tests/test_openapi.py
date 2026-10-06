import json
from pathlib import Path

from home_api.config import Settings
from home_api.main import create_app

OPENAPI_PATH = Path(__file__).resolve().parents[3] / "openapi" / "openapi.json"


def test_committed_openapi_matches_application() -> None:
    committed = json.loads(OPENAPI_PATH.read_text(encoding="utf-8"))
    assert committed == create_app(Settings()).openapi()
