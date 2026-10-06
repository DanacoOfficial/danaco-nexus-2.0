"""Wszystkie programy serwera w rozmowie: spis (``server_programs``) i piaskownica (``run_program``).

Każdy klient dostaje tu powłokę serwera, więc testy idą na prawdziwej piaskownicy i prawdziwych
programach. Najważniejsze są testy izolacji: kodu Nexusa, jego sekretów i sieci nie ma
w zasięgu, a dowiązanie do pliku serwera nie wraca jako wynik — wyniki zbiera proces roboczy
już poza piaskownicą, więc poszedłby za nim do prawdziwego pliku.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from support.harness import ToolHarness
from support.scans import requires_program

from nexus_agent.programs import catalog as program_catalog
from nexus_agent.sandbox import bwrap, network_proxy
from nexus_agent.tools import programs as program_tools
from nexus_agent.diagnostics.programs import NON_COMMERCIAL_TOOLS
from nexus_agent.programs.paths import sciezka_programu
from nexus_agent.tools.base import ToolError, registry

REPO = Path(__file__).resolve().parents[2]
wymaga_piaskownicy = pytest.mark.skipif(not bwrap.dostepna(), reason="Brak działającego bwrap")


def wywolaj(harness: ToolHarness, nazwa: str, /, **argumenty: object):  # type: ignore[no-untyped-def]
    narzedzie = registry.get(nazwa)
    return narzedzie.handler(harness.context(), narzedzie.parse(argumenty))


@pytest.fixture
def rejestr(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Katalog serwera w miniaturze: programy z wywołaniem, bez niego i ukryte."""
    katalog = tmp_path / "rejestr"
    katalog.mkdir()
    program = tmp_path / "program"
    program.write_text("#!/bin/sh\n", encoding="utf-8")
    program.chmod(0o755)
    wpisy = [
        {
            "polecenie": "lilypond",
            "sciezka": str(program),
            "dzial": "grafika",
            "do_czego": "Sklad nut do PDF z zapisu tekstowego.",
            "kiedy_uzywac": ["partytura"],
            "wywolanie": "lilypond -o nuty nuty.ly",
        },
        {
            "polecenie": "darktable-cli",
            "sciezka": str(program),
            "dzial": "grafika",
            "do_czego": "Wywolywanie zdjec RAW wsadowo.",
            "kiedy_uzywac": ["zdjecia RAW z aparatu"],
        },
        {
            "polecenie": "danaco-muzyka",
            "sciezka": str(program),
            "dzial": "grafika",
            "do_czego": "Utwor z opisu i tekstu.",
            "kiedy_uzywac": ["piosenka"],
        },
        {
            "polecenie": "claude",
            "sciezka": str(program),
            "dzial": "inne",
            "do_czego": "Silnik.",
            "kiedy_uzywac": ["nigdy"],
        },
    ]
    (katalog / "media.json").write_text(json.dumps({"dzial": "media", "narzedzia": wpisy}), encoding="utf-8")
    monkeypatch.setattr(program_catalog, "REJESTR", katalog)
    # Katalog w miniaturze zostaje miniaturą także tam, gdzie serwer ma instrukcje programów.
    monkeypatch.setattr(program_catalog, "SKILLE", tmp_path / "skille-brak")
    return katalog


# --- spis ------------------------------------------------------------------------------------------


def test_narzedzia_sa_w_rejestrze_i_w_kontroli_licencji() -> None:
    assert {"server_programs", "run_program"} <= set(registry.names())
    # Uruchamia też modele niekomercyjne — diagnostyka musi o tym mówić, gdy ruszy sprzedaż.
    assert "run_program" in NON_COMMERCIAL_TOOLS


def test_spis_szuka_mimo_odmiany_i_ogonkow(harness: ToolHarness, rejestr: Path) -> None:
    wynik = wywolaj(harness, "server_programs", szukaj="nuty")
    assert wynik.data["programy"] == [
        {"program": "lilypond", "opis": "Sklad nut do PDF z zapisu tekstowego.", "dziedzina": "grafika"}
    ]
    raw = wywolaj(harness, "server_programs", szukaj="zdjęcia RAW")
    assert raw.data["programy"][0]["program"] == "darktable-cli"


def test_spis_otwiera_dziedzine_i_podaje_drzewo(harness: ToolHarness, rejestr: Path) -> None:
    (rejestr.parent / "dzialy.json").write_text(json.dumps({"grafika": "Grafika i nuty."}), encoding="utf-8")
    drzewo = wywolaj(harness, "server_programs").data
    assert drzewo["dziedziny"] == {"grafika": {"opis": "Grafika i nuty.", "programow": 3}}
    dziedzina = wywolaj(harness, "server_programs", dziedzina="grafika").data
    assert [p["program"] for p in dziedzina["programy"]] == ["danaco-muzyka", "darktable-cli", "lilypond"]
    assert dziedzina["opis"] == "Grafika i nuty."
    with pytest.raises(ToolError, match="Nie ma dziedziny „nie-ma”. Dziedziny: grafika"):
        wywolaj(harness, "server_programs", dziedzina="nie-ma")


