"""Przeglądarka agenta i zestaw stron: narzędzia, granice adresów, sterownik.

Agent miał dotąd odczyt strony po HTTP i jednorazowy zrzut — wszystko za kliknięciem albo
formularzem było dla niego zamknięte. Testy pilnują, że narzędzia są zarejestrowane, że
adresy sieci wewnętrznej nie przechodzą i że sterownik naprawdę otwiera stronę oraz klika
(ten ostatni tylko tam, gdzie jest Chromium i wyjście do sieci).
"""

from __future__ import annotations

import os
import uuid
from pathlib import Path

import pytest

from nexus_agent.tools import registry
from nexus_agent.tools.base import ToolResult
from nexus_agent.tools.web_kit import KIT
from nexus_agent.tools.browser import CEL_PLANOW, KOMUNIKAT_GOSC
from nexus_agent.creative.browser import NODE, STEROWNIK, Przegladarka

NARZEDZIA_PRZEGLADARKI = ("browser_open", "browser_click", "browser_type", "browser_scroll", "browser_back")


def test_narzedzia_przegladarki_sa_w_rejestrze() -> None:
    nazwy = set(registry.names())
    assert set(NARZEDZIA_PRZEGLADARKI) <= nazwy


def test_narzedzia_zestawu_stron_sa_w_rejestrze() -> None:
    nazwy = set(registry.names())
    assert "site_kit_catalog" in nazwy
    # Generator stron zniknął 28.09.2026: agent sam wybiera szablon i układa stronę.
    assert not {"site_from_kit", "site_from_template"} & nazwy


def test_opis_przegladarki_mowi_kiedy_jej_uzyc() -> None:
    """Opis narzędzia jest jedyną instrukcją, jaką model widzi przy wyborze."""
    opis = registry.get("browser_open").description
    assert "browser_click" in opis
    assert "web_fetch_page" in opis, "model musi wiedzieć, kiedy wystarczy zwykły odczyt"


@pytest.mark.parametrize(
    "adres",
    ["http://127.0.0.1:8930/", "http://localhost/", "http://192.168.0.5/", "file:///etc/passwd"],
)
def test_adresy_sieci_wewnetrznej_nie_przechodza(adres: str) -> None:
    from nexus_agent.research.web import check_url

    with pytest.raises(Exception):  # noqa: B017 - rodzaj wyjątku zależy od powodu odrzucenia
        check_url(adres)


def test_sterownik_jest_na_swoim_miejscu() -> None:
    assert STEROWNIK.is_file()


def test_przegladarka_bez_okna_nie_dziedziczy_ekranu(monkeypatch: pytest.MonkeyPatch) -> None:
    """Zawieszony wspólny ekran (Xvfb) nie może zatrzymać przeglądarki, która okna nie potrzebuje."""
    from nexus_agent.creative.browser import ZMIENNE_EKRANU, Przegladarka

    monkeypatch.setenv("DISPLAY", ":99")
    monkeypatch.setenv("XAUTHORITY", "/nie/ma/xauth")
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    srodowisko = Przegladarka()._srodowisko()
    assert not ZMIENNE_EKRANU & set(srodowisko)
    assert srodowisko["PLAYWRIGHT_BROWSERS_PATH"]


@pytest.mark.skipif(
    not Path(NODE).exists() or os.environ.get("NEXUS_BEZ_SIECI") == "1",
    reason="brak Node albo test bez sieci",
)
def test_sterownik_otwiera_strone_i_klika(monkeypatch: pytest.MonkeyPatch) -> None:
    # Własne okno z własnym kontem: gniazdo sesji konta administratora jest wspólne dla wszystkich
    # procesów tego użytkownika (inne pliki testów, praca agenta), więc pod równoległym
    # uruchomieniem „na koncie działa już przeglądarka” kończyło test. Luźniejsze limity czasu
    # sterownika – start Chromium i ładowanie strony pod obciążeniem trwają dłużej niż 20 s.
    monkeypatch.setenv("NEXUS_CZAS_AKCJI_MS", "60000")
    okno = Przegladarka(uuid.uuid4())
    try:
        stan = okno.polecenie({"akcja": "otworz", "adres": "https://example.com"})
        assert stan["tytul"]
        assert stan["elementy"], "strona bez wykazu elementów jest dla modelu nieklikalna"
        nazwa = stan["elementy"][0]["nazwa"]
        po_kliknieciu = okno.polecenie({"akcja": "klik", "co": nazwa})
        assert po_kliknieciu["adres"] != stan["adres"]
        assert okno.polecenie({"akcja": "wstecz"})["adres"].startswith("https://example.com")
    finally:
        okno.zamknij()


@pytest.mark.skipif(not KIT.is_dir(), reason="Web Kit nie jest zainstalowany")
def test_katalog_zestawu_stron_ma_presety_i_motywy() -> None:
    from nexus_agent.tools.web_kit import _lista_katalogow, _presety

    assert len(_presety()) >= 5
    assert len(_lista_katalogow(KIT / "themes")) >= 5


class _SterownikPodstawiony:
    """Zastępuje okno Chromium: zlicza polecenia i zwraca stały stan strony."""

    def __init__(self) -> None:
        self.polecenia: list[dict] = []

    def polecenie(self, dane: dict) -> dict:
        self.polecenia.append(dane)
        return {"adres": "https://example.com/", "tytul": "Przykład", "tekst": "treść", "elementy": []}


@pytest.fixture
def sterownik(monkeypatch: pytest.MonkeyPatch) -> _SterownikPodstawiony:
    okno = _SterownikPodstawiony()
    monkeypatch.setattr("nexus_agent.tools.browser.przegladarka", lambda: okno)
    return okno


