# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/tests/test_bus_registry_envelope.py
# Responsibility:   Implements test_bus_registry_envelope.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json

import pytest
from event_samples import FILE_DATA, FILE_SOURCE, FILE_TYPE, SUBJECT, file_event
from nexus_events.envelope import (
    InvalidEnvelopeError,
    build_event,
    encode_envelope,
    parse_envelope,
)
from nexus_events.registry import RegistryViolationError, default_registry


def test_koperta_z_rejestru_ma_wersje_danych_i_przechodzi_schemat() -> None:
    envelope = file_event()
    assert envelope["data_version"] == default_registry().event_type(FILE_TYPE).data_version
    assert envelope["subject"] == SUBJECT
    assert parse_envelope(encode_envelope(envelope)) == envelope


def test_typ_spoza_rejestru_jest_odrzucony() -> None:
    with pytest.raises(RegistryViolationError, match="spoza rejestru"):
        build_event("cloud.nic.nie_ma", source=FILE_SOURCE, subject=SUBJECT, data={})


def test_zrodlo_spoza_listy_jest_odrzucone() -> None:
    with pytest.raises(RegistryViolationError, match="niedozwolone"):
        build_event(FILE_TYPE, source="nexus-mail/worker", subject=SUBJECT, data=FILE_DATA)


def test_typ_wymagajacy_object_id_nie_przyjmuje_danych_bez_niego() -> None:
    data = {k: v for k, v in FILE_DATA.items() if k != "object_id"}
    with pytest.raises(ValueError, match="object_id"):
        build_event(FILE_TYPE, source=FILE_SOURCE, subject=SUBJECT, data=data)


def test_pole_zakazane_w_data_jest_odrzucone() -> None:
    with pytest.raises(ValueError, match="zakazane"):
        file_event(data={"filename": "a.jpg"})


def test_zbyt_duza_koperta_jest_odrzucona() -> None:
    with pytest.raises(ValueError):
        file_event(data={"etag": "x" * 9000})


def test_odczyt_niepoprawnej_koperty() -> None:
    with pytest.raises(InvalidEnvelopeError, match="JSON"):
        parse_envelope("{nie json")
    with pytest.raises(InvalidEnvelopeError):
        parse_envelope(json.dumps({"id": "x"}))


def test_strumienie_grupy_wynikaja_z_listy_konsumentow() -> None:
    registry = default_registry()
    assert "cloud" in registry.streams_of_group("photos.ingest")
    assert registry.group_owner("photos.ingest") == "photos"
    assert "photos.ingest" in registry.groups_of_component("photos")
    with pytest.raises(RegistryViolationError):
        registry.group_owner("nie.ma")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
