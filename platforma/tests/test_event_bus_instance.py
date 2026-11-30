# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Prawdziwe instancje szyny zdarzeń Valkey: ustawienia, NOPERM, trwałość AOF i kontrola szyny."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest

from paths import SZABLONY
from server import event_bus_acl, event_bus_check, secrets_write, valkey_acl
from server.event_bus_paths import acl_path, admin_password_path
from server.secrets_manifest import KATALOG_SRODOWISKA
from server.valkey_client import BladOdpowiedzi, jako_uzytkownik, wyslij
from services import configs
from services.event_bus_acl import INSTANCES, MAXMEMORY_BYTES
from services.files import czytaj
from services.registry import wczytaj_rejestr
from services.values import wczytaj_wartosci

SERVER = shutil.which("valkey-server")
pytestmark = pytest.mark.skipif(SERVER is None, reason="brak valkey-server w PATH")
COMPONENTS = wczytaj_rejestr()
TEMPLATE = SZABLONY / "valkey-events" / "valkey-events.conf.template"
VALUES = Path(__file__).resolve().parents[1] / "apps" / "server"


@dataclass
class EventBus:
    name: str
    root: Path
    socket: str
    process: subprocess.Popen[bytes]

    def password(self, environment: str, component: str) -> str:
        path = self.root / KATALOG_SRODOWISKA[environment] / component / "secrets" / "valkey-haslo"
        return path.read_text(encoding="utf-8").strip()

    def as_user(self, user: str, environment: str, component: str, *command: str) -> object:
        password = self.password(environment, component)
        return jako_uzytkownik(self.socket, user, password, [command])[0]

    def as_admin(self, *command: str) -> object:
        password = admin_password_path(self.root, self.name).read_text(encoding="utf-8").strip()
        return jako_uzytkownik(self.socket, "nexus_admin", password, [command])[0]


