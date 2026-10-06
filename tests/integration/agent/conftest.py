"""Wspólne fikstury testów modułu agent."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

from support.harness import ToolHarness

@pytest.fixture
def harness(tmp_path: Path) -> ToolHarness:
    """Środowisko wykonywania narzędzi."""
    return ToolHarness(tmp_path)


def pytest_configure(config: pytest.Config) -> None:
    os.environ.setdefault("NEXUS_DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    # Blokada ciężkich modeli stoi domyślnie w /dev/shm, wspólna z procesami roboczymi
    # serwera — test nie może czekać w kolejce za prawdziwym zleceniem produkcji.
    os.environ.setdefault(
        "NEXUS_BLOKADA_MODELI", str(Path(tempfile.gettempdir()) / f"nexus-test-modele-{os.getpid()}.lock")
    )
    # Domyślny occ to prawdziwy skrypt Nextcloud serwera — test nie może zakładać ani
    # usuwać kont w produkcyjnej chmurze. Testy podają własną atrapę occ wprost.
    os.environ["NEXUS_CHMURA_OCC"] = "/nie-istnieje/occ.sh"


# Ustawienia produkcyjne (np. z .env serwera), które zmieniają zachowanie aplikacji
# w testach: domena ciasteczka, adresy publiczne, klucze usług zewnętrznych, katalog
# dzienników (bez niego dzienniki idą za `data_dir` testu, czyli do katalogu tymczasowego).
PRODUCTION_ONLY_SETTINGS = (
    "NEXUS_COOKIE_DOMAIN",
    "NEXUS_PUBLIC_URL",
    "NEXUS_CHMURA_PUBLIC_URL",
    "NEXUS_COOKIE_SECURE",
    "NEXUS_VOICE_GOOGLE_KEY_FILE",
    "NEXUS_LOGS_DIR",
    # Katalogi danych z .env serwera skierowałyby pliki testów do danych kont klientów.
    "NEXUS_USERS_DIR",
    "NEXUS_WORK_ROOT",
    "NEXUS_CACHE_DIR",
    "NEXUS_POBIERANIE_DIR",
    # /pobierz z klientów wersji (Z53) — test przełącznika włącza go sam.
    "NEXUS_POBIERANIE_Z_WYDANIA",
)


# Testy narzędzi, które sprawdzają zachowanie **po** kontroli piaskownicy (bubblewrap).
# Na runnerze CI (bez bwrap i bez /danaco/programy) narzędzie odmawia wcześniej — „piaskownica
# nie działa na tym serwerze” — i test nie ma czego sprawdzić. Na serwerze biegną w bramce wydań.
WYMAGAJA_PIASKOWNICY = frozenset(
    {
        "tests/test_programy.py::test_cudza_albo_nieistniejaca_strona_to_blad",
        "tests/test_programy.py::test_nieznany_projekt_to_blad",
    }
)


# Pliki, których testy dzielą zasoby systemu (zakresy systemd terminala konta, gniazda przeglądarki):
# przy `--dist loadgroup` każdy z nich idzie w całości do jednego procesu, reszta testów dzieli się
# pojedynczo między wszystkie procesy.
WSPOLNE_ZASOBY = frozenset(
    {
        "test_terminal_ws.py",
        "test_kod_terminal.py",
        "test_przegladarka_agenta.py",
        "test_przegladarka_na_zywo.py",
        "test_przegladarka_na_zywo_gosc.py",
    }
)


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    for item in items:
        if item.path.name in WSPOLNE_ZASOBY:
            item.add_marker(pytest.mark.xdist_group(item.path.stem))
    if not any(item.nodeid in WYMAGAJA_PIASKOWNICY for item in items):
        return
    from nexus_agent.sandbox import bwrap

    if bwrap.dostepna():
        return
    pomin = pytest.mark.skip(reason="Piaskownica (bwrap) niedostępna — test biegnie w bramce wydań")
    for item in items:
        if item.nodeid in WYMAGAJA_PIASKOWNICY:
            item.add_marker(pomin)


@pytest.fixture(autouse=True)
def _isolated_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """Testy nie zależą od ustawień produkcyjnych obecnych w środowisku."""
    for name in PRODUCTION_ONLY_SETTINGS:
        monkeypatch.delenv(name, raising=False)
