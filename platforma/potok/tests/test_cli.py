"""Polecenie `python -m nexus_wydania` na rejestrze próbnym, także w osobnych procesach."""

from __future__ import annotations

import json
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

from conftest import WERSJE as Z
from nexus_wydania.blokada import ZMIENNA_CZEKANIA
from nexus_wydania.cli import ZMIENNA_BLOKAD, ZMIENNA_REJESTRU, main
from nexus_wydania.kanaly import biezaca_wersja
from nexus_wydania.magazyn import Magazyn

KORZEN_PAKIETU = str(Path(__file__).resolve().parents[1])


def uruchom(magazyn: Magazyn, *argumenty: str) -> int:
    rejestr = magazyn.wersje.parents[2]
    return main(["--rejestr", str(rejestr), "--blokady", str(magazyn.blokady), *argumenty])


def test_przestaw_cofnij_wersje_i_sprzataj(
    magazyn: Magazyn, capsys: pytest.CaptureFixture[str]
) -> None:
    for wersja in Z[:3]:
        assert uruchom(magazyn, "--skladnik", "identity", "przestaw", "wewnetrzna", wersja) == 0
    assert f"wewnetrzna: {Z[1]} -> {Z[2]}" in capsys.readouterr().out

    assert uruchom(magazyn, "--skladnik", "identity", "cofnij", "wewnetrzna") == 0
    assert f"{Z[2]} -> {Z[1]}" in capsys.readouterr().out
    assert biezaca_wersja(magazyn, "wewnetrzna") == Z[1]

    assert uruchom(magazyn, "--skladnik", "identity", "wersje", "--json") == 0
    wiersze = {wiersz["wersja"]: wiersz for wiersz in json.loads(capsys.readouterr().out)}
    assert wiersze[Z[1]]["kanaly"] == ["wewnetrzna"]
    assert wiersze[Z[0]]["do_cofniecia"] is True

    assert uruchom(magazyn, "--skladnik", "identity", "wersje") == 0
    assert f"{Z[1]}  wewnetrzna" in capsys.readouterr().out

    assert uruchom(magazyn, "--skladnik", "identity", "sprzataj", "--najnowszych", "1") == 0
    assert "podgląd" in capsys.readouterr().out
    assert (magazyn.wersje / Z[7]).is_dir()


def test_ekosystem_uzywa_wlasnych_kanalow(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    wersja = Z[0]
    (tmp_path / "rejestr" / "ekosystem" / "wersje" / wersja).mkdir(parents=True)
    argumenty = ["--rejestr", str(tmp_path / "rejestr"), "--blokady", str(tmp_path / "b")]
    assert main([*argumenty, "--ekosystem", "przestaw", "produkcja", wersja]) == 0
    assert (tmp_path / "rejestr" / "ekosystem" / "kanaly" / "produkcja").is_symlink()
    assert main([*argumenty, "--ekosystem", "przestaw", "wewnetrzna", wersja]) == 2
    assert "Nieznany kanał" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("argumenty", "kod"),
    [
        (["--skladnik", "identity", "przestaw", "wewnetrzna", "20300101-000000-deadbeef"], 1),
        (["--skladnik", "identity", "cofnij", "wewnetrzna"], 1),
        (["--skladnik", "identity", "cofnij", "wewnetrzna", "9"], 2),
        (["--skladnik", "identity", "przestaw", "test", Z[0]], 2),
        (["--skladnik", "Zly Id", "wersje"], 2),
    ],
)
def test_kody_wyjscia_bledow(
    magazyn: Magazyn, capsys: pytest.CaptureFixture[str], argumenty: list[str], kod: int
) -> None:
    assert uruchom(magazyn, *argumenty) == kod
    assert capsys.readouterr().err.strip()


def test_brak_katalogow_to_blad_uzycia(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv(ZMIENNA_REJESTRU, raising=False)
    monkeypatch.delenv(ZMIENNA_BLOKAD, raising=False)
    assert main(["--skladnik", "identity", "wersje"]) == 2
    assert ZMIENNA_REJESTRU in capsys.readouterr().err


def test_katalogi_ze_zmiennych_srodowiska(
    magazyn: Magazyn, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv(ZMIENNA_REJESTRU, str(magazyn.wersje.parents[2]))
    monkeypatch.setenv(ZMIENNA_BLOKAD, str(magazyn.blokady))
    assert main(["--skladnik", "identity", "wersje"]) == 0
    assert Z[0] in capsys.readouterr().out


def test_bez_celu_i_polecenia_argparse_konczy_kodem_2() -> None:
    with pytest.raises(SystemExit) as wyjscie:
        main(["wersje"])
    assert wyjscie.value.code == 2


PROGRAM_TRZYMAJACY = textwrap.dedent(
    """
    import sys, time
    from pathlib import Path
    sys.path.insert(0, sys.argv[1])
    from nexus_wydania.blokada import Blokada
    from nexus_wydania.kanaly import przestaw_kanal
    from nexus_wydania.magazyn import magazyn_skladnika
    magazyn = magazyn_skladnika(Path(sys.argv[2]), "identity", Path(sys.argv[3]))
    with Blokada(magazyn.sciezka_blokady("wewnetrzna"), 5) as blokada:
        przestaw_kanal(magazyn, "wewnetrzna", sys.argv[4], blokada=blokada)
        print("trzymam", flush=True)
        time.sleep(4)
    """
)


def test_rownolegle_przestawienie_drugi_przebieg_konczy_sie_kodem_1_po_limicie(
    magazyn: Magazyn,
) -> None:
    rejestr = magazyn.wersje.parents[2]
    pierwszy = subprocess.Popen(
        [sys.executable, "-c", PROGRAM_TRZYMAJACY, KORZEN_PAKIETU, str(rejestr),
         str(magazyn.blokady), Z[1]],
        stdout=subprocess.PIPE,
        text=True,
    )  # fmt: skip
    try:
        assert pierwszy.stdout is not None
        assert pierwszy.stdout.readline().strip() == "trzymam"
        start = time.monotonic()
        drugi = subprocess.run(
            [sys.executable, "-m", "nexus_wydania", "--rejestr", str(rejestr),
             "--blokady", str(magazyn.blokady), "--skladnik", "identity",
             "przestaw", "wewnetrzna", Z[2]],
            env={"PYTHONPATH": KORZEN_PAKIETU, ZMIENNA_CZEKANIA: "1"},
            capture_output=True,
            text=True,
            check=False,
        )  # fmt: skip
        czas = time.monotonic() - start
    finally:
        pierwszy.wait(timeout=30)
    assert drugi.returncode == 1
    assert "zajęta dłużej niż 1 s" in drugi.stderr
    assert 1 <= czas < 4
    # Stan kanału to wynik pierwszego przebiegu.
    assert biezaca_wersja(magazyn, "wewnetrzna") == Z[1]
