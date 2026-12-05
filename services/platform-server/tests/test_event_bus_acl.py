# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/tests/test_event_bus_acl.py
# Responsibility:   Implements test_event_bus_acl.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Generator `users.acl` szyny zdarzeń: prawa składników wynikają z rejestru typów."""

from __future__ import annotations

import hashlib

import pytest

from platform_server.errors import BladSzablonu
from platform_server.event_bus_rules import (
    ADMIN_COMMANDS,
    HASH_PLACEHOLDER,
    component_access,
    expected_entries,
    load_event_registry,
    normalize_hash,
    parse_acl,
    render_event_bus_acl,
    stream_owners,
    user_rules,
)
from platform_server.registry import wczytaj_rejestr
from platform_server.valkey_users import UZYTKOWNIK_ADMINISTRATORA, uzytkownicy

COMPONENTS = wczytaj_rejestr()
EVENTS = load_event_registry()
ADMIN_PASSWORD = "a" * 48


def _password(user) -> str:
    return user.nazwa[-1] * 48


def _acl(instance: str) -> str:
    return render_event_bus_acl(COMPONENTS, EVENTS, instance, _password, ADMIN_PASSWORD)


def test_publikuje_tylko_wlasciciel_strumienia() -> None:
    assert component_access(EVENTS, "cloud").publish == "nexus:events:cloud"
    assert component_access(EVENTS, "website").publish is None
    assert set(stream_owners(EVENTS)) <= {c["id_kodu"] for c in COMPONENTS}


def test_strumienie_do_odczytu_wynikaja_z_konsumentow_grup() -> None:
    access = component_access(EVENTS, "cloud")
    assert "nexus:events:identity" in access.read
    assert access.dead == (
        "nexus:events:dead:cloud.events",
        "nexus:events:dead:cloud.provisioning",
        "nexus:events:dead:cloud.storage",
    )
    assert access.dedup == "nexus:dedup:cloud.*"


def test_odczyt_obejmuje_kazdy_typ_konsumowany_przez_grupe_skladnika() -> None:
    for component in COMPONENTS:
        access = component_access(EVENTS, component["id_kodu"])
        groups = {g for g, owner in EVENTS["groups"].items() if owner == component["id_kodu"]}
        expected = {
            f"nexus:events:{t['owner']}" for t in EVENTS["types"] if groups & set(t["consumers"])
        }
        assert set(access.read) == expected


def test_selektory_rozdzielaja_zapis_i_odczyt_kluczy() -> None:
    cloud = next(u for u in uzytkownicy(COMPONENTS, "produkcja") if u.nazwa == "nexus_cloud")
    rules = user_rules(cloud, component_access(EVENTS, "cloud"))
    assert rules[:6] == ["on", HASH_PLACEHOLDER, "resetkeys", "resetchannels", "-@all", "+ping"]
    assert "(+xadd ~nexus:events:cloud)" in rules
    assert not [r for r in rules if r.startswith(("~", "&", "+@"))][1:]
    assert "(+set ~nexus:dedup:cloud.*)" in rules
    read = next(r for r in rules if r.startswith("(+xreadgroup"))
    assert "+xadd" not in read and "~nexus:events:identity" in read


def test_prefiks_srodowiska_w_kluczach_instancji_przedsionkow() -> None:
    entries = expected_entries(COMPONENTS, EVENTS, "staging")
    assert "(+xadd ~test:nexus:events:cloud)" in entries["nexus_cloud_test"]
    assert "(+xadd ~staging:nexus:events:cloud)" in entries["nexus_cloud_przedsionek"]
    assert "(+set ~staging:nexus:dedup:cloud.*)" in entries["nexus_cloud_przedsionek"]
    assert "nexus_cloud" not in entries


def test_instancja_produkcji_nie_ma_prefiksu_ani_uzytkownikow_przedsionkow() -> None:
    entries = expected_entries(COMPONENTS, EVENTS, "production")
    assert "(+xadd ~nexus:events:cloud)" in entries["nexus_cloud"]
    assert not [n for n in entries if n.endswith(("_test", "_przedsionek"))]


def test_administrator_czyta_ustawienia_ale_nie_klucze() -> None:
    rules = expected_entries(COMPONENTS, EVENTS, "production")[UZYTKOWNIK_ADMINISTRATORA]
    assert "+config|get" in ADMIN_COMMANDS
    assert not [r for r in rules if r.startswith(("~", "&", "("))]


def test_render_ma_default_off_i_same_skroty_hasel() -> None:
    text = _acl("production")
    assert text.splitlines()[0] == "user default off"
    assert ADMIN_PASSWORD not in text
    assert hashlib.sha256(ADMIN_PASSWORD.encode()).hexdigest() in text
    assert ">" not in text and "nopass" not in text
    entries = parse_acl(text)
    assert len(entries) == 1 + len(uzytkownicy(COMPONENTS, "produkcja")) + 1


def test_render_jest_zgodny_z_oczekiwanymi_regulami_po_normalizacji_skrotu() -> None:
    for instance in ("production", "staging"):
        parsed = parse_acl(_acl(instance))
        parsed.pop("default")
        expected = expected_entries(COMPONENTS, EVENTS, instance)
        assert {n: normalize_hash(r) for n, r in parsed.items()} == expected


def test_za_krotkie_haslo_jest_odrzucone() -> None:
    with pytest.raises(BladSzablonu):
        render_event_bus_acl(COMPONENTS, EVENTS, "production", _password, "krotkie")


def test_uszkodzony_rejestr_zdarzen_konczy_sie_bledem(tmp_path) -> None:
    plik = tmp_path / "registry.json"
    plik.write_text("{", encoding="utf-8")
    with pytest.raises(BladSzablonu):
        load_event_registry(plik)
    plik.write_text("{}", encoding="utf-8")
    with pytest.raises(BladSzablonu):
        load_event_registry(plik)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
