# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/platform/test_bus_acl_parity.py
# Responsibility:   Implements test_bus_acl_parity.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Reguły `nexus_events.acl` muszą być zgodne z generatorem instancji szyny z `apps/services`."""

import pytest
from nexus_events.acl import HASH_PLACEHOLDER, render_acl_lines, user_rules
from nexus_events.registry import EventRegistry, default_registry
from platform_server.event_bus_rules import expected_entries, load_event_registry
from platform_server.registry import wczytaj_rejestr
from platform_server.valkey_users import uzytkownicy

INSTANCES = {"production": "produkcja", "staging": "przedsionki"}


@pytest.mark.parametrize("instance", ["production", "staging"])
def test_reguly_skladnikow_sa_takie_same_jak_w_generatorze_instancji(instance: str) -> None:
    components = wczytaj_rejestr()
    expected = expected_entries(components, load_event_registry(), instance)
    registry = default_registry()
    checked = 0
    for user in uzytkownicy(components, INSTANCES[instance]):
        assert user_rules(registry, user.skladnik, user.srodowisko) == expected[user.nazwa]
        checked += 1
    assert checked > 20


def test_wiersze_acl_obejmuja_wszystkie_skladniki_rejestru_typow() -> None:
    registry = default_registry()
    lines = render_acl_lines(registry, "produkcja")
    names = {line.split()[1] for line in lines}
    assert {"nexus_cloud", "nexus_photos", "nexus_identity"} <= names
    assert all(HASH_PLACEHOLDER in line for line in lines)


def test_skladnik_bez_wlasnego_strumienia_nie_ma_uprawnienia_xadd_na_nim() -> None:
    registry = EventRegistry(
        {
            "groups": {"a.events": "a"},
            "types": [
                {
                    "type": "b.x.y",
                    "owner": "b",
                    "source": ["nexus-b/api"],
                    "data_version": 1,
                    "object_id_required": False,
                    "consumers": ["a.events"],
                    "status": "active",
                }
            ],
        }
    )
    rules = " ".join(user_rules(registry, "a", "test"))
    assert "(+xadd ~test:nexus:events:a)" not in rules
    assert "~test:nexus:events:b" in rules
    assert "~test:nexus:events:dead:a.events" in rules

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