def test_spis_nie_pokazuje_silnika_agenta(harness: ToolHarness, rejestr: Path) -> None:
    """Nazwa silnika nie wychodzi do użytkownika — także przez spis programów."""
    assert wywolaj(harness, "server_programs", szukaj="claude").data["programy"] == []
    przeglad = wywolaj(harness, "server_programs").data
    assert "claude" not in json.dumps(przeglad)
    assert przeglad["programow"] == 3
    assert "claude" not in json.dumps(wywolaj(harness, "server_programs", dziedzina="grafika").data)


# --- uruchomienie ------------------------------------------------------------------------------


@wymaga_piaskownicy
def test_odmowy_mowia_dlaczego(harness: ToolHarness) -> None:
    with pytest.raises(ToolError, match="niedostępny"):
        wywolaj(harness, "run_program", polecenie="claude")
    with pytest.raises(ToolError, match="obsługa samego serwera"):
        wywolaj(harness, "run_program", polecenie="docker")
    with pytest.raises(ToolError, match="wyłącznie interaktywny"):
        wywolaj(harness, "run_program", polecenie="kdenlive")
    # Pełna ścieżka nie omija odmowy nazwy.
    with pytest.raises(ToolError, match="obsługa samego serwera"):
        wywolaj(harness, "run_program", polecenie="/usr/bin/docker")
    with pytest.raises(ToolError, match="Nie ma programu"):
        wywolaj(harness, "run_program", polecenie="nie-ma-takiego-programu")


def test_uslugi_w_tle_sa_dozwolone() -> None:
    """Usługę skrypt uruchamia w tle i używa w tym samym wywołaniu — to nie powód odmowy."""
    for polecenie in ("postgres", "qdrant", "valkey-server", "llama-server", "top", "lnav"):
        assert program_catalog.uruchamialny(polecenie) == "", polecenie


@wymaga_piaskownicy
@pytest.mark.skipif(not Path("/etc/environment").is_file(), reason="Brak /etc/environment")
def test_skrypt_widzi_programy_serwera_po_nazwie(harness: ToolHarness) -> None:
    """PATH procesu roboczego jest krótszy niż systemowy — w skrypcie liczy się ten drugi."""
    from nexus_agent.tools.programs import _srodowisko_systemu

    system = _srodowisko_systemu()
    oczekiwane = [
        nazwa for nazwa in ("python", "java", "go", "rustc") if shutil.which(nazwa, path=system.get("PATH"))
    ]
    skrypt = "; ".join(f"command -v {nazwa} >/dev/null || echo BRAK-{nazwa}" for nazwa in oczekiwane)
    wynik = wywolaj(harness, "run_program", polecenie="bash", argumenty=["-c", skrypt + "; echo koniec"])
    assert wynik.data["wyjscie"] == "koniec"


@wymaga_piaskownicy
def test_nazwy_plikow_tekstowych_bez_sciezek(harness: ToolHarness) -> None:
    for nazwa in ("../poza.txt", ".bashrc", "a/b.txt"):
        with pytest.raises(ToolError, match="bez ścieżki"):
            wywolaj(harness, "run_program", polecenie="true", pliki_tekstowe={nazwa: "x"})


def test_ciezkie_programy_ida_przez_kolejke() -> None:
    from nexus_agent.tools.programs import _ciezki

    assert _ciezki("sd-cpp") and _ciezki("blender") and _ciezki("/danaco/programy/bin/whisperx")
    assert _ciezki("ocr-vlm") and _ciezki("/danaco/programy/bin/bielik-minitron") and _ciezki("pllum")
    assert _ciezki("moondream") and _ciezki("bash", "t.sh", "madlad --tekst plik.txt")
    assert _ciezki("/danaco/programy/srodowiska/awatar-musetalk/bin/python")
    # Ciężki model wołany ze skryptu bash też idzie przez kolejkę.
    assert _ciezki("bash", "run.sh", "cd /danaco/programy/comfyui && .venv/bin/python main.py --cpu")
    assert _ciezki("/danaco/programy/srodowiska/wideo/bin/python", "/danaco/programy/practical-rife/x.py")
    assert not _ciezki("typst") and not _ciezki("bash", "echo raport > wynik.txt")
    assert not _ciezki("/danaco/programy/srodowiska/dzwiek/bin/python", "glosnosc.py")
    # Układ według dziedzin (ns341156) i nazwy środowisk z indeksu.
    assert _ciezki("/danaco/programy/wideo/awatary/musetalk/srodowisko/bin/python")
    assert _ciezki("/danaco/programy/dzwiek/lektor/f5/srodowisko/bin/python")
    assert _ciezki("acestep-ace-lm", "--request", "podklad.json")
    assert _ciezki("/danaco/programy/bin/acestep-ace-synth")
    assert _ciezki("python (lektor-chatterbox)") and _ciezki("python (obrazy)")
    assert _ciezki("bash", "skrypt.sh", "/danaco/programy/obraz/twarze/srodowisko/bin/python napraw.py")
    assert not _ciezki("/danaco/programy/dzwiek/python-dzwiek/srodowisko/bin/python", "glosnosc.py")
    assert not _ciezki("python (dzwiek)") and not _ciezki("python (narzedzia)")
    # Modele obrazu, OCR i mowy, render i SonarQube za nakładkami (weryfikacja katalogu 28.09.2026).
    assert _ciezki("florence2") and _ciezki("/danaco/programy/bin/pycaps") and _ciezki("easyocr")
    assert _ciezki("paddleocr", "pp_structurev3", "-i", "skan.png") and _ciezki("python-paddleocr")
    assert _ciezki("bash", "ocr.sh", "paddleocr ocr -i strona.png --lang pl")
    assert _ciezki("pbrt", "scena.pbrt") and _ciezki("python-bpy") and _ciezki("NatronRenderer")
    assert _ciezki("/danaco/programy/bin/sonarqube", "start")
    # Bez fałszywych trafień: lekki program o tym samym przedrostku, klient SonarQube, nazwy plików.
    assert not _ciezki("pbrt-imgtool", "convert", "a.exr") and not _ciezki("sonar-scanner")
    assert not _ciezki("bash", "skrypt.sh", "cat wynik_easyocr.json raport-pycaps.txt")
    assert not _ciezki("python (dzwiek)", "florence2_opis.py")


