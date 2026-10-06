from home_api.config import Settings
from home_api.db.engine import create_engine


def test_create_engine_without_url_returns_none() -> None:
    assert create_engine(Settings()) is None


def test_create_engine_with_url_returns_engine() -> None:
    engine = create_engine(Settings(database_url="sqlite+aiosqlite:///:memory:"))
    assert engine is not None
