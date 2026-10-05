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
