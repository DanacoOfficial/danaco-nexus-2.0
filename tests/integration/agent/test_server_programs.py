"""Programy serwera w instrukcji agenta i narzędzia ukryte przed agentem.

Właściciel ustalił 28 września 2026, że agent nie dostaje gotowców robiących pracę za model:
zna programy serwera z instrukcji i sam z nich korzysta przez run_program. Od przeprowadzki
instrukcja ma zwięzły indeks według dziedzin nowego układu ``/danaco/programy`` zamiast pełnego
wykazu (ok. 54 tys. znaków), a pełną instrukcję programu agent dociąga ``program_instrukcja``.
Testy pilnują, że indeks powstaje z katalogu serwera (także z programu dopisanego przed chwilą),
grupuje programy po dziedzinach, mieści się w limicie, nie obiecuje programów, których run_program
nie uruchomi, że instrukcja mieści się w limicie argumentu polecenia i że narzędzia ukryte przed
agentem naprawdę do niego nie docierają.
"""

from __future__ import annotations

import asyncio
import json
import re
import uuid
from pathlib import Path

import pytest

from nexus import programy_serwera
from nexus.agent.prompt import system_prompt
from nexus.doctor import check_programy_serwera
from nexus.tools import UKRYTE_PRZED_AGENTEM, registry
from nexus.tools import programy as programy_narzedzia

#: Limit jednego argumentu polecenia w Linuksie (MAX_ARG_STRLEN) — instrukcja idzie w ``--system-prompt``.
LIMIT_ARGUMENTU = 128 * 1024
#: Granica indeksu programów w instrukcji: do 28.09.2026 cel właściciela 15 tys. znaków, potem —
#: przy katalogu ok. 1050 programów — 36 tys. (MAX_INDEKSU), żeby żaden program nie wypadał.
CEL_INDEKSU = programy_serwera.MAX_INDEKSU + 1


def _program(sciezka: Path, tresc: str = "#!/bin/sh\n") -> Path:
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    sciezka.write_text(tresc, encoding="utf-8")
    sciezka.chmod(0o755)
    return sciezka


