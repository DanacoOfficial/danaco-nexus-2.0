# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/tests/test_logging_setup.py
# Responsibility:   Implements test_logging_setup.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Dziennik JSON: jedna linia na wpis, pola dodatkowe i wyjątek."""

import json
import logging
import sys

import pytest

from nexus_identity.logging_setup import JsonFormatter, configure_logging


def record(**extra: object) -> logging.LogRecord:
    created = logging.LogRecord("nexus", logging.INFO, __file__, 1, "wpis %s", ("a",), None)
    for name, value in extra.items():
        setattr(created, name, value)
    return created


def test_entry_has_fixed_fields_and_extra_fields() -> None:
    entry = json.loads(JsonFormatter().format(record(request_id="r-1", ignored="x")))
    assert entry["level"] == "INFO"
    assert entry["message"] == "wpis a"
    assert entry["request_id"] == "r-1"
    assert "ignored" not in entry
    assert "exception" not in entry


def test_exception_is_included() -> None:
    try:
        raise ValueError("błąd")
    except ValueError:
        created = record()
        created.exc_info = sys.exc_info()
    assert "ValueError" in json.loads(JsonFormatter().format(created))["exception"]


def test_configure_logging_replaces_handlers(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO")
    logging.getLogger("probe").info("zapis")
    line = capsys.readouterr().out.strip()
    assert json.loads(line)["message"] == "zapis"
    assert len(logging.getLogger().handlers) == 1


def test_polish_characters_are_not_escaped() -> None:
    created = record()
    created.msg = "zażółć"
    created.args = ()
    assert "zażółć" in JsonFormatter().format(created)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
