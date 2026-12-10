# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_agent_browser.py
# Responsibility:   Implements test_agent_browser.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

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
from nexus_agent.creative.browser import DRIVER, NODE, Browser
from nexus_agent.tools import registry
from nexus_agent.tools.base import ToolResult
from nexus_agent.tools.browser import GUEST_MESSAGE, PLAN_TARGET
from nexus_agent.tools.web_kit import KIT

BROWSER_TOOLS = ("browser_open", "browser_click", "browser_type", "browser_scroll", "browser_back")


def test_browser_tools_are_in_registry() -> None:
    names = set(registry.names())
    assert set(BROWSER_TOOLS) <= names


def test_site_kit_tools_are_in_registry() -> None:
    names = set(registry.names())
    assert "site_kit_catalog" in names
    # Generator stron zniknął 28.09.2026: agent sam wybiera szablon i układa stronę.
    assert not {"site_from_kit", "site_from_template"} & names


def test_browser_description_says_when_to_use_it() -> None:
    """Opis narzędzia jest jedyną instrukcją, jaką model widzi przy wyborze."""
    description = registry.get("browser_open").description
    assert "browser_click" in description
    assert "web_fetch_page" in description, "model musi wiedzieć, kiedy wystarczy zwykły odczyt"


@pytest.mark.parametrize(
    "address",
    ["http://127.0.0.1:8930/", "http://localhost/", "http://192.168.0.5/", "file:///etc/passwd"],
)
def test_internal_network_addresses_are_refused(address: str) -> None:
    from nexus_agent.research.web_safety import check_url

    with pytest.raises(Exception):  # noqa: B017 - rodzaj wyjątku zależy od powodu odrzucenia
        check_url(address)


def test_driver_is_in_place() -> None:
    assert DRIVER.is_file()


def test_windowless_browser_does_not_inherit_display(monkeypatch: pytest.MonkeyPatch) -> None:
    """Zawieszony wspólny ekran (Xvfb) nie może zatrzymać przeglądarki, która okna
    nie potrzebuje."""
    from nexus_agent.creative.browser import SCREEN_VARIABLES, Browser

    monkeypatch.setenv("DISPLAY", ":99")
    monkeypatch.setenv("XAUTHORITY", "/nie/ma/xauth")
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    # Serwer narzędzi zawsze ma konto przebiegu; bez niego przeglądarka odmawia pracy.
    monkeypatch.setenv("DANACO_NEXUS_2_OWNER_ID", str(uuid.uuid4()))
    srodowisko = Browser()._environment()
    assert not SCREEN_VARIABLES & set(srodowisko)
    assert srodowisko["PLAYWRIGHT_BROWSERS_PATH"]


@pytest.mark.skipif(
    not Path(NODE).exists() or os.environ.get("DANACO_NEXUS_2_NO_NETWORK") == "1",
    reason="brak Node albo test bez sieci",
)
def test_driver_opens_page_and_clicks(monkeypatch: pytest.MonkeyPatch) -> None:
    # Własne okno z własnym kontem: gniazdo sesji konta administratora jest wspólne dla wszystkich
    # procesów tego użytkownika (inne pliki testów, praca agenta), więc pod równoległym
    # uruchomieniem „na koncie działa już przeglądarka” kończyło test. Luźniejsze limity czasu
    # sterownika – start Chromium i ładowanie strony pod obciążeniem trwają dłużej niż 20 s.
    monkeypatch.setenv("DANACO_NEXUS_2_ACTION_TIMEOUT_MS", "60000")
    window = Browser(uuid.uuid4())
    try:
        state = window.command({"action": "open", "address": "https://example.com"})
        assert state["title"]
        assert state["elements"], "strona bez wykazu elementów jest dla modelu nieklikalna"
        name = state["elements"][0]["name"]
        after_click = window.command({"action": "click", "target": name})
        assert after_click["address"] != state["address"]
        assert window.command({"action": "back"})["address"].startswith("https://example.com")
    finally:
        window.close()


@pytest.mark.skipif(not KIT.is_dir(), reason="Web Kit nie jest zainstalowany")
def test_site_kit_catalog_has_presets_and_themes() -> None:
    from nexus_agent.tools.web_kit import _directory_list, _presets

    assert len(_presets()) >= 5
    assert len(_directory_list(KIT / "themes")) >= 5


class _SubstitutedDriver:
    """Zastępuje okno Chromium: zlicza polecenia i zwraca stały stan strony."""

    def __init__(self) -> None:
        self.commands: list[dict] = []

    def command(self, data: dict) -> dict:
        self.commands.append(data)
        return {
            "address": "https://example.com/",
            "title": "Przykład",
            "text": "treść",
            "elements": [],
        }


@pytest.fixture
def driver(monkeypatch: pytest.MonkeyPatch) -> _SubstitutedDriver:
    window = _SubstitutedDriver()
    monkeypatch.setattr("nexus_agent.tools.browser.browser", lambda: window)
    return window


def _call() -> list[tuple[str, dict]]:
    return [
        ("browser_open", {"address": "https://example.com"}),
        ("browser_click", {"target": "Cennik"}),
        ("browser_type", {"field": "Szukaj", "text": "abc"}),
        ("browser_scroll", {"amount": 400}),
        ("browser_back", {}),
    ]


