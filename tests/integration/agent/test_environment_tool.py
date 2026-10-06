"""Narzędzie ``srodowisko`` (strefy środowisk: Windows) z atrapą usługi ``danaco-srodowiska``."""

from __future__ import annotations

import io
import json
import os
import socket
import tarfile
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from nexus_agent.programs import catalog as program_catalog
from nexus_agent.engine import runner
from nexus_agent.engine.code_workspaces import ZMIENNA_KATALOG_PROJEKTU
from nexus_agent.tools import registry
from nexus_agent.tools import environment as narzedzie_srodowisko
from nexus_agent.tools.base import ToolContext, ToolError
from support.harness import ToolHarness


def _tar(pliki: dict[str, bytes], dowiazanie: str = "") -> bytes:
    bufor = io.BytesIO()
    with tarfile.open(fileobj=bufor, mode="w:gz") as tar:
        for nazwa, dane in pliki.items():
            info = tarfile.TarInfo(nazwa)
            info.size = len(dane)
            tar.addfile(info, io.BytesIO(dane))
        if dowiazanie:
            info = tarfile.TarInfo(dowiazanie)
            info.type = tarfile.SYMTYPE
            info.linkname = "/etc/passwd"
            tar.addfile(info)
    return bufor.getvalue()


def _png() -> bytes:
    bufor = io.BytesIO()
    Image.new("RGB", (1280, 800), (30, 90, 200)).save(bufor, format="PNG")
    return bufor.getvalue()


class AtrapaUslugi:
    """Gniazdo uniksowe z protokołem usługi: zapisuje żądania, odpowiada według ``odpowiedzi``."""

    def __init__(self) -> None:
        self.katalog = Path(tempfile.mkdtemp(prefix="srod-"))
        self.sciezka = str(self.katalog / "api.sock")
        self.zadania: list[dict[str, Any]] = []
        self.dane: list[bytes] = []
        self.odpowiedzi: dict[str, Any] = {}
        self.serwer = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.serwer.bind(self.sciezka)
        self.serwer.listen(8)
        self.watek = threading.Thread(target=self._petla, daemon=True)
        self.watek.start()

    def _petla(self) -> None:
        while True:
            try:
                polaczenie, _ = self.serwer.accept()
            except OSError:
                return
            with polaczenie:
                plik = polaczenie.makefile("rb")
                naglowek = json.loads(plik.readline())
                self.zadania.append(naglowek)
                rozmiar = int(naglowek.get("rozmiar", 0))
                if rozmiar:
                    self.dane.append(plik.read(rozmiar))
                odpowiedz = self.odpowiedzi.get(naglowek["op"], {"ok": True, "wynik": {}})
                for ramka in odpowiedz.get("ramki", []):
                    polaczenie.sendall((json.dumps(ramka) + "\n").encode())
                if "dane" in odpowiedz:
                    polaczenie.sendall(
                        (json.dumps({"typ": "dane", "rozmiar": len(odpowiedz["dane"])}) + "\n").encode()
                    )
                    polaczenie.sendall(odpowiedz["dane"])
                koniec = {"typ": "koniec", "ok": odpowiedz.get("ok", True)}
                koniec["wynik" if koniec["ok"] else "blad"] = odpowiedz.get("wynik", odpowiedz.get("blad"))
                polaczenie.sendall((json.dumps(koniec) + "\n").encode())

    def zamknij(self) -> None:
        self.serwer.close()


@pytest.fixture
def usluga() -> AtrapaUslugi:
    atrapa = AtrapaUslugi()
    yield atrapa
    atrapa.zamknij()


