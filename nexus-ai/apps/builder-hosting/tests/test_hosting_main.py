# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
import pytest
from builder_hosting_process import main as process_main
from nexus_builder_domain.settings import Role


def test_main_runs_the_(monkeypatch: pytest.MonkeyPatch) -> None:
    started: list[Role] = []
    monkeypatch.setattr(process_main, "run", started.append)
    process_main.main()
    assert started == [Role.HOSTING]