def _wywolania() -> list[tuple[str, dict]]:
    return [
        ("browser_open", {"adres": "https://example.com"}),
        ("browser_click", {"co": "Cennik"}),
        ("browser_type", {"pole": "Szukaj", "tekst": "abc"}),
        ("browser_scroll", {"ile": 400}),
        ("browser_back", {}),
    ]


@pytest.mark.parametrize("nazwa", NARZEDZIA_PRZEGLADARKI)
def test_gosc_dostaje_odmowe_bez_uruchamiania_przegladarki(
    harness, sterownik: _SterownikPodstawiony, nazwa: str
) -> None:
    ctx = harness.context()
    ctx.gosc = True
    argumenty = dict(_wywolania())[nazwa]
    narzedzie = registry.get(nazwa)
    wynik: ToolResult = narzedzie.handler(ctx, narzedzie.parse(argumenty))
    assert wynik.data == {"kod": "gosc", "blad": KOMUNIKAT_GOSC, "plany": CEL_PLANOW}
    assert wynik.summary == KOMUNIKAT_GOSC
    assert sterownik.polecenia == [], "gość nie może uruchomić sterownika ani Chromium"


def test_komunikat_gosca_wzywa_do_planow_i_nie_zdradza_dostawcy() -> None:
    assert "planach z subskrypcją" in KOMUNIKAT_GOSC
    assert "„Twój plan”" in KOMUNIKAT_GOSC
    assert CEL_PLANOW == "/m/plan"
    male = KOMUNIKAT_GOSC.lower()
    assert not {"claude", "anthropic", "chromium"} & set(male.replace("–", " ").split())


@pytest.mark.parametrize("nazwa", NARZEDZIA_PRZEGLADARKI)
def test_uzytkownik_z_planem_dziala_jak_dotad(harness, sterownik: _SterownikPodstawiony, nazwa: str) -> None:
    ctx = harness.context()
    assert ctx.gosc is False
    argumenty = dict(_wywolania())[nazwa]
    narzedzie = registry.get(nazwa)
    wynik = narzedzie.handler(ctx, narzedzie.parse(argumenty))
    assert len(sterownik.polecenia) == 1
    assert wynik.data["adres"] == "https://example.com/"
    assert "kod" not in wynik.data


def test_podpowiedz_dla_goscia_nie_obiecuje_okna_przegladarki() -> None:
    from nexus_agent.engine.prompt import system_prompt

    zwykla = system_prompt(True, True, 3)
    gosc = system_prompt(True, True, 3, gosc=True)
    assert "Masz otwarte okno przeglądarki" in zwykla
    assert "Masz otwarte okno przeglądarki" not in gosc
    assert "planach z subskrypcją" in gosc
    assert "„Twój plan”" in gosc
    assert "WebFetch" in gosc
    bez_sieci = system_prompt(True, False, 3, gosc=True)
    assert "WebFetch" not in bez_sieci and "web_fetch_page" in bez_sieci
    assert "{odczyt}" not in gosc + bez_sieci


def test_runner_przekazuje_flage_goscia_do_serwera_mcp(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from nexus_agent.engine.runner import RunOptions, build_command, mcp_config, srodowisko_mcp
    from nexus_agent.config import Settings

    ids = (uuid.uuid4(), uuid.uuid4(), uuid.uuid4())
    monkeypatch.delenv("NEXUS_KONTO_PROBNE", raising=False)
    zwykle = next(iter(mcp_config(*ids)["mcpServers"].values()))["env"]
    gosc = next(iter(mcp_config(*ids, gosc=True)["mcpServers"].values()))["env"]
    assert "NEXUS_KONTO_PROBNE" not in zwykle
    assert gosc["NEXUS_KONTO_PROBNE"] == "1"
    assert srodowisko_mcp(*ids, gosc=True)["NEXUS_KONTO_PROBNE"] == "1"
    # Wartość odziedziczona z procesu serwera nie może udawać gościa ani go ukrywać.
    monkeypatch.setenv("NEXUS_KONTO_PROBNE", "1")
    assert "NEXUS_KONTO_PROBNE" not in srodowisko_mcp(*ids)
    # Podpowiedź systemowa w poleceniu CLI też zależy od gościa.
    polecenie = build_command(Settings(), tmp_path / "mcp.json", "abc", False, options=RunOptions(gosc=True))
    instrukcja = Path(polecenie[polecenie.index("--system-prompt-file") + 1]).read_text(encoding="utf-8")
    assert "Masz otwarte okno przeglądarki" not in instrukcja


@pytest.mark.parametrize(("wartosc", "oczekiwane"), [("1", True), ("", False), ("0", False)])
def test_serwer_mcp_wypelnia_kontekst_narzedzia_flaga_goscia(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, wartosc: str, oczekiwane: bool
) -> None:
    import asyncio

    from nexus_agent.tools import server

    monkeypatch.setenv("NEXUS_RUN_ID", str(uuid.uuid4()))
    monkeypatch.setenv("NEXUS_OWNER_ID", str(uuid.uuid4()))
    monkeypatch.setenv("NEXUS_KONTO_PROBNE", wartosc)
    monkeypatch.setenv("NEXUS_WORK_DIR", str(tmp_path / "praca"))
    monkeypatch.delenv("NEXUS_CONVERSATION_ID", raising=False)
    server.get_settings.cache_clear()
    try:
        serwer = server.ToolServer()
        petla = asyncio.new_event_loop()
        try:
            assert serwer._context(petla, "browser_open").gosc is oczekiwane
        finally:
            petla.close()
    finally:
        server.get_settings.cache_clear()