@pytest.fixture
def kontekst(
    harness: ToolHarness, usluga: AtrapaUslugi, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> ToolContext:
    harness.settings = harness.settings.model_copy(update={"environments_socket": usluga.sciezka})
    projekt = tmp_path / "projekt"
    projekt.mkdir()
    monkeypatch.setenv(ZMIENNA_KATALOG_PROJEKTU, str(projekt))
    monkeypatch.setenv("NEXUS_CONVERSATION_ID", "11111111-2222-3333-4444-555555555555")
    ctx = harness.context()
    # Instrukcje maszyn pobrane — testy operacji sprawdzają protokół, obowiązek instrukcji ma własne testy.
    for strefa in ("windows", "android", "linux"):
        narzedzie_srodowisko.oznacz_poznana(ctx.run_id, strefa)
    return ctx


def _wywolaj(kontekst: ToolContext, **argumenty: Any):
    narzedzie = registry.get("srodowisko")
    return narzedzie.handler(kontekst, narzedzie.parse(argumenty))


def test_narzedzie_widoczne_dla_agenta_i_mowi_ze_windows_jest() -> None:
    assert registry.dla_agenta("srodowisko")
    opis = registry.get("srodowisko").definition()["description"]
    assert "nigdy nie mów, że brak" in opis and "Windows" in opis


def test_przeslij_pakuje_projekt_bez_dowiazan_zaleznosci_i_wynikow(
    kontekst: ToolContext, usluga: AtrapaUslugi
) -> None:
    projekt = Path(os.environ[ZMIENNA_KATALOG_PROJEKTU])
    (projekt / "src").mkdir()
    (projekt / "src" / "Program.cs").write_text("Console.WriteLine(1);")
    (projekt / "Witaj.csproj").write_text("<Project/>")
    (projekt / "node_modules" / "x").mkdir(parents=True)
    (projekt / "node_modules" / "x" / "a.js").write_text("1")
    (projekt / ".git").mkdir()
    (projekt / ".git" / "HEAD").write_text("ref")
    (projekt / "wyniki-windows").mkdir()
    (projekt / "wyniki-windows" / "stary.exe").write_bytes(b"MZ")
    (projekt / "haslo").symlink_to("/etc/passwd")
    usluga.odpowiedzi["przeslij"] = {"ok": True, "wynik": {"plikow": 2}}
    _wywolaj(kontekst, operacja="przeslij")
    naglowek = usluga.zadania[-1]
    assert naglowek["op"] == "przeslij" and naglowek["strefa"] == "windows"
    # Tożsamość zadania pochodzi z serwera MCP (konto i rozmowa), nie z argumentów modelu.
    assert naglowek["zadanie"] == f"nexus:{kontekst.owner_id}:11111111-2222-3333-4444-555555555555"
    with tarfile.open(fileobj=io.BytesIO(usluga.dane[-1]), mode="r:gz") as tar:
        nazwy = sorted(tar.getnames())
    assert nazwy == ["Witaj.csproj", "src/Program.cs"]


def test_zadanie_nie_przyjmuje_tozsamosci_od_modelu(kontekst: ToolContext) -> None:
    with pytest.raises(ToolError):
        _wywolaj(kontekst, operacja="stan", zadanie="cudze")


def test_pobierz_rozpakowuje_wyniki_do_projektu(kontekst: ToolContext, usluga: AtrapaUslugi) -> None:
    usluga.odpowiedzi["pobierz"] = {
        "ok": True,
        "wynik": {"plikow": 2},
        "dane": _tar({"out/Witaj.exe": b"MZ\x90", "TestResults/wynik.trx": b"<xml/>"}),
    }
    wynik = _wywolaj(kontekst, operacja="pobierz", sciezki=["out", "TestResults"])
    projekt = Path(os.environ[ZMIENNA_KATALOG_PROJEKTU])
    assert (projekt / "wyniki-windows" / "out" / "Witaj.exe").read_bytes() == b"MZ\x90"
    assert sorted(wynik.data["pliki"]) == ["TestResults/wynik.trx", "out/Witaj.exe"]
    assert usluga.zadania[-1]["sciezki"] == ["out", "TestResults"]


@pytest.mark.parametrize(
    ("pliki", "dowiazanie"),
    [({"../poza.txt": b"x"}, ""), ({"/etc/cron.d/x": b"x"}, ""), ({"ok.txt": b"x"}, "link")],
)
def test_pobierz_odrzuca_ucieczke_i_dowiazania(
    kontekst: ToolContext, usluga: AtrapaUslugi, pliki: dict[str, bytes], dowiazanie: str
) -> None:
    usluga.odpowiedzi["pobierz"] = {"ok": True, "wynik": {}, "dane": _tar(pliki, dowiazanie)}
    with pytest.raises(ToolError):
        _wywolaj(kontekst, operacja="pobierz", sciezki=["*"])
    projekt = Path(os.environ[ZMIENNA_KATALOG_PROJEKTU])
    assert not (projekt.parent / "poza.txt").exists()


def test_pobierz_nie_idzie_za_dowiazaniem_katalogu_wynikow(
    kontekst: ToolContext, usluga: AtrapaUslugi, tmp_path: Path
) -> None:
    projekt = Path(os.environ[ZMIENNA_KATALOG_PROJEKTU])
    cel = tmp_path / "cudzy"
    cel.mkdir()
    (projekt / "wyniki-windows").symlink_to(cel)
    usluga.odpowiedzi["pobierz"] = {"ok": True, "wynik": {}, "dane": _tar({"a.exe": b"MZ"})}
    with pytest.raises(ToolError):
        _wywolaj(kontekst, operacja="pobierz", sciezki=["a.exe"])
    assert not any(cel.iterdir())


def test_polecenie_zbiera_wyjscie_i_zapisuje_dziennik(kontekst: ToolContext, usluga: AtrapaUslugi) -> None:
    usluga.odpowiedzi["polecenie"] = {
        "ok": True,
        "ramki": [
            {"typ": "wyjscie", "tekst": "Kompilacja...\n"},
            {"typ": "wyjscie", "tekst": "Witaj z Windows\n"},
        ],
        "wynik": {"kod": 0, "czas_s": 3.2},
    }
    wynik = _wywolaj(kontekst, operacja="polecenie", polecenie="dotnet run", czas_s=600)
    assert wynik.data["kod"] == 0 and "Witaj z Windows" in wynik.data["wyjscie"]
    assert usluga.zadania[-1]["czas_s"] == 600
    projekt = Path(os.environ[ZMIENNA_KATALOG_PROJEKTU])
    assert "Witaj z Windows" in (projekt / wynik.data["dziennik_w_projekcie"]).read_text()


def test_ekran_zwraca_obraz_i_zapisuje_zrzut(kontekst: ToolContext, usluga: AtrapaUslugi) -> None:
    usluga.odpowiedzi["ekran"] = {"ok": True, "wynik": {"bajtow": 1}, "dane": _png()}
    wynik = _wywolaj(kontekst, operacja="ekran")
    assert wynik.images and wynik.data["ekran"] == {"szerokosc": 1280, "wysokosc": 800}
    assert wynik.data["zrzut_w_projekcie"].startswith("wyniki-windows/ekrany/")


def test_odmowa_uslugi_wraca_jako_blad(kontekst: ToolContext, usluga: AtrapaUslugi) -> None:
    usluga.odpowiedzi["start"] = {"ok": False, "blad": "strefa windows jest zajęta"}
    with pytest.raises(ToolError, match="zajęta"):
        _wywolaj(kontekst, operacja="start", czekaj_s=0)


def test_stan_bez_sciezek_serwera_i_cudzych_zadan(kontekst: ToolContext, usluga: AtrapaUslugi) -> None:
    usluga.odpowiedzi["stan"] = {
        "ok": True,
        "wynik": {
            "katalog": "/danaco/srodowiska/windows",
            "maszyna": "działa",
            "sesja": {"konto": "danaco-nexus", "zadanie": "nexus:inne:konto"},
            "kolejka": [{"zadanie": "x"}],
            "migawki": ["a"],
        },
    }
    wynik = _wywolaj(kontekst, operacja="stan")
    tekst = json.dumps(wynik.data)
    assert "/danaco" not in tekst and "nexus:inne" not in tekst and wynik.data["kolejka"] == 1


def test_brak_uslugi_to_awaria_a_nie_brak_windows(harness: ToolHarness) -> None:
    harness.settings = harness.settings.model_copy(update={"environments_socket": "/nie-istnieje/api.sock"})
    with pytest.raises(ToolError, match="nie brak Windows"):
        _wywolaj(harness.context(), operacja="stan")


def test_konto_probne_bez_maszyny(harness: ToolHarness) -> None:
    kontekst = ToolContext(
        harness.settings,
        uuid.uuid4(),
        resolve_file=lambda _: None,
        cancel=threading.Event(),
        progress=lambda _: None,
        gosc=True,
    )
    with pytest.raises(ToolError, match="próbnym"):
        _wywolaj(kontekst, operacja="stan")


def test_katalog_projektu_do_serwera_mcp_tylko_od_runnera(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    ids = (uuid.uuid4(), uuid.uuid4(), uuid.uuid4())
    monkeypatch.setenv(ZMIENNA_KATALOG_PROJEKTU, "/podlozony")
    assert ZMIENNA_KATALOG_PROJEKTU not in runner.srodowisko_mcp(*ids)
    assert runner.srodowisko_mcp(*ids, projekt=tmp_path)[ZMIENNA_KATALOG_PROJEKTU] == str(tmp_path)
    env = next(iter(runner.mcp_config(*ids, projekt=tmp_path)["mcpServers"].values()))["env"]
    assert env[ZMIENNA_KATALOG_PROJEKTU] == str(tmp_path)


def test_instrukcja_trybu_kod_mowi_o_windows() -> None:
    tryb = (Path(runner.__file__).with_name("tryby") / "code.md").read_text(encoding="utf-8")
    assert "Nigdy nie twierdź, że brak" in tryb and "srodowisko" in tryb
    for haslo in ("WinUI", "MAUI", "Flutter", "Electron", "Tauri", "Go i Rust"):
        assert haslo in tryb


def test_opis_mowi_o_androidzie_linuksie_i_przerobkach_programow() -> None:
    opis = registry.get("srodowisko").definition()["description"]
    hasla = ("Android 15", "Debian 13", "przeslij_program", "nigdy nie zmieniasz na miejscu", "bundletool")
    for haslo in hasla:
        assert haslo in opis


def test_przeslij_wybrane_sciezki_projektu(kontekst: ToolContext, usluga: AtrapaUslugi) -> None:
    projekt = Path(os.environ[ZMIENNA_KATALOG_PROJEKTU])
    apk = projekt / "build" / "app" / "outputs" / "flutter-apk"
    apk.mkdir(parents=True)
    (apk / "app-release.apk").write_bytes(b"PK\x03\x04")
    (projekt / "build" / "duzy.bin").write_bytes(b"0" * 1000)
    (projekt / "lib").mkdir()
    (projekt / "lib" / "main.dart").write_text("void main() {}")
    usluga.odpowiedzi["przeslij"] = {"ok": True, "wynik": {"plikow": 1, "pakiety_do_instalacji": ["x.apk"]}}
    apk_w_projekcie = "build/app/outputs/flutter-apk/app-release.apk"
    _wywolaj(kontekst, operacja="przeslij", strefa="android", sciezki=[apk_w_projekcie])
    assert usluga.zadania[-1]["strefa"] == "android"
    with tarfile.open(fileobj=io.BytesIO(usluga.dane[-1]), mode="r:gz") as tar:
        assert tar.getnames() == ["build/app/outputs/flutter-apk/app-release.apk"]


@pytest.mark.parametrize("sciezka", ["../poza", "/etc/passwd", "nie-ma.apk"])
def test_przeslij_wybrane_odrzuca_ucieczke_i_brak(kontekst: ToolContext, sciezka: str) -> None:
    with pytest.raises(ToolError):
        _wywolaj(kontekst, operacja="przeslij", strefa="android", sciezki=[sciezka])


def test_android_instaluj_uruchom_i_profil(kontekst: ToolContext, usluga: AtrapaUslugi) -> None:
    usluga.odpowiedzi["start"] = {"ok": True, "wynik": {"start_s": 11.7, "profil": "tablet"}}
    _wywolaj(kontekst, operacja="start", strefa="android", profil="tablet")
    assert usluga.zadania[-1]["profil"] == "tablet"
    usluga.odpowiedzi["instaluj"] = {"ok": True, "wynik": {"pakiet": "pl.danaco.proba"}}
    wynik = _wywolaj(kontekst, operacja="instaluj", strefa="android", plik="app-release.apk")
    assert wynik.data["pakiet"] == "pl.danaco.proba" and usluga.zadania[-1]["plik"] == "app-release.apk"
    usluga.odpowiedzi["uruchom"] = {"ok": True, "wynik": {"uruchomiono": "pl.danaco.proba/.MainActivity"}}
    usluga.odpowiedzi["ekran"] = {"ok": True, "wynik": {"bajtow": 1}, "dane": _png()}
    wynik = _wywolaj(kontekst, operacja="uruchom", strefa="android", pakiet="pl.danaco.proba")
    assert wynik.images and [z["op"] for z in usluga.zadania[-2:]] == ["uruchom", "ekran"]
    assert wynik.data["zrzut_w_projekcie"].startswith("wyniki-android/ekrany/")


def test_operacje_androida_tylko_w_strefie_android(kontekst: ToolContext) -> None:
    with pytest.raises(ToolError, match="android"):
        _wywolaj(kontekst, operacja="instaluj", strefa="windows", plik="a.apk")


def test_dziennik_zapisuje_logcat_w_projekcie(kontekst: ToolContext, usluga: AtrapaUslugi) -> None:
    usluga.odpowiedzi["dziennik"] = {"ok": True, "wynik": {"dziennik": "I flutter: gotowe\n", "linii": 1}}
    wynik = _wywolaj(kontekst, operacja="dziennik", strefa="android", pakiet="pl.danaco.proba")
    projekt = Path(os.environ[ZMIENNA_KATALOG_PROJEKTU])
    assert "flutter: gotowe" in (projekt / wynik.data["dziennik_w_projekcie"]).read_text()


def test_przeslij_program_do_maszyny(kontekst: ToolContext, usluga: AtrapaUslugi) -> None:
    usluga.odpowiedzi["przeslij-program"] = {
        "ok": True,
        "wynik": {"program": "kod/scrcpy", "w_maszynie": "/home/danaco/programy/scrcpy"},
    }
    wynik = _wywolaj(kontekst, operacja="przeslij_program", strefa="linux", program="scrcpy")
    assert usluga.zadania[-1]["op"] == "przeslij-program" and usluga.zadania[-1]["program"] == "scrcpy"
    assert "/home/danaco/programy/scrcpy" in wynik.summary
    with pytest.raises(ToolError):
        _wywolaj(kontekst, operacja="przeslij_program", strefa="linux")


def test_stan_wielu_gniazd_bez_cudzych_kont(kontekst: ToolContext, usluga: AtrapaUslugi) -> None:
    usluga.odpowiedzi["stan"] = {
        "ok": True,
        "wynik": {
            "gniazda": 2,
            "sesje": [{"konto": "admin", "zadanie": "admin-cli", "rola": "admin", "gniazdo": 1}],
            "kolejka": [],
        },
    }
    wynik = _wywolaj(kontekst, operacja="stan", strefa="android")
    tekst = json.dumps(wynik.data)
    assert "admin-cli" not in tekst and '"konto"' not in tekst and wynik.data["sesje"][0]["gniazdo"] == 1


MASZYNY = {
    "polecenie": "danaco-srodowisko",
    "maszyny": {
        "linux": {
            "system": "Debian 13",
            "opis": "Debian 13 bez grafiki, z sudo.",
            "skill": "maszyna-linux",
            "gniazda": 2,
            "uprawnienia": "konto `danaco` w grupie `sudo`, `NOPASSWD: ALL`",
            "zasoby": {"ram": "16G"},
            "limity": {
                "polecenie_maks_s": 7200,
                "przeslanie_maks_mb": 2048,
                "wyniki_maks_mb": 2048,
                "program_maks_mb": 4096,
            },
            "limity_rol": {
                "nexus": {"sesja_maks_s": 7200, "bezczynnosc_s": 900},
                "admin": {"sesja_maks_s": 14400, "bezczynnosc_s": 1800},
            },
            "wzorzec": {
                "narzedzia": "Notatka administratora o odtworzeniu wzorca.\n| Narzędzie | Stan |\n"
                "|---|---|\n| gcc | jest |\n| Go | **brak** |"
            },
        },
        "windows": {
            "system": "Windows 11",
            "opis": "Windows do .NET.",
            "skill": "maszyna-windows",
            "gniazda": 2,
        },
    },
}


@pytest.fixture
def wykaz_maszyn(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    plik = tmp_path / "maszyny.json"
    plik.write_text(json.dumps(MASZYNY), encoding="utf-8")
    skille = tmp_path / "skille"
    (skille / "maszyna-linux").mkdir(parents=True)
    (skille / "maszyna-linux" / "SKILL.md").write_text(
        "---\nname: maszyna-linux\n---\n# Linux: start, pobierz\n"
    )
    monkeypatch.setattr(program_catalog, "MASZYNY", plik)
    monkeypatch.setattr(program_catalog, "SKILLE", skille)
    return plik


def _swiezy(harness: ToolHarness, usluga: AtrapaUslugi) -> ToolContext:
    harness.settings = harness.settings.model_copy(update={"environments_socket": usluga.sciezka})
    return harness.context()


@pytest.mark.usefixtures("wykaz_maszyn")
def test_instrukcje_serwera_wymieniaja_wszystkie_maszyny() -> None:
    tekst = program_catalog.maszyny_dla_instrukcji()
    assert "Maszyny (2):" in tekst
    assert "- linux — Debian 13, 2 maszyny: Debian 13 bez grafiki, z sudo." in tekst
    assert "operacją instrukcja" in tekst


@pytest.mark.usefixtures("wykaz_maszyn")
def test_start_bez_instrukcji_maszyny_odrzucony(harness: ToolHarness, usluga: AtrapaUslugi) -> None:
    ctx = _swiezy(harness, usluga)
    with pytest.raises(ToolError, match="operacja='instrukcja', strefa='linux'"):
        _wywolaj(ctx, operacja="start", strefa="linux")
    assert not usluga.zadania
    _wywolaj(ctx, operacja="stan", strefa="linux")
    assert [z["op"] for z in usluga.zadania] == ["stan"]


@pytest.mark.usefixtures("wykaz_maszyn")
def test_po_instrukcji_start_przechodzi_tylko_dla_tej_strefy(
    harness: ToolHarness, usluga: AtrapaUslugi
) -> None:
    ctx = _swiezy(harness, usluga)
    wynik = _wywolaj(ctx, operacja="instrukcja", strefa="linux")
    assert wynik.data["instrukcja"] == "maszyna-linux" and "start, pobierz" in wynik.data["tresc"]
    _wywolaj(ctx, operacja="start", strefa="linux")
    assert usluga.zadania[-1]["op"] == "start"
    with pytest.raises(ToolError, match="strefa='windows'"):
        _wywolaj(ctx, operacja="start", strefa="windows")


@pytest.mark.usefixtures("wykaz_maszyn")
def test_instrukcja_programu_maszyny_zalicza_maszyne(harness: ToolHarness, usluga: AtrapaUslugi) -> None:
    ctx = _swiezy(harness, usluga)
    instrukcja = registry.get("program_instrukcja")
    instrukcja.handler(ctx, instrukcja.parse({"nazwa": "maszyna-linux"}))
    _wywolaj(ctx, operacja="start", strefa="linux")
    assert usluga.zadania[-1]["op"] == "start"


@pytest.mark.usefixtures("wykaz_maszyn")
def test_wykaz_maszyny_bez_notatek_administratora(harness: ToolHarness, usluga: AtrapaUslugi) -> None:
    wynik = _wywolaj(_swiezy(harness, usluga), operacja="wykaz", strefa="linux")
    assert "| Go | **brak** |" in wynik.data["programy_w_systemie"]
    assert "Notatka administratora" not in wynik.data["programy_w_systemie"]
    assert wynik.data["limity"]["sesja_produkcja"] == "2 h, bezczynność 15 min"
    assert "admin" not in json.dumps(wynik.data["limity"])
    assert "NOPASSWD" in wynik.data["uprawnienia"]
    assert not usluga.zadania


def test_brak_wykazu_maszyn(
    harness: ToolHarness, usluga: AtrapaUslugi, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(program_catalog, "MASZYNY", tmp_path / "nie-ma.json")
    assert program_catalog.maszyny_dla_instrukcji() == ""
    with pytest.raises(ToolError, match="Nie ma instrukcji maszyny"):
        _wywolaj(_swiezy(harness, usluga), operacja="instrukcja", strefa="linux")


@pytest.mark.skipif(not program_catalog.MASZYNY.is_file(), reason="wykaz maszyn tylko na serwerze")
def test_wykaz_maszyn_serwera() -> None:
    tekst = program_catalog.wiedza_dla_instrukcji()
    for strefa in ("windows", "android", "linux"):
        assert f"- {strefa} — " in tekst
    assert len(tekst) * 2 < runner.LIMIT_OPISOW_MCP
