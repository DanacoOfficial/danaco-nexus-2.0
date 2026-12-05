# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_environment_tool.py
# Responsibility:   Implements test_environment_tool.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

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
from nexus_agent.engine import cli_constants, run_files
from nexus_agent.engine.code_workspaces import PROJECT_DIRECTORY_VARIABLE
from nexus_agent.programs import catalog as program_catalog
from nexus_agent.programs import machine_catalog
from nexus_agent.tools import environment_input, registry
from nexus_agent.tools.base import ToolContext, ToolError
from PIL import Image

from support.harness import ToolHarness


def _tar(files: dict[str, bytes], symlink: str = "") -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        if symlink:
            info = tarfile.TarInfo(symlink)
            info.type = tarfile.SYMTYPE
            info.linkname = "/etc/passwd"
            tar.addfile(info)
    return buffer.getvalue()


def _png() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (1280, 800), (30, 90, 200)).save(buffer, format="PNG")
    return buffer.getvalue()


class ServicesStub:
    """Gniazdo uniksowe z protokołem usługi: zapisuje żądania, odpowiada według ``odpowiedzi``."""

    def __init__(self) -> None:
        self.directory = Path(tempfile.mkdtemp(prefix="srod-"))
        self.path = str(self.directory / "api.sock")
        self.tasks: list[dict[str, Any]] = []
        self.data: list[bytes] = []
        self.response: dict[str, Any] = {}
        self.server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.server.bind(self.path)
        self.server.listen(8)
        self.watek = threading.Thread(target=self._loop, daemon=True)
        self.watek.start()

    def _loop(self) -> None:
        while True:
            try:
                connection, _ = self.server.accept()
            except OSError:
                return
            with connection:
                file = connection.makefile("rb")
                header = json.loads(file.readline())
                self.tasks.append(header)
                size = int(header.get("rozmiar", 0))
                if size:
                    self.data.append(file.read(size))
                response = self.response.get(header["op"], {"ok": True, "wynik": {}})
                for ramka in response.get("ramki", []):
                    connection.sendall((json.dumps(ramka) + "\n").encode())
                if "dane" in response:
                    connection.sendall(
                        (
                            json.dumps({"typ": "dane", "rozmiar": len(response["dane"])}) + "\n"
                        ).encode()
                    )
                    connection.sendall(response["dane"])
                end = {"typ": "koniec", "ok": response.get("ok", True)}
                end["wynik" if end["ok"] else "blad"] = response.get("wynik", response.get("blad"))
                connection.sendall((json.dumps(end) + "\n").encode())

    def close(self) -> None:
        self.server.close()


@pytest.fixture
def service() -> ServicesStub:
    stub = ServicesStub()
    yield stub
    stub.close()


