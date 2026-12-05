# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/agent-worker/tests/test_agent_worker_main.py
# Responsibility:   Implements test_agent_worker_main.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

import pytest
from agent_worker_process import main as process_main


def test_main_runs_the_worker(monkeypatch: pytest.MonkeyPatch) -> None:
    started: list[str] = []

    async def fake_worker() -> None:
        started.append("worker")

    monkeypatch.setattr(process_main, "run_worker", fake_worker)
    process_main.main()
    assert started == ["worker"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