def test_blokada_modeli_prawa_0644(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Plik blokady ciężkich modeli powstaje z prawami 0644 bez względu na umask.

    ``flock`` działa na deskryptorze tylko do odczytu, więc inne konto (przedsionek, sesja
    administratora) staje w tej samej kolejce bez prawa zapisu do wspólnego pliku w ``/dev/shm``.
    """
    import fcntl
    import os
    from types import SimpleNamespace

    from nexus_agent.tools.common import ciezki_model

    plik = tmp_path / "modele.lock"
    monkeypatch.setenv("NEXUS_BLOKADA_MODELI", str(plik))
    ctx = SimpleNamespace(check_cancelled=lambda: None, progress=lambda _tekst: None)
    for umask in (0o000, 0o077):
        plik.unlink(missing_ok=True)
        poprzednia = os.umask(umask)
        try:
            with ciezki_model(ctx, "próba"):  # type: ignore[arg-type]
                assert plik.stat().st_mode & 0o777 == 0o644, oct(umask)
                # Drugie otwarcie tylko do odczytu (tak otwiera plik inne konto) widzi zajętą kolejkę.
                uchwyt = os.open(plik, os.O_RDONLY)
                try:
                    with pytest.raises(BlockingIOError):
                        fcntl.flock(uchwyt, fcntl.LOCK_EX | fcntl.LOCK_NB)
                finally:
                    os.close(uchwyt)
        finally:
            os.umask(poprzednia)
        # Po wyjściu z kolejki blokadę zajmuje deskryptor tylko do odczytu.
        uchwyt = os.open(plik, os.O_RDONLY)
        try:
            fcntl.flock(uchwyt, fcntl.LOCK_EX | fcntl.LOCK_NB)
        finally:
            os.close(uchwyt)
    # Istniejący plik jest otwierany bez O_CREAT i bez zmiany praw (zmienia je operator).
    plik.chmod(0o640)
    with ciezki_model(ctx, "próba"):  # type: ignore[arg-type]
        assert plik.stat().st_mode & 0o777 == 0o640


def test_wpis_katalogu_z_nazwa_opisowa(rejestr: Path, tmp_path: Path) -> None:
    """Rejestr serwera nazywa środowiska opisowo („python (dzwiek)”) — nazwa prowadzi do ścieżki."""
    from nexus_agent.tools.programs import _program

    srodowisko = tmp_path / "srodowiska" / "dzwiek" / "bin" / "python"
    srodowisko.parent.mkdir(parents=True)
    srodowisko.write_text("#!/bin/sh\n", encoding="utf-8")
    srodowisko.chmod(0o755)
    wpisy = [
        {"polecenie": "python (dzwiek)", "sciezka": str(srodowisko), "dzial": "grafika",
         "do_czego": "Dźwięk.", "kiedy_uzywac": ["dzwiek"]},
        {"polecenie": "comfyui (main.py)", "sciezka": str(tmp_path / "main.py"), "dzial": "grafika",
         "do_czego": "Przepływy obrazu.", "kiedy_uzywac": ["obraz"],
         "wywolanie": "cd /danaco/programy/comfyui && .venv/bin/python main.py --cpu"},
    ]  # fmt: skip
    (tmp_path / "main.py").write_text("print(1)\n", encoding="utf-8")
    (rejestr / "srodowiska.json").write_text(json.dumps({"dzial": "x", "narzedzia": wpisy}), encoding="utf-8")
    assert _program("python (dzwiek)") == str(srodowisko)
    with pytest.raises(ToolError, match="bash -c: cd /danaco/programy/comfyui"):
        _program("comfyui (main.py)")


@wymaga_piaskownicy
def test_program_podany_pelna_sciezka(harness: ToolHarness) -> None:
    skrypt = ["-c", "echo $DISPLAY. > e.txt"]
    wynik = wywolaj(harness, "run_program", polecenie="/usr/bin/bash", argumenty=skrypt)
    assert wynik.files[0].path.read_text(encoding="utf-8").strip() == "."
    with pytest.raises(ToolError, match="/danaco/programy"):
        wywolaj(harness, "run_program", polecenie="/danaco/nexus/aplikacja/produkcja/konfiguracja/nexus.env")
    with pytest.raises(ToolError, match="Nie ma programu"):
        wywolaj(harness, "run_program", polecenie="/danaco/programy/nie-ma-takiego")


def test_dowiazanie_do_uslugi_nexusa_niedostepne_sciezka_i_nazwa(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Dowiązanie w katalogu programów do usługi samego Nexusa (``USLUGI``) nie omija odmowy."""
    from nexus_agent.tools import programs

    katalog, uslugi = tmp_path / "programy", tmp_path / "uslugi"
    (uslugi / "baza").mkdir(parents=True)
    katalog.mkdir()
    for plik in (uslugi / "baza" / "serwer-bazy", katalog / "zwykly-program"):
        plik.write_text("#!/bin/sh\n", encoding="utf-8")
        plik.chmod(0o755)
    (katalog / "serwer-bazy").symlink_to("../uslugi/baza/serwer-bazy")
    monkeypatch.setattr(program_tools, "KATALOGI_PROGRAMOW", (f"{katalog}/",))
    monkeypatch.setattr(program_tools, "_sciezka_programow", lambda: str(katalog))
    monkeypatch.setattr(program_catalog, "USLUGI", uslugi)
    monkeypatch.setattr(program_catalog, "REJESTR", tmp_path / "bez-rejestru")

    with pytest.raises(ToolError, match="serwer-bazy: program niedostępny"):
        programs._program(str(katalog / "serwer-bazy"))
    with pytest.raises(ToolError, match="serwer-bazy: program niedostępny"):
        programs._program("serwer-bazy")
    # Zwykły program z tego samego katalogu przechodzi — odmowę daje tylko cel w USLUGI.
    assert programs._program(str(katalog / "zwykly-program")) == str(katalog / "zwykly-program")
    assert programs._program("zwykly-program") == str(katalog / "zwykly-program")


@wymaga_piaskownicy
def test_piaskownica_nie_widzi_kodu_sekretow_ani_sieci(harness: ToolHarness) -> None:
    """Każdy klient dostaje tu powłokę — kod Nexusa, jego .env i sieć mają być poza zasięgiem."""
    # Pytest bramki trzyma katalog tymczasowy w repozytorium, więc sama droga do katalogu
    # roboczego jest w piaskownicy widoczna — sprawdzamy pliki, których widać nie wolno.
    skrypt = (
        f"test -e {REPO}/backend/nexus/config.py && echo WIDZE-KOD; "
        f"test -e {REPO}/.env && echo WIDZE-ENV; "
        f"test -e {REPO}/deploy/wydania/zbuduj.sh && echo WIDZE-WDROZENIE; "
        "(exec 3<>/dev/tcp/1.1.1.1/443) 2>/dev/null && echo MAM-SIEC; "
        "env | grep -q '^NEXUS_' && echo WIDZE-KONFIGURACJE; "
        "echo koniec"
    )
    wynik = wywolaj(harness, "run_program", polecenie="bash", argumenty=["-c", skrypt])
    assert wynik.data["wyjscie"] == "koniec"


@wymaga_piaskownicy
def test_dowiazanie_do_pliku_serwera_nie_wraca_jako_wynik(harness: ToolHarness) -> None:
    skrypt = (
        "ln -s /etc/passwd hasla.txt; "
        f"ln -s {REPO}/.env sekret.txt; "
        "mkdir .ukryty && echo x > .ukryty/a.txt; "
        "echo wynik > wynik.txt"
    )
    wynik = wywolaj(harness, "run_program", polecenie="bash", argumenty=["-c", skrypt])
    assert [plik.name for plik in wynik.files] == ["wynik.txt"]


@wymaga_piaskownicy
def test_wyniki_do_wgladu_nie_trafiaja_do_rozmowy(harness: ToolHarness) -> None:
    """Próby i obrazy pośrednie agent ogląda w podglądach, ale nie zaśmiecają nimi rozmowy."""
    skrypt = "magick -size 40x30 xc:red kanal_r.png"
    wynik = wywolaj(harness, "run_program", polecenie="bash", argumenty=["-c", skrypt], do_wgladu=True)
    assert wynik.files == []
    assert wynik.data["do_wgladu"] == ["kanal_r.png"]
    assert len(wynik.images) == 1


@wymaga_piaskownicy
def test_wejscie_zrodla_i_wyniki(harness: ToolHarness, tmp_path: Path) -> None:
    """Plik użytkownika i plik napisany przez model leżą w katalogu roboczym; wraca tylko nowy."""
    dane = tmp_path / "Dane klientów.csv"
    dane.write_text("imie;miasto\nAnna;Łódź\nJan;Gdańsk\n", encoding="utf-8")
    wynik = wywolaj(
        harness,
        "run_program",
        polecenie="bash",
        argumenty=["zlicz.sh"],
        pliki=[harness.add(dane)],
        pliki_tekstowe={"zlicz.sh": "wc -l < 'Dane klientów.csv' > wiersze.txt\n"},
    )
    assert [plik.name for plik in wynik.files] == ["wiersze.txt"]
    assert wynik.files[0].path.read_text(encoding="utf-8").strip() == "3"
    assert wynik.data["pliki_wejsciowe"] == ["Dane klientów.csv"]
    assert wynik.data["kod_wyjscia"] == 0


def test_nazwa_pliku_zostaje_jak_na_liscie_zalacznikow() -> None:
    """Model zna nazwę z listy załączników — w katalogu roboczym ma być ta sama."""
    from nexus_agent.tools.programs import _nazwa_wejscia

    assert _nazwa_wejscia("Raport (final) — wersja 2.pdf") == "Raport (final) — wersja 2.pdf"
    assert _nazwa_wejscia("../../etc/passwd") == "_.._etc_passwd"
    assert _nazwa_wejscia(".bashrc") == "bashrc"
    assert _nazwa_wejscia("a\nb.txt") == "a_b.txt"
    assert _nazwa_wejscia("...") == "plik"


@wymaga_piaskownicy
def test_kod_bledu_bez_wyniku_to_blad_z_komunikatem(harness: ToolHarness) -> None:
    with pytest.raises(ToolError, match="kodem 3: nie wyszło"):
        wywolaj(harness, "run_program", polecenie="bash", argumenty=["-c", "echo 'nie wyszło' >&2; exit 3"])


@wymaga_piaskownicy
def test_ogromne_wyjscie_nie_trafia_do_pamieci(harness: ToolHarness) -> None:
    """60 MB na standardowe wyjście: do modelu wraca końcówka, a nie całość w pamięci procesu."""
    from nexus_agent.tools.programs import MAX_WYJSCIA

    wynik = wywolaj(
        harness, "run_program", polecenie="bash", argumenty=["-c", "head -c 60000000 /dev/zero | tr '\\0' a"]
    )
    assert 0 < len(wynik.data["wyjscie"]) <= MAX_WYJSCIA + 1
    assert wynik.files == [], "dzienniki programu leżą w ukrytym katalogu domowym i nie wracają"


@wymaga_piaskownicy
def test_limit_czasu_nazywa_program_a_nie_piaskownice(harness: ToolHarness) -> None:
    with pytest.raises(ToolError, match="bash przekroczył limit czasu"):
        wywolaj(harness, "run_program", polecenie="bash", argumenty=["-c", "sleep 30"], limit_s=10)


@wymaga_piaskownicy
def test_wiele_wynikow_jako_archiwum(harness: ToolHarness) -> None:
    skrypt = "mkdir -p model/sparse; for i in $(seq 1 45); do echo $i > model/sparse/p$i.txt; done"
    with pytest.raises(ToolError, match="jako_zip"):
        wywolaj(harness, "run_program", polecenie="bash", argumenty=["-c", skrypt])
    wynik = wywolaj(harness, "run_program", polecenie="bash", argumenty=["-c", skrypt], jako_zip=True)
    assert [plik.name for plik in wynik.files] == ["bash-wyniki.zip"]


@wymaga_piaskownicy
@requires_program("openscad")
def test_prawdziwy_program_openscad_daje_stl(harness: ToolHarness) -> None:
    wynik = wywolaj(
        harness,
        "run_program",
        polecenie="openscad",
        argumenty=["-o", "kostka.stl", "kostka.scad"],
        pliki_tekstowe={"kostka.scad": "cube([10, 20, 30]);\n"},
    )
    assert [plik.name for plik in wynik.files] == ["kostka.stl"]
    assert "facet" in wynik.files[0].path.read_text(encoding="utf-8")


def test_zapisywalny_plik_przykrywa_lancuch_narzedzi(tmp_path: Path) -> None:
    """Blokada Fluttera: jeden plik do zapisu w katalogu tylko do odczytu — podpięty po nim."""
    zrodlo = tmp_path / "blokada"
    zrodlo.touch()
    cel = tmp_path / "sdk" / "lockfile"
    cel.parent.mkdir()
    cel.touch()
    polecenie = bwrap.polecenie(
        "bwrap", ["true"], cwd=tmp_path, zapis=(tmp_path,), pliki=((zrodlo, cel), (zrodlo, tmp_path / "brak"))
    )
    podpiecia = [i for i, czesc in enumerate(polecenie) if czesc == "--bind" and polecenie[i + 2] == str(cel)]
    assert len(podpiecia) == 1, "cel, którego nie ma, nie jest podpinany"
    narzedzia = polecenie.index(str(bwrap.TOOLCHAIN)) if bwrap.TOOLCHAIN.is_dir() else -1
    assert podpiecia[0] > narzedzia, "podpięcie pliku musi iść po montowaniu tylko do odczytu"


@wymaga_piaskownicy
@pytest.mark.skipif(not sciezka_programu("flutter", "bin", "flutter").exists(), reason="Brak Fluttera")
def test_flutter_startuje_w_piaskownicy(harness: ToolHarness) -> None:
    wynik = wywolaj(harness, "run_program", polecenie="flutter", argumenty=["--version"], limit_s=180)
    assert wynik.data["kod_wyjscia"] == 0 and "Flutter" in wynik.data["wyjscie"]


# --- sieć przez pośrednika -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("adres", "wolno"),
    [
        ("8.8.8.8", True),
        ("2606:4700:4700::1111", True),
        ("127.0.0.1", False),
        ("::1", False),
        ("::ffff:127.0.0.1", False),
        ("10.1.2.3", False),
        ("192.168.0.10", False),
        ("172.16.5.5", False),
        ("169.254.169.254", False),
        ("100.64.0.1", False),
        ("fc00::1", False),
        ("224.0.0.1", False),
        ("nie-adres", False),
    ],
)
def test_posrednik_wpuszcza_tylko_adresy_publiczne(adres: str, wolno: bool) -> None:
    from nexus_agent.sandbox.network_proxy import dozwolony

    assert dozwolony(adres) is wolno


