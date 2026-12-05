# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/tests/test_determinism.py
# Responsibility:   Implements test_determinism.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ten sam wynik (SHA-256) dla tych samych danych w dwóch osobnych uruchomieniach."""

import json
import subprocess
import sys
from pathlib import Path

RUNNER = Path(__file__).with_name("determinism_runner.py")
MIN_OPERATIONS = 12


def _run() -> dict[str, str]:
    result = subprocess.run(
        [sys.executable, str(RUNNER)], capture_output=True, text=True, check=True
    )
    return dict(json.loads(result.stdout))


def test_operations_give_identical_hashes_in_two_processes() -> None:
    first, second = _run(), _run()
    assert len(first) >= MIN_OPERATIONS
    assert first == second


def test_operations_produce_distinct_results() -> None:
    hashes = _run()
    assert len(set(hashes.values())) == len(hashes)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
