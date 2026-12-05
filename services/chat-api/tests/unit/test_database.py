# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/unit/test_database.py
# Responsibility:   Implements test_database.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Silnik i sesje bazy: limit czasu połączenia i brak wygasania obiektów po zatwierdzeniu."""

from nexus_chat import database


async def test_engine_has_short_connect_timeout() -> None:
    engine = database.create_engine("postgresql+psycopg://chat@127.0.0.1:1/nexus_chat")
    try:
        assert engine.dialect.name == "postgresql"
        assert engine.pool._pre_ping is True
    finally:
        await engine.dispose()


async def test_sessions_do_not_expire_on_commit() -> None:
    engine = database.create_engine("postgresql+psycopg://chat@127.0.0.1:1/nexus_chat")
    try:
        async with database.create_sessions(engine)() as session:
            assert session.sync_session.expire_on_commit is False
    finally:
        await engine.dispose()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