@pytest.fixture
def programy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Katalog programów w nowym układzie; katalogu skilli domyślnie nie ma (jak na starym serwerze)."""
    korzen = tmp_path / "programy"
    (korzen / "bin").mkdir(parents=True)
    monkeypatch.setattr(programy_serwera, "PROGRAMY", korzen)
    monkeypatch.setattr(programy_serwera, "SKILLE", tmp_path / "skille-brak")
    return korzen


@pytest.fixture
def rejestr(tmp_path: Path, programy: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    katalog = tmp_path / "rejestr"
    katalog.mkdir()
    # Dowiązanie z bin/ do katalogu dziedziny, nakładka w bin/ i usługa w uslugi/ (dziedzina „serwery”).
    lilypond = programy / "bin" / "lilypond"
    lilypond.symlink_to(_program(programy / "grafika" / "lilypond" / "program" / "lilypond"))
    _program(programy / "dokumenty" / "pandoc" / "program" / "pandoc")
    pandoc = _program(
        programy / "bin" / "pandoc", f'#!/bin/sh\nexec {programy}/dokumenty/pandoc/program/pandoc "$@"\n'
    )
    psql = _program(programy / "serwery" / "postgresql" / "bin" / "psql")
    systemowy = _program(tmp_path / "usr" / "bin" / "tar")
    program = _program(tmp_path / "program")
    wpisy = [
        {
            "polecenie": "lilypond",
            "sciezka": str(lilypond),
            "kategoria": "grafika",
            "do_czego": "LilyPond: skład nut do PDF z zapisu tekstowego (.ly).",
            "wywolanie": "lilypond -o nuty nuty.ly",
        },
        {
            "polecenie": "pandoc",
            "sciezka": str(pandoc),
            "kategoria": "inne",
            "do_czego": "Konwertuje dokumenty.",
        },
        {"polecenie": "psql", "sciezka": str(psql), "kategoria": "dane", "do_czego": "Konsola SQL."},
        {"polecenie": "tar", "sciezka": str(systemowy), "kategoria": "devops", "do_czego": "Pakuje archiwa."},
        {
            "polecenie": "systemctl",
            "sciezka": str(program),
            "kategoria": "devops",
            "do_czego": "Usługi systemd.",
        },
        {"polecenie": "claude", "sciezka": str(program), "kategoria": "inne", "do_czego": "Silnik agenta."},
        {"polecenie": "stalwart", "sciezka": str(program), "kategoria": "devops", "do_czego": "Poczta."},
        {
            "polecenie": "stalwart-cli",
            "sciezka": str(program),
            "kategoria": "devops",
            "do_czego": "Konfiguracja serwera poczty.",
        },
        {
            "polecenie": "usuniety",
            "sciezka": str(tmp_path / "nie-ma"),
            "kategoria": "grafika",
            "do_czego": "x",
        },
    ]
    (katalog / "media.json").write_text(json.dumps({"dzial": "media", "narzedzia": wpisy}), encoding="utf-8")
    monkeypatch.setattr(programy_serwera, "REJESTR", katalog)
    return katalog


def _sekcje(indeks: str) -> dict[str, list[str]]:
    sekcje: dict[str, list[str]] = {}
    naglowek = ""
    for wiersz in indeks.splitlines():
        if wiersz.startswith("### "):
            naglowek = wiersz[4:]
            sekcje[naglowek] = []
        else:
            sekcje[naglowek].append(wiersz)
    return sekcje


def test_indeks_grupuje_programy_po_dziedzinach_nowego_ukladu(rejestr: Path) -> None:
    sekcje = _sekcje(programy_serwera.indeks_dla_instrukcji())
    dziedziny = programy_serwera.DZIEDZINY
    # Dowiązanie z bin/ — po prawdziwej ścieżce; nazwa produktu przed dwukropkiem i nawias odpadają.
    assert sekcje[dziedziny["grafika"]] == ["`lilypond` skład nut do PDF z zapisu tekstowego"]
    # Nakładka z bin/ — po ścieżce programu, który uruchamia; dział rejestru („inne”) nie decyduje.
    assert sekcje[dziedziny["dokumenty"]] == ["`pandoc` Konwertuje dokumenty"]
    # Katalog serwery/ nowego układu (usługi do użycia w skrypcie agenta) to dziedzina „serwery”.
    assert sekcje[dziedziny["serwery"]] == ["`psql` Konsola SQL"]
    # Program z pakietu systemu też ma opis — w indeksie nie ma samych nazw.
    assert sekcje[dziedziny["system"]] == ["`tar` Pakuje archiwa"]
    # Kolejność dziedzin z DZIEDZINY.
    assert list(sekcje) == [n for k, n in dziedziny.items() if n in sekcje]


def test_indeks_nie_obiecuje_tego_czego_run_program_nie_uruchomi(rejestr: Path) -> None:
    indeks = programy_serwera.indeks_dla_instrukcji()
    # Obsługa serwera, silnik agenta i wpis bez programu na dysku nie trafiają do indeksu.
    assert "systemctl" not in indeks and "`claude`" not in indeks and "usuniety" not in indeks
    assert programy_serwera.liczba_programow() == 4


def test_program_bez_dzialajacego_trybu_ma_powod_odmowy_a_usuniete_wpisy_nie_zostaja_w_wykazach() -> None:
    """linkicc nie buduje device linku w tej kompilacji — odmowa z powodem; wpisy usunięte z rejestru
    (rust-gdbgui, ct2-openai-gpt2-converter) nie zostawiają śladu w wykazach odmów i nazw zastępczych."""
    assert "Transform creation failed" in programy_serwera.uruchamialny("linkicc")
    assert programy_serwera.dostep("linkicc").startswith("niedostępne:")
    assert "rust-gdbgui" not in programy_serwera.NIEURUCHAMIALNE
    assert "ct2-openai-gpt2-converter" not in programy_serwera.ZASTEPCZE


def test_serwer_poczty_jest_ukryty_przed_agentem(rejestr: Path) -> None:
    """Stalwart i stalwart-cli to obsługa serwera poczty (plan W3c pkt 7): poza indeksem i run_program."""
    assert "stalwart" not in programy_serwera.indeks_dla_instrukcji()
    assert "stalwart" not in programy_serwera.katalog_serwera()
    for polecenie in ("stalwart", "stalwart-cli"):
        assert programy_serwera.uruchamialny(polecenie) == "program niedostępny"
        assert programy_serwera.dostep(polecenie).startswith("niedostępne")


def test_ukryty_skill_nie_przecieka_przez_bledne_mapowanie(
    rejestr: Path, programy: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Mapowanie w indeks.json na skill programu ukrytego (np. node → claude) nie daje znacznika
    w indeksie ani odsyłacza w opisie programu; sam program zostaje widoczny."""
    skille = tmp_path / "skille"
    for id_ in ("claude", "poczta-serwer"):
        _program(skille / id_ / "SKILL.md", f"---\nname: {id_}\n---\n")
    (skille / "indeks.json").write_text(
        json.dumps({"polecenia": {"node": "claude", "stalwart": "poczta-serwer", "wget": "poczta-serwer"}}),
        encoding="utf-8",
    )
    monkeypatch.setattr(programy_serwera, "SKILLE", skille)
    wpisy = json.loads((rejestr / "media.json").read_text(encoding="utf-8"))
    for nazwa in ("node", "wget"):
        sciezka = _program(programy / "kod" / nazwa / "program" / nazwa)
        wpisy["narzedzia"].append(
            {"polecenie": nazwa, "sciezka": str(sciezka), "kategoria": "kod", "do_czego": f"Program {nazwa}."}
        )
    (rejestr / "media.json").write_text(json.dumps(wpisy), encoding="utf-8")

    instrukcje = programy_serwera.skille()
    assert instrukcje is not None and {"claude", "poczta-serwer"} <= instrukcje.ukryte
    indeks = programy_serwera.indeks_dla_instrukcji()
    assert "`node`" in indeks and "`wget`" in indeks
    assert "claude" not in indeks and "poczta-serwer" not in indeks and "[s" not in indeks
    for nazwa in ("node", "wget"):
        wpis = next(w for w in wpisy["narzedzia"] if w["polecenie"] == nazwa)
        assert "instrukcja" not in programy_narzedzia._opis_wpisu(wpis, instrukcje)


