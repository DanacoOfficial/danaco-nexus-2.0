# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Jednostka indeksu pakietów Pythona Nexusa 2.0 (PEP 503): tylko odczyt, tylko pętla zwrotna."""

from __future__ import annotations

from pathlib import Path

import pytest

from services.units import renderuj_katalog
from services.values import wczytaj_wartosci

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "apps" / "services" / "templates" / "indeks-python"
VALUES = wczytaj_wartosci(ROOT / "apps" / "server" / "values-indeks-python.env")
NAME = "danaco-nexus-2-indeks-python.service"
INSTALLED = Path("/etc/systemd/system") / NAME


def _lines() -> list[str]:
    return renderuj_katalog(TEMPLATES, VALUES, None)[NAME].splitlines()


def test_template_renders_exactly_one_unit() -> None:
    assert list(renderuj_katalog(TEMPLATES, VALUES, None)) == [NAME]


def test_server_listens_only_on_loopback_and_serves_registry_directory() -> None:
    (start,) = [w for w in _lines() if w.startswith("ExecStart=")]
    assert start == (
        "ExecStart=/usr/bin/python3 -m http.server 4874 --bind 127.0.0.1 "
        "--directory /danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/rejestry/python"
    )


def test_unit_runs_as_pipeline_account_without_write_access() -> None:
    lines = set(_lines())
    assert {"User=danaco-nexus-pipeline", "Group=danaco-nexus-pipeline"} <= lines
    assert f"ReadOnlyPaths={VALUES['INDEX_DIR']}" in lines
    assert {"ProtectSystem=strict", "ProtectHome=true", "NoNewPrivileges=true"} <= lines
    assert not [w for w in lines if w.startswith("ReadWritePaths=")]


def test_unit_does_not_touch_nexus_1_0() -> None:
    text = "\n".join(_lines())
    assert "/danaco-nexus/danaco-projects/danaco-nexus-1.0" not in text
    assert "caddy" not in text.lower()


@pytest.mark.skipif(
    not INSTALLED.is_file(), reason="jednostka nie jest zainstalowana na tym serwerze"
)
def test_rendered_unit_equals_installed_unit() -> None:
    rendered = renderuj_katalog(TEMPLATES, VALUES, None)[NAME]
    assert rendered == INSTALLED.read_text(encoding="utf-8")
