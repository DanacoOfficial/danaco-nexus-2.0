# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wspólne fikstury testów modułu agent."""

from __future__ import annotations

import os
import shutil
import stat
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from support.harness import ToolHarness



@pytest.fixture
def harness(tmp_path: Path) -> ToolHarness:
    """Fixture zwraca środowisko wykonywania narzędzi."""
    from support.harness import ToolHarness

    return ToolHarness(tmp_path)


TEST_TMP_VARIABLE = "DANACO_NEXUS_2_TEST_TMP"
_OWNED_TMP: list[str] = []


def _force_remove(function, path, _info) -> None:
    """Usuwa także katalogi z odebranymi prawami zapisu (utwardzone wersje wydań w testach)."""
    parent = os.path.dirname(path)
    os.chmod(parent, os.stat(parent).st_mode | stat.S_IWUSR | stat.S_IXUSR)
    if os.path.isdir(path) and not os.path.islink(path):
        os.chmod(path, os.stat(path).st_mode | stat.S_IRWXU)
    function(path)


def _private_tmp() -> None:
    """Cały przebieg pracuje w jednym katalogu tymczasowym, usuwanym na końcu (TMPDIR po przebiegu
    bez zmian)."""
    base = os.environ.get(TEST_TMP_VARIABLE)
    if not base:
        base = tempfile.mkdtemp(prefix="a.")
        os.environ[TEST_TMP_VARIABLE] = base
        _OWNED_TMP.append(base)
    os.environ["TMPDIR"] = base
    tempfile.tempdir = base


def pytest_unconfigure(config: pytest.Config) -> None:
    for base in _OWNED_TMP:
        for current, directories, _files in os.walk(base):
            for directory in directories:
                full = os.path.join(current, directory)
                if not os.path.islink(full):
                    os.chmod(full, os.stat(full).st_mode | stat.S_IRWXU)
        shutil.rmtree(base, onerror=_force_remove)
    _OWNED_TMP.clear()
    os.environ.pop(TEST_TMP_VARIABLE, None)


_private_tmp()


def pytest_configure(config: pytest.Config) -> None:
    if config.option.basetemp is None and not hasattr(config, "workerinput"):
        config.option.basetemp = Path(os.environ[TEST_TMP_VARIABLE]) / "t"
    os.environ.setdefault("DANACO_NEXUS_2_DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    # Testy, które nie podają katalogu danych, nie zapisują nic w drzewie repozytorium.
    os.environ.setdefault(
        "DANACO_NEXUS_2_DATA_DIR", str(Path(tempfile.gettempdir()) / f"nexus-agent-test-{os.getpid()}")
    )
    # Blokada ciężkich modeli stoi domyślnie w /dev/shm, wspólna z procesami roboczymi
    # serwera — test nie może czekać w kolejce za prawdziwym zleceniem produkcji.
    os.environ.setdefault(
        "DANACO_NEXUS_2_MODEL_LOCK",
        str(Path(tempfile.gettempdir()) / f"nexus-test-model-{os.getpid()}.lock"),
    )
    # Domyślny occ to prawdziwy skrypt Nextcloud serwera — test nie może zakładać ani
    # usuwać kont w produkcyjnej chmurze. Testy podają własną atrapę occ wprost.
    os.environ["DANACO_NEXUS_2_CLOUD_OCC"] = "/does-not-exist/occ.sh"


# Ustawienia produkcyjne (na przykład z .env serwera), które zmieniają zachowanie aplikacji
# w testach: domena ciasteczka, adresy publiczne, klucze usług zewnętrznych, katalog
# dzienników (bez niego dzienniki idą za `data_dir` testu, czyli do katalogu tymczasowego).
PRODUCTION_ONLY_SETTINGS = (
    "DANACO_NEXUS_2_COOKIE_DOMAIN",
    "DANACO_NEXUS_2_PUBLIC_URL",
    "DANACO_NEXUS_2_CLOUD_PUBLIC_URL",
    "DANACO_NEXUS_2_COOKIE_SECURE",
    "DANACO_NEXUS_2_VOICE_GOOGLE_KEY_FILE",
    "DANACO_NEXUS_2_LOGS_DIR",
    # Katalogi danych z .env serwera skierowałyby pliki testów do danych kont klientów.
    "DANACO_NEXUS_2_USERS_DIR",
    "DANACO_NEXUS_2_WORK_ROOT",
    "DANACO_NEXUS_2_CACHE_DIR",
    "DANACO_NEXUS_2_DOWNLOADS_DIR",
    # Polecenie /pobierz z klientów wersji — test przełącznika włącza go sam.
    "DANACO_NEXUS_2_DOWNLOADS_FROM_RELEASE",
)


# Testy narzędzi, które sprawdzają zachowanie **po** kontroli piaskownicy (bubblewrap).
# Na runnerze CI (bez bwrap i bez /danaco-nexus/danaco-programs) narzędzie odmawia wcześniej —
# „piaskownica
# nie działa na tym serwerze” — i test nie ma czego sprawdzić. Na serwerze biegną w bramce wydań.
REQUIRE_SANDBOX = frozenset(
    {
        "tests/integration/agent/test_programs.py::test_foreign_or_nonexistent_page_is_error",
        "tests/integration/agent/test_programs.py::test_unknown_project_is_error",
    }
)


# Pliki, których testy dzielą zasoby systemu (zakresy systemd terminala konta, gniazda
# przeglądarki):
# przy `--dist loadgroup` każdy z nich idzie w całości do jednego procesu, reszta testów dzieli się
# pojedynczo między wszystkie procesy.
SHARED_RESOURCES = frozenset({"test_agent_browser.py"})


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    for item in items:
        if item.path.name in SHARED_RESOURCES:
            item.add_marker(pytest.mark.xdist_group(item.path.stem))
    if not any(item.nodeid in REQUIRE_SANDBOX for item in items):
        return
    from nexus_agent.sandbox import bwrap_runtime

    if bwrap_runtime.available():
        return
    skip = pytest.mark.skip(reason="Piaskownica (bwrap) niedostępna — test biegnie w bramce wydań")
    for item in items:
        if item.nodeid in REQUIRE_SANDBOX:
            item.add_marker(skip)


@pytest.fixture(autouse=True)
def _isolated_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """Testy nie zależą od ustawień produkcyjnych obecnych w środowisku."""
    for name in PRODUCTION_ONLY_SETTINGS:
        monkeypatch.delenv(name, raising=False)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