@pytest.mark.parametrize("name", BROWSER_TOOLS)
def test_guest_is_denied_without_starting_browser(
    harness, driver: _SubstitutedDriver, name: str
) -> None:
    ctx = harness.context()
    ctx.guest = True
    arguments = dict(_call())[name]
    tool = registry.get(name)
    result: ToolResult = tool.handler(ctx, tool.parse(arguments))
    assert result.data == {"kod": "gosc", "blad": GUEST_MESSAGE, "plany": PLAN_TARGET}
    assert result.summary == GUEST_MESSAGE
    assert driver.commands == [], "gość nie może uruchomić sterownika ani Chromium"


def test_guest_message_points_to_plans_and_hides_provider() -> None:
    assert "planach z subskrypcją" in GUEST_MESSAGE
    assert "„Twój plan”" in GUEST_MESSAGE
    assert PLAN_TARGET == "/m/plan"
    small = GUEST_MESSAGE.lower()
    assert not {"claude", "anthropic", "chromium"} & set(small.replace("–", " ").split())


@pytest.mark.parametrize("name", BROWSER_TOOLS)
def test_user_with_plan_works_as_before(harness, driver: _SubstitutedDriver, name: str) -> None:
    ctx = harness.context()
    assert ctx.guest is False
    arguments = dict(_call())[name]
    tool = registry.get(name)
    result = tool.handler(ctx, tool.parse(arguments))
    assert len(driver.commands) == 1
    assert result.data["address"] == "https://example.com/"
    assert "kod" not in result.data


def test_guest_hint_does_not_promise_browser_window() -> None:
    from nexus_agent.engine.prompt import system_prompt

    plain = system_prompt(True, True, 3)
    guest = system_prompt(True, True, 3, guest=True)
    assert "Masz otwarte okno przeglądarki" in plain
    assert "Masz otwarte okno przeglądarki" not in guest
    assert "planach z subskrypcją" in guest
    assert "„Twój plan”" in guest
    assert "WebFetch" in guest
    without_network = system_prompt(True, False, 3, guest=True)
    assert "WebFetch" not in without_network and "web_fetch_page" in without_network
    assert "{odczyt}" not in guest + without_network


def test_runner_passes_guest_flag_to_mcp_server(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from nexus_agent.config import Settings
    from nexus_agent.engine.cli_command import build_command
    from nexus_agent.engine.run_errors import RunOptions
    from nexus_agent.engine.run_files import mcp_config, mcp_environment

    ids = (uuid.uuid4(), uuid.uuid4(), uuid.uuid4())
    monkeypatch.delenv("DANACO_NEXUS_2_TRIAL_ACCOUNT", raising=False)
    usually = next(iter(mcp_config(*ids)["mcpServers"].values()))["env"]
    guest = next(iter(mcp_config(*ids, guest=True)["mcpServers"].values()))["env"]
    assert "DANACO_NEXUS_2_TRIAL_ACCOUNT" not in usually
    assert guest["DANACO_NEXUS_2_TRIAL_ACCOUNT"] == "1"
    assert mcp_environment(*ids, guest=True)["DANACO_NEXUS_2_TRIAL_ACCOUNT"] == "1"
    # Wartość odziedziczona z procesu serwera nie może udawać gościa ani go ukrywać.
    monkeypatch.setenv("DANACO_NEXUS_2_TRIAL_ACCOUNT", "1")
    assert "DANACO_NEXUS_2_TRIAL_ACCOUNT" not in mcp_environment(*ids)
    # Podpowiedź systemowa w poleceniu CLI też zależy od gościa.
    command = build_command(
        Settings(), tmp_path / "mcp.json", "abc", False, options=RunOptions(guest=True)
    )
    instructions = Path(command[command.index("--system-prompt-file") + 1]).read_text(
        encoding="utf-8"
    )
    assert "Masz otwarte okno przeglądarki" not in instructions


@pytest.mark.parametrize(("value", "expected"), [("1", True), ("", False), ("0", False)])
def test_mcp_server_fills_tool_context_with_guest_flag(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, value: str, expected: bool
) -> None:
    import asyncio

    from nexus_agent.tools import server

    monkeypatch.setenv("DANACO_NEXUS_2_RUN_ID", str(uuid.uuid4()))
    monkeypatch.setenv("DANACO_NEXUS_2_OWNER_ID", str(uuid.uuid4()))
    monkeypatch.setenv("DANACO_NEXUS_2_TRIAL_ACCOUNT", value)
    monkeypatch.setenv("DANACO_NEXUS_2_WORK_DIR", str(tmp_path / "praca"))
    monkeypatch.delenv("DANACO_NEXUS_2_CONVERSATION_ID", raising=False)
    server.get_settings.cache_clear()
    try:
        tool_server = server.ToolServer()
        loop = asyncio.new_event_loop()
        try:
            assert tool_server._context(loop, "browser_open").guest is expected
        finally:
            loop.close()
    finally:
        server.get_settings.cache_clear()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
