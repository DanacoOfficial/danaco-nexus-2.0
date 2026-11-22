# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""tmpfiles.d gniazd, sysctl i polecenia `konta` oraz `ustawienia` instalatora."""

from __future__ import annotations

import stat
from pathlib import Path

import pytest

from server import install, system_settings
from server.errors import BladBlokady
from services.registry import wczytaj_rejestr

OCZEKIWANY_TMPFILES = """\
# Katalogi gniazd PostgreSQL i Valkey. Plik z apps/server/system_settings.py (nie edytować ręcznie).
d /run/danaco-nexus-sockets 0755 root root -
d /run/danaco-nexus-sockets/production 0750 nexus-platform danaco-nexus-sockets-production -
d /run/danaco-nexus-sockets/staging 0750 danaco-nexus-platform-test danaco-nexus-sockets-staging -
d /run/danaco-nexus-sockets/ci 0750 danaco-nexus-postgres-ci danaco-nexus-sockets-ci -
"""


def test_tmpfiles_tworzy_trzy_katalogi_gniazd() -> None:
    assert system_settings.renderuj_tmpfiles(wczytaj_rejestr()) == OCZEKIWANY_TMPFILES


def test_sysctl_ogranicza_ptrace_do_potomkow() -> None:
    wiersze = [w for w in system_settings.SYSCTL.splitlines() if not w.startswith("#")]
    assert wiersze == ["kernel.yama.ptrace_scope = 1"]


def test_rejestr_bez_uslug_wspolnych_jest_odrzucany() -> None:
    rejestr = [s for s in wczytaj_rejestr() if s["id"] != "platforma"]
    with pytest.raises(BladBlokady, match="platforma"):
        system_settings.renderuj_tmpfiles(rejestr)


def test_zapis_ustawien_jest_atomowy_i_idempotentny(tmp_path: Path) -> None:
    rejestr = wczytaj_rejestr()
    zmienione = system_settings.zainstaluj(rejestr, tmp_path)
    assert {p.name for p in zmienione} == {"danaco-nexus-sockets.conf", "90-danaco-nexus.conf"}
    for sciezka in zmienione:
        assert stat.S_IMODE(sciezka.stat().st_mode) == 0o644
    assert system_settings.zainstaluj(rejestr, tmp_path) == []
    (tmp_path / system_settings.PLIK_SYSCTL).write_text("zmiana\n", encoding="utf-8")
    assert [p.name for p in system_settings.zainstaluj(rejestr, tmp_path)] == [
        "90-danaco-nexus.conf"
    ]


def test_polecenie_ustawienia_zapisuje_pliki(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert install.main(["ustawienia", "--katalog-etc", str(tmp_path)]) == 0
    assert "zmieniono plików: 2" in capsys.readouterr().out
    assert (tmp_path / system_settings.PLIK_TMPFILES).read_text(
        encoding="utf-8"
    ) == OCZEKIWANY_TMPFILES


def test_aktywacja_wywoluje_tmpfiles_i_sysctl(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    wykonane: list[list[str]] = []
    monkeypatch.setattr(
        system_settings.subprocess, "run", lambda polecenie, check: wykonane.append(polecenie)
    )
    assert install.main(["ustawienia", "--katalog-etc", str(tmp_path), "--aktywuj"]) == 0
    assert [p[0] for p in wykonane] == ["systemd-tmpfiles", "sysctl"]
    assert wykonane[0][-1] == str(tmp_path / system_settings.PLIK_TMPFILES)


def test_polecenie_konta_bez_wykonaj_niczego_nie_zmienia(
    capsys: pytest.CaptureFixture[str],
) -> None:
    kod = install.main(["konta"])
    wyjscie = capsys.readouterr()
    assert kod == 0
    assert "bez --wykonaj nic nie zmieniono" in wyjscie.out
    assert "groupadd" in wyjscie.out
