# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/contract/test_native_modules.py
# Responsibility:   Implements test_native_modules.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import copy

import pytest
from contracts_helpers import KONTRAKTY, wczytaj
from jsonschema import Draft202012Validator, FormatChecker

SCHEMA = wczytaj(KONTRAKTY / "native" / "native-modules.schema.json")
EXAMPLE = wczytaj(KONTRAKTY / "native" / "native-modules.example.json")
REGISTRY_SCHEMA = wczytaj(KONTRAKTY / "app-registry.schema.json")
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())


def changed(mutate):
    document = copy.deepcopy(EXAMPLE)
    mutate(document)
    return document


def test_schema_is_valid_and_example_passes():
    Draft202012Validator.check_schema(SCHEMA)
    VALIDATOR.validate(EXAMPLE)


def test_application_identifiers_match_the_application_registry():
    registry_ids = REGISTRY_SCHEMA["$defs"]["manifest"]["properties"]["id"]["enum"]
    assert SCHEMA["$defs"]["module"]["properties"]["app_id"]["enum"] == registry_ids


@pytest.mark.parametrize(
    "mutation",
    [
        lambda d: d.pop("ecosystem_version"),
        lambda d: d.pop("min_supported_shell"),
        lambda d: d["min_supported_shell"].pop("ios"),
        lambda d: d["min_supported_shell"].update(android="1.4"),
        lambda d: d.update(issued_at="wczoraj"),
        lambda d: d.update(modules=[]),
        lambda d: d.update(extra=True),
        lambda d: d["modules"][0].update(app_id="nieznana"),
        lambda d: d["modules"][0].update(plan="enterprise"),
        lambda d: d["modules"][0].update(sha256="ABC"),
        lambda d: d["modules"][0].update(size=0),
        lambda d: d["modules"][0].update(entry="/index.html"),
        lambda d: d["modules"][0].update(entry="../index.html"),
        lambda d: d["modules"][0].update(entry="a/../../index.html"),
        lambda d: d["modules"][0].pop("native"),
        lambda d: d["modules"][0]["native"].pop("min_shell_version"),
        lambda d: d["modules"][0]["native"].update(requires={}),
        lambda d: d["modules"][0]["native"].update(requires={"auth": 0}),
        lambda d: d["modules"][0]["native"].update(requires={"Auth": 1}),
        lambda d: d["modules"][0]["native"].update(embed=True),
        lambda d: d["modules"].append(copy.deepcopy(d["modules"][0])),
    ],
)
def test_invalid_payload_is_rejected(mutation):
    assert not VALIDATOR.is_valid(changed(mutation))


def test_optional_areas_and_nested_entry_are_accepted():
    document = changed(lambda d: d["modules"][0].update(entry="web/index.html"))
    document["modules"][0]["native"]["optional"] = ["files", "voice"]
    assert VALIDATOR.is_valid(document)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