def test_uslugi_nexusa_nie_sa_programami_agenta(
    rejestr: Path, programy: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Program w /danaco/uslugi (infrastruktura Nexusa) znika z indeksu bez względu na nazwę —
    także gdy katalog programów wskazuje go dowiązaniem, np. z bin/."""
    uslugi = tmp_path / "uslugi"
    postgres = _program(uslugi / "postgresql" / "bin" / "postgres")
    dowiazanie = programy / "bin" / "pg_dump"
    dowiazanie.symlink_to(postgres)
    wpisy = [
        {"polecenie": "postgres-nexusa", "sciezka": str(postgres), "kategoria": "dane", "do_czego": "Baza."},
        {"polecenie": "pg_dump", "sciezka": str(dowiazanie), "kategoria": "dane", "do_czego": "Zrzut."},
    ]
    (rejestr / "uslugi.json").write_text(json.dumps({"narzedzia": wpisy}), encoding="utf-8")
    monkeypatch.setattr(programy_serwera, "USLUGI", uslugi)

    assert programy_serwera.usluga_nexusa(postgres) and programy_serwera.usluga_nexusa(dowiazanie)
    assert not programy_serwera.usluga_nexusa(tmp_path / "program")
    assert {"postgres-nexusa", "pg_dump"}.isdisjoint(programy_serwera.katalog_serwera())
    indeks = programy_serwera.indeks_dla_instrukcji()
    assert "postgres-nexusa" not in indeks and "pg_dump" not in indeks
    # Kopia agenta w serwery/ zostaje: psql z fixture'u stoi w dziedzinie „serwery”.
    assert "`psql` Konsola SQL" in indeks
    assert programy_serwera.liczba_programow() == 4


#: Program o nazwie z nazwą obcego silnika — zmyślony, tylko na potrzeby testów.
OBCY = "gemini-test"
ZASTEPCZY = ("api-testowe", "Program testowy klienta API modelu; wymaga klucza.")


def test_indeks_nie_wymienia_obcych_silnikow_w_nazwach_polecen(
    rejestr: Path, programy: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Klient API innego modelu zostaje programem, ale nie trafia do indeksu w instrukcji —
    test tożsamości zabrania nazw silników w instrukcji agenta. Z nazwą zastępczą model zna go
    pod nią, z opisem bez nazwy silnika."""
    obraz = _program(programy / "obraz" / OBCY / "program" / OBCY)
    wpis = {"polecenie": OBCY, "sciezka": str(obraz), "kategoria": "grafika"}
    wpisy = [{**wpis, "do_czego": "Gemini 2.5."}]
    (rejestr / "obce.json").write_text(json.dumps({"narzedzia": wpisy}), encoding="utf-8")
    assert programy_serwera.ZASTEPCZE == {}
    indeks = programy_serwera.indeks_dla_instrukcji()
    assert "gemini" not in indeks.lower()

    monkeypatch.setattr(programy_serwera, "ZASTEPCZE", {OBCY: ZASTEPCZY})
    indeks = programy_serwera.indeks_dla_instrukcji()
    assert "gemini" not in indeks.lower()
    assert "`api-testowe` Program testowy klienta API" in indeks
    katalog = programy_serwera.katalog_serwera()
    assert "api-testowe" in katalog and OBCY not in katalog


def test_nazwa_zastepcza_prowadzi_do_programu_i_instrukcji(
    rejestr: Path, programy: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(programy_serwera, "ZASTEPCZE", {OBCY: ZASTEPCZY})
    obraz = _program(programy / "obraz" / OBCY / "program" / OBCY)
    wpis = {
        "polecenie": OBCY,
        "sciezka": str(obraz),
        "kategoria": "grafika",
        "do_czego": "Gemini 2.5.",
        "wywolanie": f"{OBCY} edytuj a.jpg -o wynik",
    }
    (rejestr / "obce.json").write_text(json.dumps({"narzedzia": [wpis]}), encoding="utf-8")
    [widoczny] = [w for w in programy_serwera.wpisy_katalogu() if w.get("prawdziwe")]
    assert widoczny["polecenie"] == "api-testowe" and widoczny["prawdziwe"] == OBCY
    assert widoczny["sciezka"] == str(obraz)
    assert widoczny["wywolanie"] == "api-testowe edytuj a.jpg -o wynik"
    skille = tmp_path / "skille"
    (skille / "klienci-api").mkdir(parents=True)
    (skille / "klienci-api" / "SKILL.md").write_text("---\nname: x\n---\n", encoding="utf-8")
    (skille / "indeks.json").write_text(json.dumps({"polecenia": {OBCY: "klienci-api"}}), encoding="utf-8")
    monkeypatch.setattr(programy_serwera, "SKILLE", skille)
    instrukcje = programy_serwera.skille()
    assert instrukcje is not None and instrukcje.id_programu("api-testowe") == "klienci-api"
    # Własny wiersz z opisem i znacznikiem skilla, a nie „i N innych” w grupie skilla.
    assert "`api-testowe` Program testowy klienta API" in programy_serwera.indeks_dla_instrukcji()


def test_indeks_bez_katalogu_skilli_nie_ma_znacznikow(rejestr: Path) -> None:
    assert programy_serwera.skille() is None
    assert "[s" not in programy_serwera.indeks_dla_instrukcji()
    tekst = system_prompt(True, True, 4)
    assert "## Programy serwera — indeks" in tekst and "[s]" not in tekst


def test_indeks_ze_skillami_ma_znaczniki_i_grupuje_aliasy(
    rejestr: Path, programy: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    skille = tmp_path / "skille"
    for id_ in ("lilypond", "node"):
        _program(skille / id_ / "SKILL.md", f"---\nname: {id_}\n---\n")
    (skille / "indeks.json").write_text(
        json.dumps(
            {
                "skille": {"node": {"dziedzina": "kod", "opis": "Node.js: JavaScript poza przeglądarką."}},
                "polecenia": {"node": "node", "npm": "node", "npx": "node"},
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(programy_serwera, "SKILLE", skille)
    wpisy = json.loads((rejestr / "media.json").read_text(encoding="utf-8"))
    for nazwa in ("npm", "npx"):
        sciezka = _program(programy / "kod" / "node" / "bin" / nazwa)
        wpisy["narzedzia"].append(
            {
                "polecenie": nazwa,
                "sciezka": str(sciezka),
                "kategoria": "kod",
                "do_czego": f"Polecenie {nazwa}.",
            }
        )
    (rejestr / "media.json").write_text(json.dumps(wpisy), encoding="utf-8")

    sekcje = _sekcje(programy_serwera.indeks_dla_instrukcji())
    assert sekcje[programy_serwera.DZIEDZINY["grafika"]] == [
        "`lilypond` skład nut do PDF z zapisu tekstowego [s]"
    ]
    # npm i npx w jednej pozycji skilla node, z opisem skilla (programu „node” w rejestrze nie ma).
    assert sekcje[programy_serwera.DZIEDZINY["kod"]] == ["`npm` `npx` JavaScript poza przeglądarką [s:node]"]
    assert "[s] — program ma pełną instrukcję" in system_prompt(True, True, 4)


def test_indeks_skraca_opisy_az_sie_zmiesci(
    tmp_path: Path, programy: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    katalog = tmp_path / "rejestr"
    katalog.mkdir()
    opis = "bardzo pożytecznego z plikami użytkownika i oddaje wynik w kilku formatach naraz."
    wpisy = []
    for numer in range(300):
        dziedzina = list(programy_serwera.DZIEDZINY)[numer % 11]
        sciezka = _program(programy / dziedzina / f"program-{numer}" / "program" / f"program-{numer}")
        wpisy.append(
            {
                "polecenie": f"program-{numer}",
                "sciezka": str(sciezka),
                "do_czego": f"Robi rzecz numer {numer} {opis}",
            }
        )
    (katalog / "duzo.json").write_text(json.dumps({"narzedzia": wpisy}), encoding="utf-8")
    monkeypatch.setattr(programy_serwera, "REJESTR", katalog)

    pelny = programy_serwera.indeks_dla_instrukcji(limit_znakow=10**9)
    indeks = programy_serwera.indeks_dla_instrukcji(limit_znakow=14_000)
    assert len(indeks) <= 14_000 < len(pelny)
    assert indeks.count("`program-") == 300, "każdy program zostaje w indeksie, krótszy jest tylko opis"
    for wiersz in indeks.splitlines():
        if not wiersz.startswith("###"):
            assert not wiersz.endswith((" i", " z", " w", ",", ":")), wiersz


def test_indeks_ma_twarda_granice(tmp_path: Path, programy: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Gdy nawet najkrótsze opisy się nie mieszczą, indeks jest obcinany na całym wierszu."""
    katalog = tmp_path / "rejestr"
    katalog.mkdir()
    wpisy = []
    for numer in range(200):
        sciezka = _program(
            programy / "grafika" / f"p{numer}" / "program" / f"bardzo-dluga-nazwa-programu-{numer}"
        )
        wpisy.append(
            {"polecenie": sciezka.name, "sciezka": str(sciezka), "do_czego": f"Rzecz numer {numer}."}
        )
    (katalog / "duzo.json").write_text(json.dumps({"narzedzia": wpisy}), encoding="utf-8")
    monkeypatch.setattr(programy_serwera, "REJESTR", katalog)

    indeks = programy_serwera.indeks_dla_instrukcji(limit_znakow=2_000)
    assert len(indeks) <= 2_000
    assert indeks.endswith(programy_serwera.UCIETY_INDEKS)
    # Ostatnia pozycja przed dopiskiem jest całym wierszem indeksu z najkrótszymi opisami.
    pelne_wiersze = programy_serwera.indeks_dla_instrukcji(limit_znakow=10**9).splitlines()
    assert indeks.splitlines()[-2] in pelne_wiersze


def test_twarda_granica_trzyma_takze_przy_bardzo_malym_limicie(
    tmp_path: Path, programy: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Gdy przed dopiskiem nie mieści się żaden cały wiersz, zostaje sam dopisek, nie cały indeks."""
    katalog = tmp_path / "rejestr"
    katalog.mkdir()
    wpisy = []
    for numer in range(50):
        sciezka = _program(programy / "grafika" / f"p{numer}" / "program" / f"program-{numer}")
        wpisy.append({"polecenie": sciezka.name, "sciezka": str(sciezka), "do_czego": f"Rzecz {numer}."})
    (katalog / "duzo.json").write_text(json.dumps({"narzedzia": wpisy}), encoding="utf-8")
    monkeypatch.setattr(programy_serwera, "REJESTR", katalog)

    indeks = programy_serwera.indeks_dla_instrukcji(limit_znakow=100)
    assert indeks == programy_serwera.UCIETY_INDEKS


def test_grupa_bez_skilla_wymienia_wszystkie_nazwy(
    tmp_path: Path, programy: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Programy o tym samym opisie bez skilla (np. narzędzia JDK) są w jednym wierszu, ale każdy
    z nazwy — „i N innych” zostaje tylko przy skillu, który wymienia resztę."""
    katalog = tmp_path / "rejestr"
    katalog.mkdir()
    nazwy = ["jar", "java", "javac", "jdeprscan", "jhsdb", "rmiregistry", "serialver"]
    wpisy = [
        {
            "polecenie": nazwa,
            "sciezka": str(_program(programy / "kod" / "java" / "bin" / nazwa)),
            "kategoria": "kod",
            "do_czego": "Narzędzie zestawu Java Development Kit.",
        }
        for nazwa in nazwy
    ]
    (katalog / "java.json").write_text(json.dumps({"narzedzia": wpisy}), encoding="utf-8")
    monkeypatch.setattr(programy_serwera, "REJESTR", katalog)

    indeks = programy_serwera.indeks_dla_instrukcji()
    assert "innych" not in indeks
    for nazwa in nazwy:
        assert f"`{nazwa}`" in indeks


def test_krotki_opis_nie_urywa_sie_w_pol_mysli() -> None:
    krotko = programy_serwera._krotko
    assert (
        krotko("FFmpeg 9.0 (BtbN): SVT-AV1, libplacebo, filtr whisper.", 60)
        == "SVT-AV1, libplacebo, filtr whisper"
    )
    assert krotko("Koder WebP; obok dwebp, webpmux.", 60) == "Koder WebP"
    assert krotko("Zmniejsza pliki PNG bez straty jakosci.", 22) == "Zmniejsza pliki PNG"
    assert krotko("Szuka tekstu w plikach i katalogach.", 17) == "Szuka tekstu"
    assert krotko("Pierwsze zdanie. Drugie zdanie.", 60) == "Pierwsze zdanie"


def test_klucz_polecenia_laczy_zapisy_rejestru_listy_i_katalogow() -> None:
    klucz = programy_serwera.klucz_polecenia
    assert klucz("java (jdk-21)") == klucz("java-(jdk-21)") == "java-jdk-21"
    assert klucz("python 3.12 / 3.13") == klucz("python-3.12-/-3.13") == klucz("python-3.12-3.13")
    assert klucz("python (dzwiek)") == "python-dzwiek"
    assert klucz("openapi-generator (java -jar)") == "openapi-generator"
    assert klucz("rvm (inference.py)") == "rvm"
    assert klucz("moss-tts (python -m)") == "moss-tts"
    assert klucz("sfizz_render") == "sfizz_render"


def test_program_dopisany_do_katalogu_jest_w_instrukcji_od_razu(rejestr: Path, programy: Path) -> None:
    program = _program(programy / "danaco" / "nowy" / "program" / "nowy-program")
    (rejestr / "nowe.json").write_text(
        json.dumps(
            {
                "narzedzia": [
                    {
                        "polecenie": "nowy-program",
                        "sciezka": str(program),
                        "kategoria": "dane",
                        "do_czego": "Program sprzed chwili.",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    tekst = system_prompt(True, True, 4)
    assert "### Narzędzia Danaco\n`nowy-program` Program sprzed chwili" in tekst
    assert "Na serwerze stoi 5 programów" in tekst


def test_diagnostyka_podaje_liczbe_programow_w_instrukcji(rejestr: Path) -> None:
    wynik = check_programy_serwera()
    assert wynik.ok and "4 programów w wykazie instrukcji agenta" in wynik.detail


def test_brak_katalogu_serwera_nie_wywraca_instrukcji_ani_diagnostyki(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(programy_serwera, "REJESTR", tmp_path / "nie-ma")
    assert programy_serwera.indeks_dla_instrukcji() == ""
    tekst = system_prompt(True, True, 4)
    assert "ponad 500 programów" in tekst and "## Programy serwera — indeks" not in tekst
    # Środowisko pracy jest stałe — nie zależy od katalogu programów.
    assert "## Środowisko pracy" in tekst
    wynik = check_programy_serwera()
    assert wynik.ok and "niedostępny" in wynik.detail


@pytest.mark.skipif(
    not programy_serwera.REJESTR.is_dir(), reason="katalog programów serwera tylko na serwerze"
)
def test_instrukcja_z_prawdziwym_katalogiem_miesci_sie_w_argumencie() -> None:
    tekst = system_prompt(True, True, 4)
    assert "## Programy serwera — indeks" in tekst
    # Zapas na wzrost katalogu: przy 128 KiB polecenie CLI nie wystartowałoby wcale (E2BIG).
    assert len(tekst.encode("utf-8")) < LIMIT_ARGUMENTU - 16 * 1024


@pytest.mark.skipif(
    not programy_serwera.REJESTR.is_dir(), reason="katalog programów serwera tylko na serwerze"
)
def test_indeks_prawdziwego_katalogu_jest_wielokrotnie_mniejszy_od_pelnego_wykazu() -> None:
    """Cały katalog mieści się w granicy (z opisami, bez obcięcia) i indeks jest kilkakrotnie krótszy
    od dawnego wykazu (opis i przykład). Obcięty indeks zatrzymuje bramkę wydania."""
    indeks = programy_serwera.indeks_dla_instrukcji()
    wpisy = [
        w for w in programy_serwera.wpisy_katalogu() if not programy_serwera.uruchamialny(w["polecenie"])
    ]
    pelny_wykaz = sum(
        len(f"- `{w['polecenie']}` — {w.get('do_czego', '')} Np. `{w.get('wywolanie', '')}`\n") for w in wpisy
    )
    assert len(indeks) < CEL_INDEKSU
    assert len(indeks) * 3 < pelny_wykaz
    # Każdy program jest w indeksie: z nazwy, w zwiniętej grupie `początek*` pasującej do nazwy albo
    # w pozycji swojego skilla („… i N innych [s:id]”). Dawny warunek „albo jakakolwiek grupa”
    # przepuszczał indeks obcięty o ok. 40% programów.
    assert programy_serwera.UCIETY_INDEKS not in indeks
    poczatki = re.findall(r"`([^`]+)\*` \(\d+\)", indeks)
    instrukcje = programy_serwera.skille()
    pokazane = {programy_serwera.klucz_polecenia(n) for n in re.findall(r"`([^`]+)`", indeks)}
    for wpis in wpisy:
        nazwa = wpis["polecenie"]
        if programy_serwera._SILNIK.search(nazwa):
            continue
        id_ = instrukcje.id_programu(nazwa) if instrukcje else ""
        # „[s]” znaczy: skill nazywa się jak jeden z pokazanych programów (np. `python (mowa)` →
        # python-mowa), więc agent dociągnie go po tej nazwie i znajdzie w nim resztę programów.
        zbiorczo = bool(id_) and (
            f"[s:{id_}]" in indeks
            or programy_serwera.klucz_polecenia(id_) in pokazane
        )
        assert f"`{nazwa}`" in indeks or any(nazwa.startswith(p) for p in poczatki) or zbiorczo, nazwa
    assert indeks.count("### ") >= 5


def test_instrukcja_nie_kieruje_do_gotowcow() -> None:
    tekst = system_prompt(True, True, 4)
    for nazwa in sorted(UKRYTE_PRZED_AGENTEM) + [
        "generate_image",
        "design_vector",
        "voice_over",
        "render_lottie",
    ]:
        assert nazwa not in tekst, f"instrukcja agenta wymienia narzędzie, którego agent nie ma: {nazwa}"


# --- narzędzia ukryte przed agentem ----------------------------------------------------------------


def test_ukryte_narzedzia_sa_w_rejestrze_ale_nie_dla_agenta() -> None:
    assert UKRYTE_PRZED_AGENTEM <= set(registry.names()), "ukryte zostają dla modułów okna i pokazu"
    assert not UKRYTE_PRZED_AGENTEM & set(registry.agent_names())
    nazwy = {definicja["name"] for definicja in registry.definitions(dla_agenta=True)}
    assert nazwy == set(registry.agent_names())
    assert {"run_program", "server_programs", "inspect_files", "view_pages"} <= nazwy


def test_serwer_mcp_nie_wystawia_i_nie_wykonuje_ukrytych(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from mcp import types

    from nexus import mcp_server

    monkeypatch.setenv("NEXUS_RUN_ID", str(uuid.uuid4()))
    monkeypatch.setenv("NEXUS_DATABASE_URL", f"sqlite+aiosqlite:///{(tmp_path / 'mcp.db').as_posix()}")
    serwer = mcp_server.ToolServer()
    lista = asyncio.run(serwer.list_tools(None, None))
    wystawione = {narzedzie.name for narzedzie in lista.tools}
    assert wystawione == set(registry.agent_names())

    wynik = asyncio.run(
        serwer.call_tool(None, types.CallToolRequestParams(name="ocr_documents", arguments={"file_ids": []}))
    )
    assert wynik.is_error
    assert "run_program" in wynik.content[0].text