@pytest.fixture
def context(
    harness: ToolHarness, service: ServicesStub, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> ToolContext:
    harness.settings = harness.settings.model_copy(update={"environments_socket": service.path})
    project = tmp_path / "projekt"
    project.mkdir()
    monkeypatch.setenv(PROJECT_DIRECTORY_VARIABLE, str(project))
    monkeypatch.setenv("DANACO_NEXUS_2_CONVERSATION_ID", "11111111-2222-3333-4444-555555555555")
    ctx = harness.context()
    # Instrukcje maszyn pobrane — testy operacji sprawdzają protokół, obowiązek instrukcji ma własne
    # testy.
    for zone in ("windows", "android", "linux"):
        environment_input.mark_known(ctx.run_id, zone)
    return ctx


def _call(context: ToolContext, **arguments: Any):
    tool = registry.get("srodowisko")
    return tool.handler(context, tool.parse(arguments))


def test_tool_visible_to_agent_and_says_windows_exists() -> None:
    assert registry.for_agent("srodowisko")
    description = registry.get("srodowisko").definition()["description"]
    assert "nigdy nie mów, że brak" in description and "Windows" in description


def test_upload_packs_project_without_symlinks_dependencies_and_results(
    context: ToolContext, service: ServicesStub
) -> None:
    project = Path(os.environ[PROJECT_DIRECTORY_VARIABLE])
    (project / "src").mkdir()
    (project / "src" / "Program.cs").write_text("Console.WriteLine(1);")
    (project / "Witaj.csproj").write_text("<Project/>")
    (project / "node_modules" / "x").mkdir(parents=True)
    (project / "node_modules" / "x" / "a.js").write_text("1")
    (project / ".git").mkdir()
    (project / ".git" / "HEAD").write_text("ref")
    (project / "wyniki-windows").mkdir()
    (project / "wyniki-windows" / "stary.exe").write_bytes(b"MZ")
    (project / "haslo").symlink_to("/etc/passwd")
    service.response["przeslij"] = {"ok": True, "wynik": {"plikow": 2}}
    _call(context, operation="przeslij")
    header = service.tasks[-1]
    assert header["op"] == "przeslij" and header["strefa"] == "windows"
    # Tożsamość zadania pochodzi z serwera MCP (konto i rozmowa), nie z argumentów modelu.
    assert header["zadanie"] == f"nexus:{context.owner_id}:11111111-2222-3333-4444-555555555555"
    with tarfile.open(fileobj=io.BytesIO(service.data[-1]), mode="r:gz") as tar:
        names = sorted(tar.getnames())
    assert names == ["Witaj.csproj", "src/Program.cs"]


def test_task_does_not_accept_identity_from_model(context: ToolContext) -> None:
    with pytest.raises(ToolError):
        _call(context, operation="stan", task="cudze")


def test_fetch_extracts_results_into_project(context: ToolContext, service: ServicesStub) -> None:
    service.response["pobierz"] = {
        "ok": True,
        "wynik": {"plikow": 2},
        "dane": _tar({"out/Witaj.exe": b"MZ\x90", "TestResults/wynik.trx": b"<xml/>"}),
    }
    result = _call(context, operation="pobierz", paths=["out", "TestResults"])
    project = Path(os.environ[PROJECT_DIRECTORY_VARIABLE])
    assert (project / "wyniki-windows" / "out" / "Witaj.exe").read_bytes() == b"MZ\x90"
    assert sorted(result.data["pliki"]) == ["TestResults/wynik.trx", "out/Witaj.exe"]
    assert service.tasks[-1]["sciezki"] == ["out", "TestResults"]


@pytest.mark.parametrize(
    ("files", "symlink"),
    [({"../poza.txt": b"x"}, ""), ({"/etc/cron.d/x": b"x"}, ""), ({"ok.txt": b"x"}, "link")],
)
def test_fetch_rejects_escape_and_symlinks(
    context: ToolContext, service: ServicesStub, files: dict[str, bytes], symlink: str
) -> None:
    service.response["pobierz"] = {"ok": True, "wynik": {}, "dane": _tar(files, symlink)}
    with pytest.raises(ToolError):
        _call(context, operation="pobierz", paths=["*"])
    project = Path(os.environ[PROJECT_DIRECTORY_VARIABLE])
    assert not (project.parent / "poza.txt").exists()


def test_fetch_does_not_follow_results_directory_symlink(
    context: ToolContext, service: ServicesStub, tmp_path: Path
) -> None:
    project = Path(os.environ[PROJECT_DIRECTORY_VARIABLE])
    target = tmp_path / "cudzy"
    target.mkdir()
    (project / "wyniki-windows").symlink_to(target)
    service.response["pobierz"] = {"ok": True, "wynik": {}, "dane": _tar({"a.exe": b"MZ"})}
    with pytest.raises(ToolError):
        _call(context, operation="pobierz", paths=["a.exe"])
    assert not any(target.iterdir())


def test_command_collects_output_and_writes_log(
    context: ToolContext, service: ServicesStub
) -> None:
    service.response["polecenie"] = {
        "ok": True,
        "ramki": [
            {"typ": "wyjscie", "tekst": "Kompilacja...\n"},
            {"typ": "wyjscie", "tekst": "Witaj z Windows\n"},
        ],
        "wynik": {"kod": 0, "czas_s": 3.2},
    }
    result = _call(context, operation="polecenie", command="dotnet run", time_s=600)
    assert result.data["kod"] == 0 and "Witaj z Windows" in result.data["wyjscie"]
    assert service.tasks[-1]["czas_s"] == 600
    project = Path(os.environ[PROJECT_DIRECTORY_VARIABLE])
    assert "Witaj z Windows" in (project / result.data["dziennik_w_projekcie"]).read_text()


def test_screen_returns_image_and_saves_screenshot(
    context: ToolContext, service: ServicesStub
) -> None:
    service.response["ekran"] = {"ok": True, "wynik": {"bajtow": 1}, "dane": _png()}
    result = _call(context, operation="ekran")
    assert result.images and result.data["ekran"] == {"szerokosc": 1280, "wysokosc": 800}
    assert result.data["zrzut_w_projekcie"].startswith("wyniki-windows/ekrany/")


def test_service_denial_returns_as_error(context: ToolContext, service: ServicesStub) -> None:
    service.response["start"] = {"ok": False, "blad": "strefa windows jest zajęta"}
    with pytest.raises(ToolError, match="zajęta"):
        _call(context, operation="start", wait_s=0)


def test_state_without_server_paths_and_foreign_tasks(
    context: ToolContext, service: ServicesStub
) -> None:
    service.response["stan"] = {
        "ok": True,
        "wynik": {
            "katalog": "/danaco/srodowiska/windows",
            "maszyna": "działa",
            "sesja": {"konto": "danaco-nexus", "zadanie": "nexus:inne:konto"},
            "kolejka": [{"zadanie": "x"}],
            "migawki": ["a"],
        },
    }
    result = _call(context, operation="stan")
    text = json.dumps(result.data)
    assert "/danaco" not in text and "nexus:inne" not in text and result.data["kolejka"] == 1


def test_missing_service_is_failure_not_missing_windows(harness: ToolHarness) -> None:
    harness.settings = harness.settings.model_copy(
        update={"environments_socket": "/nie-istnieje/api.sock"}
    )
    with pytest.raises(ToolError, match="nie brak Windows"):
        _call(harness.context(), operation="stan")


def test_trial_account_without_machine(harness: ToolHarness) -> None:
    context = ToolContext(
        harness.settings,
        uuid.uuid4(),
        resolve_file=lambda _: None,
        cancel=threading.Event(),
        progress=lambda _: None,
        guest=True,
    )
    with pytest.raises(ToolError, match="próbnym"):
        _call(context, operation="stan")


def test_project_directory_reaches_mcp_server_only_from_runner(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    ids = (uuid.uuid4(), uuid.uuid4(), uuid.uuid4())
    monkeypatch.setenv(PROJECT_DIRECTORY_VARIABLE, "/podlozony")
    assert PROJECT_DIRECTORY_VARIABLE not in run_files.mcp_environment(*ids)
    assert run_files.mcp_environment(*ids, project=tmp_path)[PROJECT_DIRECTORY_VARIABLE] == str(
        tmp_path
    )
    env = next(iter(run_files.mcp_config(*ids, project=tmp_path)["mcpServers"].values()))["env"]
    assert env[PROJECT_DIRECTORY_VARIABLE] == str(tmp_path)


def test_code_mode_instructions_cover_windows() -> None:
    mode = (Path(run_files.__file__).with_name("modes") / "code.md").read_text(encoding="utf-8")
    assert "Nigdy nie twierdź, że brak" in mode and "srodowisko" in mode
    for phrase in ("WinUI", "MAUI", "Flutter", "Electron", "Tauri", "Go i Rust"):
        assert phrase in mode


def test_description_covers_android_linux_and_program_modifications() -> None:
    description = registry.get("srodowisko").definition()["description"]
    phrases = (
        "Android 15",
        "Debian 13",
        "przeslij_program",
        "nigdy nie zmieniasz na miejscu",
        "bundletool",
    )
    for phrase in phrases:
        assert phrase in description


def test_upload_chosen_project_paths(context: ToolContext, service: ServicesStub) -> None:
    project = Path(os.environ[PROJECT_DIRECTORY_VARIABLE])
    apk = project / "build" / "app" / "outputs" / "flutter-apk"
    apk.mkdir(parents=True)
    (apk / "app-release.apk").write_bytes(b"PK\x03\x04")
    (project / "build" / "duzy.bin").write_bytes(b"0" * 1000)
    (project / "lib").mkdir()
    (project / "lib" / "main.dart").write_text("void main() {}")
    service.response["przeslij"] = {
        "ok": True,
        "wynik": {"plikow": 1, "pakiety_do_instalacji": ["x.apk"]},
    }
    apk_in_project = "build/app/outputs/flutter-apk/app-release.apk"
    _call(context, operation="przeslij", zone="android", paths=[apk_in_project])
    assert service.tasks[-1]["strefa"] == "android"
    with tarfile.open(fileobj=io.BytesIO(service.data[-1]), mode="r:gz") as tar:
        assert tar.getnames() == ["build/app/outputs/flutter-apk/app-release.apk"]


@pytest.mark.parametrize("path", ["../poza", "/etc/passwd", "nie-ma.apk"])
def test_upload_chosen_rejects_escape_and_missing(context: ToolContext, path: str) -> None:
    with pytest.raises(ToolError):
        _call(context, operation="przeslij", zone="android", paths=[path])


def test_android_install_start_and_profile(context: ToolContext, service: ServicesStub) -> None:
    service.response["start"] = {"ok": True, "wynik": {"start_s": 11.7, "profil": "tablet"}}
    _call(context, operation="start", zone="android", profile="tablet")
    assert service.tasks[-1]["profil"] == "tablet"
    service.response["instaluj"] = {"ok": True, "wynik": {"pakiet": "pl.danaco.proba"}}
    result = _call(context, operation="instaluj", zone="android", file="app-release.apk")
    assert (
        result.data["pakiet"] == "pl.danaco.proba"
        and service.tasks[-1]["plik"] == "app-release.apk"
    )
    service.response["uruchom"] = {
        "ok": True,
        "wynik": {"uruchomiono": "pl.danaco.proba/.MainActivity"},
    }
    service.response["ekran"] = {"ok": True, "wynik": {"bajtow": 1}, "dane": _png()}
    result = _call(context, operation="uruchom", zone="android", package="pl.danaco.proba")
    assert result.images and [z["op"] for z in service.tasks[-2:]] == ["uruchom", "ekran"]
    assert result.data["zrzut_w_projekcie"].startswith("wyniki-android/ekrany/")


def test_android_operations_only_in_android_zone(context: ToolContext) -> None:
    with pytest.raises(ToolError, match="android"):
        _call(context, operation="instaluj", zone="windows", file="a.apk")


def test_log_saves_logcat_in_project(context: ToolContext, service: ServicesStub) -> None:
    service.response["dziennik"] = {
        "ok": True,
        "wynik": {"dziennik": "I flutter: gotowe\n", "linii": 1},
    }
    result = _call(context, operation="dziennik", zone="android", package="pl.danaco.proba")
    project = Path(os.environ[PROJECT_DIRECTORY_VARIABLE])
    assert "flutter: gotowe" in (project / result.data["dziennik_w_projekcie"]).read_text()


def test_upload_program_to_machine(context: ToolContext, service: ServicesStub) -> None:
    service.response["przeslij-program"] = {
        "ok": True,
        "wynik": {"program": "kod/scrcpy", "w_maszynie": "/home/danaco-nexus/danaco-programs/scrcpy"},
    }
    result = _call(context, operation="przeslij_program", zone="linux", program="scrcpy")
    assert (
        service.tasks[-1]["op"] == "przeslij-program" and service.tasks[-1]["program"] == "scrcpy"
    )
    assert "/home/danaco-nexus/danaco-programs/scrcpy" in result.summary
    with pytest.raises(ToolError):
        _call(context, operation="przeslij_program", zone="linux")


def test_many_sockets_state_without_foreign_accounts(
    context: ToolContext, service: ServicesStub
) -> None:
    service.response["stan"] = {
        "ok": True,
        "wynik": {
            "gniazda": 2,
            "sesje": [{"konto": "admin", "zadanie": "admin-cli", "rola": "admin", "gniazdo": 1}],
            "kolejka": [],
        },
    }
    result = _call(context, operation="stan", zone="android")
    text = json.dumps(result.data)
    assert (
        "admin-cli" not in text
        and '"konto"' not in text
        and result.data["sesje"][0]["gniazdo"] == 1
    )


MACHINE = {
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
def machine_list(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    file = tmp_path / "maszyny.json"
    file.write_text(json.dumps(MACHINE), encoding="utf-8")
    skills = tmp_path / "skille"
    (skills / "maszyna-linux").mkdir(parents=True)
    (skills / "maszyna-linux" / "SKILL.md").write_text(
        "---\nname: maszyna-linux\n---\n# Linux: start, pobierz\n"
    )
    monkeypatch.setattr(machine_catalog, "MACHINE", file)
    monkeypatch.setattr(program_catalog, "SKILLS", skills)
    return file


def _fresh(harness: ToolHarness, service: ServicesStub) -> ToolContext:
    harness.settings = harness.settings.model_copy(update={"environments_socket": service.path})
    return harness.context()


@pytest.mark.usefixtures("machine_list")
def test_server_instructions_list_all_machines() -> None:
    text = machine_catalog.machine_for_instructions()
    assert "Maszyny (2):" in text
    assert "- linux — Debian 13, 2 maszyny: Debian 13 bez grafiki, z sudo." in text
    assert "operacją instrukcja" in text


@pytest.mark.usefixtures("machine_list")
def test_start_without_machine_instructions_rejected(
    harness: ToolHarness, service: ServicesStub
) -> None:
    ctx = _fresh(harness, service)
    with pytest.raises(ToolError, match="operacja='instrukcja', strefa='linux'"):
        _call(ctx, operation="start", zone="linux")
    assert not service.tasks
    _call(ctx, operation="stan", zone="linux")
    assert [z["op"] for z in service.tasks] == ["stan"]


@pytest.mark.usefixtures("machine_list")
def test_start_passes_after_instructions_only_for_that_zone(
    harness: ToolHarness, service: ServicesStub
) -> None:
    ctx = _fresh(harness, service)
    result = _call(ctx, operation="instrukcja", zone="linux")
    assert result.data["instrukcja"] == "maszyna-linux" and "start, pobierz" in result.data["tresc"]
    _call(ctx, operation="start", zone="linux")
    assert service.tasks[-1]["op"] == "start"
    with pytest.raises(ToolError, match="strefa='windows'"):
        _call(ctx, operation="start", zone="windows")


@pytest.mark.usefixtures("machine_list")
def test_machine_program_instructions_count_machine(
    harness: ToolHarness, service: ServicesStub
) -> None:
    ctx = _fresh(harness, service)
    instructions = registry.get("program_instrukcja")
    instructions.handler(ctx, instructions.parse({"name": "maszyna-linux"}))
    _call(ctx, operation="start", zone="linux")
    assert service.tasks[-1]["op"] == "start"


@pytest.mark.usefixtures("machine_list")
def test_machine_list_without_admin_notes(harness: ToolHarness, service: ServicesStub) -> None:
    result = _call(_fresh(harness, service), operation="wykaz", zone="linux")
    assert "| Go | **brak** |" in result.data["programy_w_systemie"]
    assert "Notatka administratora" not in result.data["programy_w_systemie"]
    assert result.data["limity"]["sesja_produkcja"] == "2 h, bezczynność 15 min"
    assert "admin" not in json.dumps(result.data["limity"])
    assert "NOPASSWD" in result.data["uprawnienia"]
    assert not service.tasks


def test_missing_machines_list(
    harness: ToolHarness, service: ServicesStub, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(machine_catalog, "MACHINE", tmp_path / "nie-ma.json")
    assert machine_catalog.machine_for_instructions() == ""
    with pytest.raises(ToolError, match="Nie ma instrukcji maszyny"):
        _call(_fresh(harness, service), operation="instrukcja", zone="linux")


@pytest.mark.skipif(not machine_catalog.MACHINE.is_file(), reason="wykaz maszyn tylko na serwerze")
def test_server_machines_list() -> None:
    text = machine_catalog.knowledge_for_instructions()
    for zone in ("windows", "android", "linux"):
        assert f"- {zone} — " in text
    assert len(text) * 2 < cli_constants.MCP_DESCRIPTION_LIMIT

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
