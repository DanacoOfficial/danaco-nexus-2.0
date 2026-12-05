# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/tests/test_events.py
# Responsibility:   Implements test_events.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import copy

import pytest
from nexus_api_contracts import events
from nexus_api_contracts.contracts_data import contracts_dir, load_json


def example(event_type):
    schema = events.load_json_file(contracts_dir() / "events" / f"{event_type}.v1.json")
    return copy.deepcopy(schema["examples"][0])


def test_uuid7_has_version_variant_and_time_order():
    first = events.uuid7(unix_ms=1_000, random_bytes=bytes(range(10)))
    later = events.uuid7(unix_ms=2_000, random_bytes=bytes(range(10)))
    assert first[14] == "7" and first[19] in "89ab"
    assert first < later


def test_catalog_validates_every_published_example():
    catalog = events.default_catalog()
    registered = {entry["type"] for entry in load_json("events/registry.json")["types"]}
    assert catalog.types() == registered
    for event_type in catalog.types():
        catalog.validate(example(event_type))


def test_build_envelope_produces_valid_envelope():
    sample = example("identity.account.created")
    envelope = events.build_envelope(
        event_type=sample["type"],
        source=sample["source"],
        subject=sample["subject"],
        data=sample["data"],
        request_id=sample["request_id"],
    )
    assert envelope["data_version"] == 1
    assert envelope["time"].endswith("Z")


def test_unknown_type_is_rejected():
    sample = {**example("identity.account.created"), "type": "identity.nie.istnieje"}
    with pytest.raises(events.EnvelopeError):
        events.default_catalog().validate(sample)


def test_extra_field_in_data_is_rejected():
    sample = example("identity.account.created")
    sample["data"]["pole_spoza_kontraktu"] = 1
    with pytest.raises(events.EnvelopeError):
        events.default_catalog().validate(sample)


def test_envelope_without_required_field_is_rejected():
    sample = example("identity.account.created")
    del sample["id"]
    with pytest.raises(events.EnvelopeError):
        events.default_catalog().validate(sample)


def test_forbidden_field_is_found_recursively_with_exceptions():
    assert events.find_forbidden_fields("home.profile.changed", {"a": [{"body": 1}]}) == [
        "/a/0/body"
    ]
    assert events.find_forbidden_fields("identity.account.created", {"email": "x"}) == []
    assert events.find_forbidden_fields("home.profile.changed", {"email": "x"}) == ["/email"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
