# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/encoding.py
# Responsibility:   Implements encoding.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Pole `envelope` wpisu strumienia: koperta jako JSON UTF-8."""

import json
from collections.abc import Mapping
from typing import Any

ENVELOPE_FIELD = "envelope"


def encode_for_stream(envelope: Mapping[str, Any] | str) -> dict[str, str]:
    text = (
        envelope
        if isinstance(envelope, str)
        else json.dumps(envelope, ensure_ascii=False, separators=(",", ":"))
    )
    return {ENVELOPE_FIELD: text}

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