def _start(name: str, root: Path, socket: str) -> subprocess.Popen[bytes]:
    data = acl_path(root, name).parent
    values = wczytaj_wartosci(VALUES / f"values-valkey-events-{name}.env")
    values.update(EVENTS_SOCKET=socket, EVENTS_DATA=str(data), EVENTS_ACL=str(data / "users.acl"))
    (data / "valkey-events.conf").write_text(
        configs.renderuj(czytaj(TEMPLATE), values), encoding="utf-8"
    )
    process = subprocess.Popen(
        [SERVER or "", str(data / "valkey-events.conf"), "--supervised", "no"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(100):
        if os.path.exists(socket):
            return process
        time.sleep(0.05)
    process.kill()
    raise AssertionError("Valkey szyny nie utworzył gniazda")


def _prepare(name: str, root: Path) -> None:
    for component in COMPONENTS:
        for environment in ("produkcja", "test", "przedsionek"):
            (root / KATALOG_SRODOWISKA[environment] / component["id_kodu"]).mkdir(
                parents=True, exist_ok=True
            )
    admin_password_path(root, name).parent.mkdir(parents=True, exist_ok=True)
    acl_path(root, name).parent.mkdir(parents=True, exist_ok=True)
    valkey_acl.zaloz_hasla(COMPONENTS, root, INSTANCES[name], True, admin_password_path(root, name))
    valkey_acl.zapisz_acl(acl_path(root, name), event_bus_acl.render(COMPONENTS, root, name), None)


@pytest.fixture(params=sorted(INSTANCES))
def bus(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> Iterator[EventBus]:
    name: str = request.param
    monkeypatch.setattr(secrets_write, "ustaw_wlasciciela", lambda descriptor, account: None)
    # Ścieżka gniazda uniksowego ma limit ok. 107 znaków, więc katalog roboczy jest krótki.
    directory = Path(tempfile.mkdtemp(prefix="eb-"))
    root = directory / "environments"
    _prepare(name, root)
    socket = str(directory / "e.sock")
    process = _start(name, root, socket)
    try:
        yield EventBus(name, root, socket, process)
    finally:
        process.terminate()
        process.wait(timeout=10)
        shutil.rmtree(directory)


def _error(answer: object, code: str) -> bool:
    return isinstance(answer, BladOdpowiedzi) and answer.zaczyna(code)


def _own(bus: EventBus) -> tuple[str, str, str]:
    """Użytkownik cloud instancji, jego środowisko i prefiks strumieni."""
    if bus.name == "production":
        return "nexus_cloud", "produkcja", ""
    return "nexus_cloud_test", "test", "test:"


def test_ustawienia_instancji_wedlug_rozdzialu_5_2(bus: EventBus) -> None:
    expected = {
        "appendonly": b"yes",
        "appendfsync": b"everysec",
        "maxmemory-policy": b"noeviction",
        "port": b"0",
        "maxmemory": str(MAXMEMORY_BYTES[bus.name]).encode(),
    }
    for setting, value in expected.items():
        assert bus.as_admin("CONFIG", "GET", setting) == [setting.encode(), value]


def test_polaczenie_bez_uwierzytelnienia_daje_noauth(bus: EventBus) -> None:
    assert _error(wyslij(bus.socket, [("PING",)])[0], "NOAUTH")


def test_skladnik_publikuje_tylko_do_swojego_strumienia(bus: EventBus) -> None:
    user, environment, prefix = _own(bus)
    own = f"{prefix}nexus:events:cloud"
    entry = bus.as_user(user, environment, "cloud", "XADD", own, "*", "field", "value")
    assert isinstance(entry, bytes)
    for stream in (f"{prefix}nexus:events:identity", f"{prefix}nexus:events:dead:mail.events"):
        answer = bus.as_user(user, environment, "cloud", "XADD", stream, "*", "f", "v")
        assert _error(answer, "NOPERM")
    other = "staging:nexus:events:cloud" if prefix == "test:" else "test:nexus:events:cloud"
    answer = bus.as_user(user, environment, "cloud", "XADD", other, "*", "f", "v")
    assert _error(answer, "NOPERM")


def test_poczta_nie_zapisze_do_strumienia_chmury(bus: EventBus) -> None:
    user, environment, prefix = (
        ("nexus_mail", "produkcja", "")
        if bus.name == "production"
        else ("nexus_mail_test", "test", "test:")
    )
    answer = bus.as_user(
        user, environment, "mail", "XADD", f"{prefix}nexus:events:cloud", "*", "f", "v"
    )
    assert _error(answer, "NOPERM")


def test_skladnik_nie_ma_polecen_administracyjnych_ani_pubsub(bus: EventBus) -> None:
    user, environment, prefix = _own(bus)
    for command in (("FLUSHALL",), ("CONFIG", "GET", "dir"), ("ACL", "LIST"), ("KEYS", "*")):
        assert _error(bus.as_user(user, environment, "cloud", *command), "NOPERM")
    assert _error(bus.as_user(user, environment, "cloud", "PUBLISH", f"{prefix}x", "m"), "NOPERM")


def test_konsument_czyta_strumien_i_deduplikuje_tylko_swoje_klucze(bus: EventBus) -> None:
    cloud, cloud_env, prefix = _own(bus)
    photos = cloud.replace("cloud", "photos")
    stream = f"{prefix}nexus:events:cloud"
    bus.as_user(cloud, cloud_env, "cloud", "XADD", stream, "*", "field", "value")
    group = ("XGROUP", "CREATE", stream, "photos.ingest", "0")
    assert bus.as_user(photos, cloud_env, "photos", *group) == "OK"
    read = ("XREADGROUP", "GROUP", "photos.ingest", "c1", "COUNT", "1", "STREAMS", stream, ">")
    assert isinstance(bus.as_user(photos, cloud_env, "photos", *read), list)
    own_key = f"{prefix}nexus:dedup:photos.ingest:id1"
    assert bus.as_user(photos, cloud_env, "photos", "SET", own_key, "1", "NX", "EX", "60") == "OK"
    foreign_key = f"{prefix}nexus:dedup:cloud.events:id1"
    answer = bus.as_user(photos, cloud_env, "photos", "SET", foreign_key, "1", "NX", "EX", "60")
    assert _error(answer, "NOPERM")


def test_strumien_przezywa_restart_dzieki_aof(bus: EventBus) -> None:
    cloud, cloud_env, prefix = _own(bus)
    photos = cloud.replace("cloud", "photos")
    stream = f"{prefix}nexus:events:cloud"
    bus.as_user(cloud, cloud_env, "cloud", "XADD", stream, "*", "field", "value")
    time.sleep(1.2)
    bus.process.kill()
    bus.process.wait(timeout=10)
    os.remove(bus.socket)
    bus.process = _start(bus.name, bus.root, bus.socket)
    group = ("XGROUP", "CREATE", stream, "photos.ingest", "0")
    assert bus.as_user(photos, cloud_env, "photos", *group) == "OK"
    read = ("XREADGROUP", "GROUP", "photos.ingest", "c1", "STREAMS", stream, ">")
    answer = bus.as_user(photos, cloud_env, "photos", *read)
    assert isinstance(answer, list) and len(answer[0][1]) == 1


def test_administrator_nie_czyta_kluczy_i_nie_zmienia_ustawien(bus: EventBus) -> None:
    assert _error(bus.as_admin("GET", "nexus:events:cloud"), "NOPERM")
    assert _error(bus.as_admin("CONFIG", "SET", "maxmemory-policy", "allkeys-lru"), "NOPERM")
    assert bus.as_admin("PING") == "PONG"


def test_kontrola_szyny_przechodzi_dla_kazdego_srodowiska_instancji(bus: EventBus) -> None:
    for instance, registry_environment in event_bus_check.ENVIRONMENTS.values():
        if instance != bus.name:
            continue
        problems = event_bus_check.check_event_bus(
            bus.root, bus.name, None, bus.socket, registry_environment
        )
        assert problems == [], registry_environment


def test_kontrola_wykrywa_za_szerokie_prawa_wczytane_do_instancji(bus: EventBus) -> None:
    text = czytaj(acl_path(bus.root, bus.name))
    widened = text.replace("(+xadd ~nexus:events:cloud)", "(+xadd ~nexus:events:*)")
    widened = widened.replace("(+xadd ~test:nexus:events:cloud)", "(+xadd ~test:nexus:events:*)")
    assert widened != text
    valkey_acl.zapisz_acl(acl_path(bus.root, bus.name), widened, None)
    valkey_acl.zaladuj(
        bus.root, INSTANCES[bus.name], bus.socket, admin_password_path(bus.root, bus.name)
    )
    environment = "produkcja" if bus.name == "production" else "test"
    problems = event_bus_check.check_event_bus(bus.root, bus.name, None, bus.socket, environment)
    assert any("XADD" in problem and "cloud" in problem for problem in problems)
    assert any("reguły inne" in problem for problem in problems)


def test_polecenie_kontroli_zwraca_kod_0_dla_zgodnej_instancji(
    bus: EventBus, capsys: pytest.CaptureFixture[str]
) -> None:
    code = event_bus_acl.main(["--root", str(bus.root), "check", bus.name, "--socket", bus.socket])
    assert code == 0
    assert capsys.readouterr().out.strip().endswith("OK")


def test_load_po_rotacji_hasla_bez_restartu(bus: EventBus) -> None:
    cloud, cloud_env, _ = _own(bus)
    old = bus.password(cloud_env, "cloud")
    path = bus.root / KATALOG_SRODOWISKA[cloud_env] / "cloud" / "secrets" / "valkey-haslo"
    secrets_write.zapisz_sekret(path, "n" * 48, "root")
    assert event_bus_acl.main(["--root", str(bus.root), "render", bus.name]) == 0
    code = event_bus_acl.main(["--root", str(bus.root), "load", bus.name, "--socket", bus.socket])
    assert code == 0
    assert _error(jako_uzytkownik(bus.socket, cloud, old, [("PING",)])[0], "WRONGPASS")
    assert jako_uzytkownik(bus.socket, cloud, "n" * 48, [("PING",)]) == ["PONG"]


def test_polecenie_doctora_dla_srodowiska_instancji(
    bus: EventBus, capsys: pytest.CaptureFixture[str]
) -> None:
    for environment, (instance, _) in event_bus_check.ENVIRONMENTS.items():
        if instance != bus.name:
            continue
        argv = ["--environment", environment, "--root", str(bus.root), "--socket", bus.socket]
        assert event_bus_check.main(argv) == 0
        assert capsys.readouterr().out.strip() == "OK"


def test_polecenie_doctora_zglasza_brak_gniazda_i_pliku(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    argv = ["--environment", "production", "--root", str(tmp_path)]
    assert event_bus_check.main(argv) == 2
    assert "BŁĄD" in capsys.readouterr().err


def test_polecenie_doctora_wypisuje_problemy_niezgodnej_instancji(
    bus: EventBus, capsys: pytest.CaptureFixture[str]
) -> None:
    text = czytaj(acl_path(bus.root, bus.name)).replace("user default off", "user default on")
    valkey_acl.zapisz_acl(acl_path(bus.root, bus.name), text, None)
    environment = "production" if bus.name == "production" else "test"
    argv = ["--environment", environment, "--root", str(bus.root), "--socket", bus.socket]
    assert event_bus_check.main(argv) == 1
    assert "BŁĄD default:" in capsys.readouterr().out
