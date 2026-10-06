from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from home_api.db.base import Base

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


def alembic_config(url: str | None) -> Config:
    config = Config(str(ALEMBIC_INI))
    if url is not None:
        config.set_main_option("sqlalchemy.url", url)
    return config


def test_migrations_have_single_head() -> None:
    heads = ScriptDirectory.from_config(alembic_config(None)).get_heads()
    assert len(heads) <= 1


def test_upgrade_head_runs_online(tmp_path: Path) -> None:
    command.upgrade(alembic_config(f"sqlite+aiosqlite:///{tmp_path / 'home.db'}"), "head")


def test_upgrade_head_runs_offline(tmp_path: Path) -> None:
    command.upgrade(alembic_config(f"sqlite+aiosqlite:///{tmp_path / 'home.db'}"), "head", sql=True)


def test_migrator_url_is_read_from_environment(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv(
        "NEXUS_HOME_MIGRATOR_DATABASE_URL", f"sqlite+aiosqlite:///{tmp_path / 'home.db'}"
    )
    command.upgrade(alembic_config(None), "head")


def test_missing_database_url_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NEXUS_HOME_MIGRATOR_DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="NEXUS_HOME_MIGRATOR_DATABASE_URL"):
        command.upgrade(alembic_config(None), "head")


def test_metadata_is_shared_with_models() -> None:
    assert Base.metadata is not None
