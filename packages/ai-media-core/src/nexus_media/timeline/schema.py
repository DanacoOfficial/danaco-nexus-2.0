# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/timeline/schema.py
# Responsibility:   Implements schema.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""JSON Schema dokumentu osi czasu generowany z modelu Pydantic."""

import json
from typing import Any

from .model import SCHEMA_VERSION, Timeline

SCHEMA_ID = f"https://nexus.danaco-group.pl/schemas/media-timeline-{SCHEMA_VERSION}.json"
JSON_SCHEMA_DIALECT = "https://json-schema.org/draft/2020-12/schema"


def _drop_property_titles(node: Any) -> None:
    """Pydantic dopisuje do pól tytuły z nazw; generator typów robi z nich nazwy typu Id1, Kind4."""
    if isinstance(node, dict):
        properties = node.get("properties")
        if isinstance(properties, dict):
            for definition in properties.values():
                if isinstance(definition, dict):
                    definition.pop("title", None)
        for value in node.values():
            _drop_property_titles(value)
    elif isinstance(node, list):
        for value in node:
            _drop_property_titles(value)


def timeline_json_schema() -> dict[str, Any]:
    schema = Timeline.model_json_schema(mode="validation")
    _drop_property_titles(schema)
    return {"$schema": JSON_SCHEMA_DIALECT, "$id": SCHEMA_ID, **schema}


def render_schema_text() -> str:
    return json.dumps(timeline_json_schema(), indent=2, ensure_ascii=False) + "\n"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
