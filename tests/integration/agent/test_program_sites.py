# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_program_sites.py
# Responsibility:   Implements test_program_sites.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Programy na plikach strony użytkownika i na projekcie modułu Kod."""

from __future__ import annotations

import pytest
from nexus_agent.tools.base import ToolError

from support.harness import ToolHarness
from support.programs import call, requires_sandbox

# --- pliki strony i projekt modułu Kod --------------------------------------------------------


def _site(harness: ToolHarness) -> None:
    from nexus_agent.creative.sites import site_store

    store = site_store(harness.settings)
    store.create("kawiarnia", "Kawiarnia")
    store.write_text("kawiarnia", "index.html", "<!doctype html><title>Stara</title><h1>Stara</h1>")
    store.write_text("kawiarnia", "img/logo.svg", '<svg xmlns="http://www.w3.org/2000/svg"/>')
    store.write_text("kawiarnia", "css/stary.css", "body{color:red}")


@requires_sandbox
def test_program_works_on_site_files_and_changes_return_to_draft(harness: ToolHarness) -> None:
    """Zrzut, audyt i odchudzanie strony robi agent sam programami — szkic przychodzi
    jako strona/."""
    from nexus_agent.creative.sites import site_store

    _site(harness)
    script = (
        "set -e; test -f strona/img/logo.svg; "
        "sed -i 's/Stara/Nowa/g' strona/index.html; "
        "echo 'body{color:navy}' > strona/css/nowy.css; rm strona/css/stary.css; "
        "echo 'nie permitted' > strona/program.exe; "
        "ls strona > raport.txt"
    )
    result = call(
        harness, "run_program", command="bash", arguments=["-c", script], site="kawiarnia"
    )

    # Do rozmowy wraca tylko raport — pliki strony poszły do szkicu, nie jako wyniki.
    assert [file.name for file in result.files] == ["raport.txt"], result.data["bledy"]
    changes = result.data["strona"]
    assert changes["zmienione"] == ["index.html"]
    assert changes["nowe"] == ["css/nowy.css", "program.exe"]
    assert changes["usuniete"] == ["css/stary.css"]
    assert [position["plik"] for position in changes["pominiete"]] == ["program.exe"], (
        "filtr typów strony"
    )
    store = site_store(harness.settings)
    assert "Nowa" in store.read_text("kawiarnia", "index.html")
    assert {file["path"] for file in store.list_files("kawiarnia")} == {
        "index.html",
        "img/logo.svg",
        "css/nowy.css",
    }
    # Wersja sprzed zmian: jedno przywrócenie cofa całą pracę programu.
    version = changes["wersja_przed"]
    assert version and any(
        position["id"] == version for position in store.meta("kawiarnia")["versions"]
    )
    store.restore("kawiarnia", version)
    assert "Stara" in store.read_text("kawiarnia", "index.html")


@requires_sandbox
def test_program_without_page_changes_does_not_save_version(harness: ToolHarness) -> None:
    from nexus_agent.creative.sites import site_store

    _site(harness)
    result = call(
        harness,
        "run_program",
        command="bash",
        arguments=["-c", "cat strona/index.html > kopia.html"],
        site="kawiarnia",
    )
    assert [file.name for file in result.files] == ["kopia.html"]
    assert result.data["strona"]["wersja_przed"] == ""
    assert not site_store(harness.settings).meta("kawiarnia").get("versions")


def test_foreign_or_nonexistent_page_is_error(harness: ToolHarness) -> None:
    with pytest.raises(ToolError, match="nie istnieje"):
        call(harness, "run_program", command="bash", arguments=["-c", "true"], site="nie-ma-takiej")


@requires_sandbox
def test_code_module_project_is_read_only(harness: ToolHarness) -> None:
    """Kontrola jakości kodu idzie programami na projekt/ — ale projektu program nie zmieni."""
    project = harness.settings.code_dir / "sklep"
    project.mkdir(parents=True)
    (project / "app.py").write_text("print('sklep')\n", encoding="utf-8")
    script = (
        "cat projekt/app.py > odczyt.txt; echo zmiana > projekt/app.py 2>/dev/null; echo kod=$? > "
        "zapis.txt"
    )
    result = call(harness, "run_program", command="bash", arguments=["-c", script], project="sklep")
    names = sorted(file.name for file in result.files)
    assert names == ["odczyt.txt", "zapis.txt"]
    files = {file.name: file.path.read_text(encoding="utf-8") for file in result.files}
    assert files["odczyt.txt"].strip() == "print('sklep')"
    assert files["zapis.txt"].strip() != "kod=0", "zapis do projektu musi się nie udać"
    assert (project / "app.py").read_text(encoding="utf-8") == "print('sklep')\n"


def test_unknown_project_is_error(harness: ToolHarness) -> None:
    with pytest.raises(ToolError, match="nie istnieje w module Kod"):
        call(harness, "run_program", command="bash", arguments=["-c", "true"], project="nie-ma")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
