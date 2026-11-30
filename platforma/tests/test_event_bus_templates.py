# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Szablony instancji szyny zdarzeń, ich wartości i wpis jednostek w rejestrze składników."""

from __future__ import annotations

from pathlib import Path

import pytest

from paths import KORZEN, SZABLONY
from server import event_bus_acl, event_bus_check
from server.accounts import GRUPA_GNIAZD
from server.event_bus_paths import acl_path, socket_path
from server.secrets_manifest import KORZEN_SRODOWISK
from services import configs
from services.event_bus_acl import INSTANCES, MAXMEMORY_BYTES, load_event_registry, stream_owners
from services.files import czytaj
from services.registry import bajty, nazwa_jednostki, wczytaj_rejestr
from services.values import wczytaj_wartosci

COMPONENTS = wczytaj_rejestr()
TEMPLATES = SZABLONY / "valkey-events"
VALUES = KORZEN / "apps" / "server"
RAM = 125 * 1024**3
PLATFORM = next(c for c in COMPONENTS if c["id_kodu"] == "platform")
UNIT_NAMES = {
    "production": "danaco-nexus-2-valkey-events",
    "staging": "danaco-nexus-2-valkey-events-staging",
}
# Instancja → środowisko rejestru, którego konto uruchamia proces, i klaster grupy gniazd.
OWNER_ENVIRONMENT = {"production": "produkcja", "staging": "test"}
SOCKET_CLUSTER = {"production": "produkcja", "staging": "przedsionki"}


def _values(instance: str) -> dict[str, str]:
    return wczytaj_wartosci(VALUES / f"values-valkey-events-{instance}.env")


def _render(name: str, instance: str) -> str:
    return configs.renderuj(czytaj(TEMPLATES / name), _values(instance))


def _unit(instance: str) -> dict:
    return next(j for j in PLATFORM["jednostki"] if j["nazwa"] == UNIT_NAMES[instance])


@pytest.mark.parametrize("instance", sorted(INSTANCES))
def test_konfiguracja_ma_ustawienia_z_rozdzialu_5_2(instance: str) -> None:
    lines = _render("valkey-events.conf.template", instance).splitlines()
    for setting in ("port 0", "appendonly yes", "appendfsync everysec", "unixsocketperm 770"):
        assert setting in lines
    assert "maxmemory-policy noeviction" in lines
    assert 'save ""' in lines
    assert not [line for line in lines if line.startswith(("bind", "requirepass", "protected"))]


@pytest.mark.parametrize("instance", sorted(INSTANCES))
def test_maxmemory_z_wartosci_zgadza_sie_ze_stala_kontroli(instance: str) -> None:
    assert (
        bajty(_values(instance)["EVENTS_MAXMEMORY"].upper().replace("MB", "M"), RAM)
        == (MAXMEMORY_BYTES[instance])
    )


@pytest.mark.parametrize("instance", sorted(INSTANCES))
def test_jednostka_dziala_na_koncie_i_grupie_gniazd_klastra(instance: str) -> None:
    unit = _render("valkey-events.service.template", instance)
    owner = PLATFORM["srodowiska"][OWNER_ENVIRONMENT[instance]]["konto"]
    assert f"User={owner}\n" in unit
    assert f"Group={GRUPA_GNIAZD[SOCKET_CLUSTER[instance]]}\n" in unit
    assert "RestrictAddressFamilies=AF_UNIX\n" in unit
    assert "RequiresMountsFor=/danaco-nexus/danaco-projects/danaco-nexus-2.0 /danaco-nexus/danaco-services/valkey\n" in unit
    assert "OnFailure=danaco-nexus-2-powiadom@%n.service\n" in unit
    assert not [line for line in unit.splitlines() if "/danaco-nexus/danaco-projects/danaco-nexus-1.0" in line]


@pytest.mark.parametrize("instance", sorted(INSTANCES))
def test_limity_jednostki_zgadzaja_sie_z_rejestrem(instance: str) -> None:
    unit = _render("valkey-events.service.template", instance)
    limits = _unit(instance)["limity"]
    for key in ("MemoryHigh", "MemoryMax", "TasksMax", "CPUWeight"):
        assert f"{key}={limits[key]}\n" in unit
    assert bajty(limits["MemoryHigh"], RAM) < bajty(limits["MemoryMax"], RAM)
    assert bajty(limits["MemoryMax"], RAM) > MAXMEMORY_BYTES[instance]


@pytest.mark.parametrize("instance", sorted(INSTANCES))
def test_sciezki_wartosci_sa_zgodne_z_ukladem_polecenia(instance: str) -> None:
    values = _values(instance)
    assert values["EVENTS_SOCKET"] == socket_path(instance)
    assert values["EVENTS_ACL"] == str(acl_path(KORZEN_SRODOWISK, instance))
    assert values["EVENTS_DATA"] == str(acl_path(KORZEN_SRODOWISK, instance).parent)
    assert values["EVENTS_INSTANCE"] == instance


def test_rejestr_ma_dwie_jednostki_szyny_poza_nazwami_obecnego_systemu() -> None:
    names = {
        nazwa_jednostki(j, "produkcja" if "produkcja" in j["srodowiska"] else "przedsionek")
        for j in PLATFORM["jednostki"]
        if (j["rola"] or "").startswith("valkey-events")
    }
    assert names == set(UNIT_NAMES.values())
    assert _unit("staging")["obsluguje_srodowiska"] == ["test", "przedsionek"]


def test_kazdy_typ_ma_wlasciciela_strumienia_bedacego_skladnikiem_z_valkey() -> None:
    with_valkey = {
        c["id_kodu"] for c in COMPONENTS if c["srodowiska"].get("produkcja", {}).get("valkey")
    }
    assert stream_owners(load_event_registry()) <= with_valkey


def test_kontrola_pliku_wykrywa_odstepstwa_od_rejestru() -> None:
    events = load_event_registry()
    text = event_bus_acl.render_event_bus_acl(
        COMPONENTS, events, "production", lambda u: u.nazwa[-1] * 48, "a" * 48
    )
    assert event_bus_check.check_file(text, COMPONENTS, events, "production") == []
    broken = text.replace("user default off", "user default on")
    broken = broken.replace("(+xadd ~nexus:events:cloud)", "(+xadd ~nexus:events:*)")
    broken += "user obcy on #" + "0" * 64 + " +@all ~*\n"
    problems = event_bus_check.check_file(broken, COMPONENTS, events, "production")
    assert any(p.startswith("default:") for p in problems)
    assert any(p.startswith("nexus_cloud: reguły inne") for p in problems)
    assert "obcy: użytkownik spoza rejestru" in problems
    missing = "\n".join(text.splitlines()[:-1]) + "\n"
    assert any(
        "brak użytkownika" in p
        for p in event_bus_check.check_file(missing, COMPONENTS, events, "production")
    )


def test_polecenie_hasel_bez_execute_niczego_nie_zaklada(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert event_bus_acl.main(["--root", str(tmp_path), "passwords", "production"]) == 0
    assert "BRAK" in capsys.readouterr().out
    assert list(tmp_path.rglob("*")) == []


def test_render_bez_hasel_konczy_sie_kodem_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert event_bus_acl.main(["--root", str(tmp_path), "render", "staging"]) == 2
    assert "brak plików z hasłami" in capsys.readouterr().err