@wymaga_piaskownicy
@requires_program("curl")
def test_posrednik_odmawia_uslugom_serwera_i_sieciom_prywatnym(harness: ToolHarness) -> None:
    """Program w piaskownicy nie dosięgnie bazy, Qdranta ani API — ani wprost, ani przez pośrednika."""
    skrypt = (
        "curl -sS --noproxy '' -x http://127.0.0.1:3128 -o /dev/null -w '%{http_code}\\n' "
        "http://127.0.0.1:8930/api/health; "
        "curl -sS -o /dev/null https://10.1.2.3/ 2>&1 | grep -o 'response 403' || echo przeszlo; "
        "(exec 3<>/dev/tcp/1.1.1.1/443) 2>/dev/null && echo bezposrednio || echo brak"
    )
    wynik = wywolaj(harness, "run_program", polecenie="bash", argumenty=["-c", skrypt])
    assert wynik.data["wyjscie"].split() == ["403", "response", "403", "brak"]


@wymaga_piaskownicy
@requires_program("curl")
def test_posrednik_przepuszcza_ruch_do_dozwolonych_adresow(
    harness: ToolHarness, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Droga przez pośrednika działa — test na lokalnym serwerze, żeby nie zależał od internetu."""
    import http.server
    import threading

    from nexus_agent.sandbox import network_proxy

    (tmp_path / "strona.txt").write_text("z sieci", encoding="utf-8")
    obsluga = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=str(tmp_path), **k)  # noqa: E731
    serwer = http.server.ThreadingHTTPServer(("127.0.0.1", 0), obsluga)
    threading.Thread(target=serwer.serve_forever, daemon=True).start()
    monkeypatch.setattr(network_proxy, "dozwolony", lambda adres: adres == "127.0.0.1")
    port = serwer.server_address[1]
    # Serwer testowy słucha na porcie losowym, a pośrednik łączy tylko z portami z listy (KR-2).
    monkeypatch.setattr(network_proxy, "porty_dozwolone", lambda: frozenset({port}))
    try:
        skrypt = (
            f"curl -sS --noproxy '' -x http://127.0.0.1:3128 http://127.0.0.1:{port}/strona.txt; echo; "
            f"curl -sS --noproxy '' -p -x http://127.0.0.1:3128 http://127.0.0.1:{port}/strona.txt"
        )
        wynik = wywolaj(harness, "run_program", polecenie="bash", argumenty=["-c", skrypt])
    finally:
        serwer.shutdown()
    assert wynik.data["wyjscie"].splitlines() == ["z sieci", "z sieci"], "zwykłe HTTP i tunel CONNECT"


# --- reguły pośrednika: porty z listy i adresy samego serwera (KR-2) ---------------------------------


ADRESY_SERWERA = "5.39.69.152, 2001:41d0:8:8798::/64"


@pytest.mark.parametrize(
    ("adres", "wolno"),
    [
        ("5.39.69.152", False),
        ("::ffff:5.39.69.152", False),
        ("2001:41d0:8:8798::1", False),
        ("2001:41d0:8:8798:ffff::25", False),
        ("5.39.69.153", True),
        ("2001:41d0:8:8799::1", True),
        ("8.8.8.8", True),
        ("127.0.0.1", False),
    ],
)
def test_posrednik_odmawia_adresom_samego_serwera(
    adres: str, wolno: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Adres serwera jest publiczny, a słuchają na nim usługi otwarte na wszystkich adresach (poczta)."""
    from nexus_agent.sandbox import network_proxy

    monkeypatch.setattr(network_proxy, "adresy_wlasne", lambda: network_proxy.sieci(ADRESY_SERWERA))
    assert network_proxy.dozwolony(adres) is wolno


def test_reguly_z_ustawien_odrzucaja_bledne_wpisy() -> None:
    from nexus_agent.sandbox import network_proxy
    from nexus_agent.config import Settings

    assert network_proxy.porty(Settings().proxy_ports) == {80, 443}
    assert network_proxy.porty("443; 8443 0 70000 http") == {443, 8443}
    assert network_proxy.porty("") == frozenset()
    assert [str(siec) for siec in network_proxy.sieci(f"{ADRESY_SERWERA}, nie-adres")] == [
        "5.39.69.152/32",
        "2001:41d0:8:8798::/64",
    ]


def test_adresy_interfejsow_z_plikow_jadra(tmp_path: Path) -> None:
    """Adresy hosta czytane z /proc bez programu ``ip``; niepubliczne odpadają."""
    from nexus_agent.sandbox import network_proxy

    fib_trie = tmp_path / "fib_trie"
    fib_trie.write_text(
        "Main:\n"
        "  +-- 0.0.0.0/0 3 0 5\n"
        "     |-- 0.0.0.0\n"
        "        /0 universe UNICAST\n"
        "     |-- 5.39.69.152\n"
        "        /32 host LOCAL\n"
        "     |-- 5.39.69.255\n"
        "        /32 link BROADCAST\n"
        "     |-- 127.0.0.1\n"
        "        /32 host LOCAL\n",
        encoding="ascii",
    )
    if_inet6 = tmp_path / "if_inet6"
    if_inet6.write_text(
        "00000000000000000000000000000001 01 80 10 80       lo\n"
        "200141d0000887980000000000000001 02 40 00 80     eno1\n"
        "fe80000000000000021122fffe334455 02 40 20 80     eno1\n",
        encoding="ascii",
    )
    adresy = {str(adres) for adres in network_proxy.adresy_interfejsow(fib_trie, if_inet6)}
    assert adresy == {"5.39.69.152", "2001:41d0:8:8798::1"}
    assert network_proxy.adresy_interfejsow(tmp_path / "brak", tmp_path / "brak") == set()


def _zapytaj_posrednika(gniazdo: Path, zadanie: bytes) -> str:
    import socket

    with socket.socket(socket.AF_UNIX) as polaczenie:
        polaczenie.settimeout(10)
        polaczenie.connect(str(gniazdo))
        polaczenie.sendall(zadanie)
        odpowiedz = b""
        while chunk := polaczenie.recv(4096):
            odpowiedz += chunk
    return odpowiedz.decode("utf-8", "replace")


@pytest.mark.parametrize(
    "zadanie",
    [
        b"CONNECT example.com:25 HTTP/1.1\r\nHost: example.com:25\r\n\r\n",
        b"CONNECT example.com:8443 HTTP/1.1\r\nHost: example.com:8443\r\n\r\n",
        b"GET http://example.com:8080/ HTTP/1.1\r\nHost: example.com:8080\r\n\r\n",
    ],
)
def test_posrednik_odmawia_portom_spoza_listy(zadanie: bytes, monkeypatch: pytest.MonkeyPatch) -> None:
    """Port sprawdzany jest przed rozwiązaniem nazwy — test nie potrzebuje sieci ani bwrap."""
    from nexus_agent.sandbox import network_proxy

    monkeypatch.setattr(network_proxy, "porty_dozwolone", lambda: frozenset({80, 443}))
    monkeypatch.setattr(network_proxy, "adresy_wlasne", tuple)
    with network_proxy.Lacze() as lacze:
        odpowiedz = _zapytaj_posrednika(lacze.gniazdo, zadanie)
    assert odpowiedz.startswith("HTTP/1.1 403"), odpowiedz
    assert "jest zablokowany" in odpowiedz and "80, 443" in odpowiedz
    assert not lacze.katalog.exists(), "zamknięte łącze sprząta swój katalog"


# --- pliki strony i projekt modułu Kod ----------------------------------------------------------------


def _strona(harness: ToolHarness) -> None:
    from nexus_agent.creative.sites import site_store

    magazyn = site_store(harness.settings)
    magazyn.create("kawiarnia", "Kawiarnia")
    magazyn.write_text("kawiarnia", "index.html", "<!doctype html><title>Stara</title><h1>Stara</h1>")
    magazyn.write_text("kawiarnia", "img/logo.svg", '<svg xmlns="http://www.w3.org/2000/svg"/>')
    magazyn.write_text("kawiarnia", "css/stary.css", "body{color:red}")


@wymaga_piaskownicy
def test_program_pracuje_na_plikach_strony_i_zmiany_wracaja_do_szkicu(harness: ToolHarness) -> None:
    """Zrzut, audyt i odchudzanie strony robi agent sam programami — szkic przychodzi jako strona/."""
    from nexus_agent.creative.sites import site_store

    _strona(harness)
    skrypt = (
        "set -e; test -f strona/img/logo.svg; "
        "sed -i 's/Stara/Nowa/g' strona/index.html; "
        "echo 'body{color:navy}' > strona/css/nowy.css; rm strona/css/stary.css; "
        "echo 'nie wolno' > strona/program.exe; "
        "ls strona > raport.txt"
    )
    wynik = wywolaj(harness, "run_program", polecenie="bash", argumenty=["-c", skrypt], strona="kawiarnia")

    # Do rozmowy wraca tylko raport — pliki strony poszły do szkicu, nie jako wyniki.
    assert [plik.name for plik in wynik.files] == ["raport.txt"], wynik.data["bledy"]
    zmiany = wynik.data["strona"]
    assert zmiany["zmienione"] == ["index.html"]
    assert zmiany["nowe"] == ["css/nowy.css", "program.exe"]
    assert zmiany["usuniete"] == ["css/stary.css"]
    assert [pozycja["plik"] for pozycja in zmiany["pominiete"]] == ["program.exe"], "filtr typów strony"
    magazyn = site_store(harness.settings)
    assert "Nowa" in magazyn.read_text("kawiarnia", "index.html")
    assert {plik["path"] for plik in magazyn.list_files("kawiarnia")} == {
        "index.html",
        "img/logo.svg",
        "css/nowy.css",
    }
    # Wersja sprzed zmian: jedno przywrócenie cofa całą pracę programu.
    wersja = zmiany["wersja_przed"]
    assert wersja and any(pozycja["id"] == wersja for pozycja in magazyn.meta("kawiarnia")["versions"])
    magazyn.restore("kawiarnia", wersja)
    assert "Stara" in magazyn.read_text("kawiarnia", "index.html")


@wymaga_piaskownicy
def test_program_bez_zmian_na_stronie_nie_zapisuje_wersji(harness: ToolHarness) -> None:
    from nexus_agent.creative.sites import site_store

    _strona(harness)
    wynik = wywolaj(
        harness,
        "run_program",
        polecenie="bash",
        argumenty=["-c", "cat strona/index.html > kopia.html"],
        strona="kawiarnia",
    )
    assert [plik.name for plik in wynik.files] == ["kopia.html"]
    assert wynik.data["strona"]["wersja_przed"] == ""
    assert not site_store(harness.settings).meta("kawiarnia").get("versions")


def test_cudza_albo_nieistniejaca_strona_to_blad(harness: ToolHarness) -> None:
    with pytest.raises(ToolError, match="nie istnieje"):
        wywolaj(harness, "run_program", polecenie="bash", argumenty=["-c", "true"], strona="nie-ma-takiej")


@wymaga_piaskownicy
def test_projekt_modulu_kod_jest_tylko_do_odczytu(harness: ToolHarness) -> None:
    """Kontrola jakości kodu idzie programami na projekt/ — ale projektu program nie zmieni."""
    projekt = harness.settings.code_dir / "sklep"
    projekt.mkdir(parents=True)
    (projekt / "app.py").write_text("print('sklep')\n", encoding="utf-8")
    skrypt = (
        "cat projekt/app.py > odczyt.txt; echo zmiana > projekt/app.py 2>/dev/null; echo kod=$? > zapis.txt"
    )
    wynik = wywolaj(harness, "run_program", polecenie="bash", argumenty=["-c", skrypt], projekt="sklep")
    nazwy = sorted(plik.name for plik in wynik.files)
    assert nazwy == ["odczyt.txt", "zapis.txt"]
    pliki = {plik.name: plik.path.read_text(encoding="utf-8") for plik in wynik.files}
    assert pliki["odczyt.txt"].strip() == "print('sklep')"
    assert pliki["zapis.txt"].strip() != "kod=0", "zapis do projektu musi się nie udać"
    assert (projekt / "app.py").read_text(encoding="utf-8") == "print('sklep')\n"


def test_nieznany_projekt_to_blad(harness: ToolHarness) -> None:
    with pytest.raises(ToolError, match="nie istnieje w module Kod"):
        wywolaj(harness, "run_program", polecenie="bash", argumenty=["-c", "true"], projekt="nie-ma")


@wymaga_piaskownicy
def test_plik_bazy_w_pamieci_nie_wraca_jako_wynik(harness: ToolHarness) -> None:
    """Biblioteka programu zapisała „:memory:.ses” obok wyniku — w rozmowie wyglądało to na śmieć."""
    skrypt = "echo x > ':memory:.ses'; echo wynik > wynik.txt"
    wynik = wywolaj(harness, "run_program", polecenie="bash", argumenty=["-c", skrypt])
    assert [plik.name for plik in wynik.files] == ["wynik.txt"]
