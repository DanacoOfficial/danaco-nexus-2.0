# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from home_api.db.base import Base

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"
OFFLINE_URL = "postgresql+asyncpg://nexus_home_migrator@localhost/nexus_home"


def alembic_config(url: str | None) -> Config:
    config = Config(str(ALEMBIC_INI))
    if url is not None:
        config.set_main_option("sqlalchemy.url", url)
    return config


def test_migrations_have_single_head() -> None:
    heads = ScriptDirectory.from_config(alembic_config(None)).get_heads()
    assert heads == ["0002"]


def test_upgrade_head_runs_offline(capsys: pytest.CaptureFixture[str]) -> None:
    command.upgrade(alembic_config(OFFLINE_URL), "head", sql=True)
    assert "CREATE TABLE event_outbox" in capsys.readouterr().out


def test_missing_database_url_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NEXUS_HOME_MIGRATOR_DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="NEXUS_HOME_MIGRATOR_DATABASE_URL"):
        command.upgrade(alembic_config(None), "head")


def test_metadata_contains_all_tables() -> None:
    assert len(Base.metadata.tables) == 20
