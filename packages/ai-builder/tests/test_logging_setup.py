# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/tests/test_logging_setup.py
# Responsibility:   Implements test_logging_setup.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
import logging
import sys

from nexus_builder_domain.logging_setup import JsonFormatter, configure_logging


def _record(**extra: object) -> logging.LogRecord:
    record = logging.LogRecord("test", logging.INFO, __file__, 1, "wiadomość %s", ("x",), None)
    for name, value in extra.items():
        setattr(record, name, value)
    return record


def test_entry_is_one_json_object() -> None:
    entry = json.loads(JsonFormatter().format(_record()))
    assert entry["message"] == "wiadomość x"
    assert entry["level"] == "INFO"


def test_known_identifiers_are_included_and_unknown_dropped() -> None:
    entry = json.loads(JsonFormatter().format(_record(request_id="r1", email="a@b.pl")))
    assert entry["request_id"] == "r1"
    assert "email" not in entry


def test_exception_is_serialized() -> None:
    try:
        raise ValueError("błąd")
    except ValueError:
        record = _record()
        record.exc_info = sys.exc_info()
    assert "ValueError" in json.loads(JsonFormatter().format(record))["exception"]


def test_configure_logging_installs_single_json_handler() -> None:
    root = logging.getLogger()
    saved_handlers, saved_level = root.handlers[:], root.level
    try:
        configure_logging("WARNING")
        assert root.level == logging.WARNING
        assert len(root.handlers) == 1
        assert isinstance(root.handlers[0].formatter, JsonFormatter)
    finally:
        root.handlers[:], root.level = saved_handlers, saved_level


def test_polish_characters_are_not_escaped() -> None:
    assert "wiadomość x" in JsonFormatter().format(_record())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
