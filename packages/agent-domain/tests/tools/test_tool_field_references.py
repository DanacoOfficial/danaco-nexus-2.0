# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/tools/test_tool_field_references.py
# Responsibility:   Implements test_tool_field_references.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Pola wejścia, które prompt i opisy narzędzi każą modelowi wypełniać, istnieją w schematach.

Wejście narzędzia odrzuca pola nadmiarowe (``extra="forbid"``), więc instrukcja „podaj polem X”
z nazwą pola sprzed zmiany schematu kończy każde takie wywołanie błędem walidacji.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import nexus_agent
from nexus_agent.tools import registry

SOURCE = Path(nexus_agent.__file__).parent
#: Stała wymienia pliki z tekstem dla modelu: prompt systemowy, jego sekcje i opisy narzędzi.
TEXT_FILES = [
    SOURCE / "engine" / "prompt.py",
    SOURCE / "engine" / "prompt_sections.py",
    SOURCE / "programs" / "catalog.py",
    SOURCE / "programs" / "libraries.py",
    *sorted((SOURCE / "engine" / "modes").glob("*.md")),
    *sorted((SOURCE / "tools").glob("*.py")),
]
#: „polem X”, „pole X przeszukuje/zawęża”, „X = true” i „narzedzie(X=” wskazują pole wejścia.
FIELD_PHRASES = (
    re.compile(r"\bpolem\s+`?([a-z][a-z0-9_]*)`?"),
    re.compile(r"\bpole\s+`?([a-z][a-z0-9_]*)`?\s+(?:przeszukuje|zawęża)"),
    re.compile(r"\b([a-z][a-z0-9_]*_[a-z0-9_]+)\s*=\s*true\b"),
)
CALL = re.compile(r"\b([a-z_]+)\(([a-z_]+)\s*=")


def _properties(schema: Any, found: set[str]) -> set[str]:
    if isinstance(schema, dict):
        for key, value in schema.items():
            if key == "properties" and isinstance(value, dict):
                found |= set(value)
            _properties(value, found)
    elif isinstance(schema, list):
        for item in schema:
            _properties(item, found)
    return found


def _fields_by_tool() -> dict[str, set[str]]:
    return {
        d["name"]: _properties(d["input_schema"], set()) for d in registry.definitions()
    }


def test_text_for_model_names_existing_input_fields() -> None:
    by_tool = _fields_by_tool()
    every_field = set().union(*by_tool.values())
    wrong = []
    for path in TEXT_FILES:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for phrase in FIELD_PHRASES:
                wrong += [
                    f"{path.name}:{number}: {name}"
                    for name in phrase.findall(line)
                    if name not in every_field
                ]
            wrong += [
                f"{path.name}:{number}: {tool}({field}=)"
                for tool, field in CALL.findall(line)
                if tool in by_tool and field not in by_tool[tool]
            ]
    assert wrong == []


def test_tool_descriptions_name_fields_of_the_same_tool() -> None:
    by_tool = _fields_by_tool()
    wrong = []
    for definition in registry.definitions():
        text = definition["description"] + str(definition["input_schema"])
        for phrase in FIELD_PHRASES:
            wrong += [
                f"{definition['name']}: {name}"
                for name in phrase.findall(text)
                if name not in by_tool[definition["name"]]
            ]
    assert wrong == []


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
