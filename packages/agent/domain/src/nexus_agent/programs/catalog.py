"""Programy serwera a agent: katalog ``/danaco/programy`` i droga do każdego programu.

Na serwerze stoi ponad 500 programów. Agent, który widzi tylko programy z własnym narzędziem
w ``nexus.tools``, nie wie o reszcie — odpowiada wtedy, że czegoś nie umie (np. tworzyć muzyki),
choć program do tego stoi na serwerze. Dlatego Nexus ma do użycia wszystkie programy serwera,
a agent nie dostaje gotowców robiących pracę za model: programy zna z instrukcji i sam z nich
korzysta przez ``run_program``.

Pełny wykaz z opisem i przykładem każdego programu zajmowałby w instrukcji ok. 54 tys. znaków,
więc instrukcja ma zwięzły indeks według dziedzin układu
``/danaco/programy`` (``indeks_dla_instrukcji``): nazwa, kilka słów opisu i znacznik pełnej
instrukcji programu (skilla z ``katalog/skille``), którą agent dociąga narzędziem
``program_instrukcja`` dopiero wtedy, gdy chce programu użyć.

Indeks powstaje z katalogu serwera (``katalog/rejestr/*.json``) przy każdym zadaniu, więc program
dopisany do katalogu agent widzi od razu — bez przeglądu i bez zmian w kodzie Nexusa.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nexus import sciezki_programow

REJESTR = Path(os.environ.get("NEXUS_REJESTR_PROGRAMOW", "/danaco/programy/katalog/rejestr"))
#: Instrukcje programów (skille): ``<id>/SKILL.md`` z ``references/`` i ``scripts/`` oraz mapa
#: polecenie → id w ``indeks.json`` (``deploy/serwer/indeks-skilli.py``). Na starym serwerze
#: katalogu nie ma — indeks instrukcji nie ma wtedy znaczników, a narzędzie mówi to wprost.
SKILLE = Path(os.environ.get("NEXUS_SKILLE_PROGRAMOW", "/danaco/programy/katalog/skille"))
INDEKS_SKILLI = "indeks.json"
#: Katalog programów serwera — rozpoznawanie dziedziny programu po jego ścieżce.
PROGRAMY = sciezki_programow.PROGRAMY
NAZWY_DZIALOW = {
    "kod": "kod i języki",
    "web": "strony i aplikacje",
    "tresci": "treści i język",
    "grafika": "grafika, dźwięk, wideo, 3D",
    "testy": "testy i przeglądarki",
    "bezpieczenstwo": "bezpieczeństwo",
    "dane": "dane i dokumenty",
    "devops": "system",
    "inne": "inne",
}

#: Programy, których agent nie widzi w spisie i nie uruchamia: silnik samego agenta
#: (jego nazwa nie wychodzi do użytkownika), obsługa kosza serwera i serwer poczty Stalwart
#: z jego narzędziem administracyjnym — to obsługa serwera, nie narzędzie do pracy użytkownika.
UKRYTE = frozenset({"claude", "danaco-kosz-fuse", "kosz-fuse (zrodlo)", "stalwart", "stalwart-cli"})

#: Programy, których nazwa zawiera nazwę innego silnika modeli, pod nazwą zastępczą: zasada
#: tożsamości nie dopuszcza takich nazw do instrukcji agenta, a bez nazwy w indeksie model o programie
#: nie wiedział. Nazwa zastępcza z opisem bez nazw silników zastępuje prawdziwą w wykazie, indeksie
#: i u ``program_instrukcja``, a ``run_program`` wystawia ją w piaskownicy jako dowiązanie.
ZASTEPCZE: dict[str, tuple[str, str]] = {
    "gemini-obraz": (
        "obraz-api-google",
        "Generowanie i edycja obrazu opisem przez API Google (Flash Image, Imagen 4): łączenie zdjęć, "
        "spójność postaci; wymaga klucza.",
    ),
    "openai-obraz": (
        "obraz-api-gpt-image",
        "Generowanie i edycja obrazu według polecenia (gpt-image-1): przezroczyste tło, tekst w obrazie; "
        "wymaga klucza.",
    ),
}

#: Usługi, na których działa sam Nexus: nie są narzędziami agenta, więc wpis katalogu
#: z programem w tym katalogu — wprost albo przez dowiązanie — pomijamy bez względu na nazwę.
USLUGI = sciezki_programow.USLUGI

#: Programy, których ``run_program`` nie uruchamia, z powodem dla modelu. Usługi (postgres,
#: qdrant, valkey) są dozwolone — skrypt uruchamia je w tle i używa w tym samym wywołaniu;
#: tu zostaje obsługa samego serwera i programy wyłącznie okienkowe bez trybu wsadowego.
NIEURUCHAMIALNE: dict[str, str] = {
    **dict.fromkeys(
        ("docker", "systemctl", "mount", "logrotate"),
        "obsługa samego serwera — w piaskownicy nie ma czego obsłużyć",
    ),
    **dict.fromkeys(
        ("htop", "audacity", "kdenlive", "shotcut"),
        "program wyłącznie interaktywny — użyj wsadowego z tej samej dziedziny "
        "(top -b, melt dla projektów Kdenlive i Shotcut, sox i środowisko srodowiska/dzwiek dla dźwięku)",
    ),
    # jconsole działa na serwerze: nakładka bin/jconsole sama zakłada wirtualny ekran (xvfb-run -a),
    # a próba w rejestrze czeka na prawdziwe okno. W piaskownicy run_program Xvfb działa, ale JDK 21
    # leży w /danaco/uslugi, którego piaskownica nie montuje (dowiązanie kod/java/jdk-21 jest tam
    # zerwane, jcmd też nie istnieje) — dlatego odmowa dotyczy JDK, nie ekranu.
    "jconsole": (
        "okno JMX działa na serwerze przez nakładkę bin/jconsole na wirtualnym ekranie, ale JDK 21 "
        "leży w /danaco/uslugi, którego piaskownica run_program nie montuje"
    ),
    "ssh": "program sieciowy — piaskownica nie ma sieci",
    "linkicc": (
        "budowa device linku kończy się błędem „Transform creation failed” (także przykład z pomocy) — "
        "do konwersji kolorów użyj transicc, tificc lub jpgicc"
    ),
}


def usluga_nexusa(sciezka: str | os.PathLike[str]) -> bool:
    """Program z katalogu usług samego Nexusa (``USLUGI``), także przez dowiązanie symboliczne."""
    return Path(os.path.realpath(sciezka)).is_relative_to(os.path.realpath(USLUGI))


def uruchamialny(polecenie: str) -> str:
    """Pusty napis, gdy ``run_program`` może uruchomić program; inaczej powód odmowy."""
    if polecenie in UKRYTE:
        return "program niedostępny"
    return NIEURUCHAMIALNE.get(polecenie, "")


def dostep(polecenie: str) -> str:
    """Jak agent sięga po program: ``run_program`` albo powód, że wcale."""
    powod = uruchamialny(polecenie)
    return f"niedostępne: {powod}" if powod else "run_program"


def wpisy_katalogu(rejestr: Path | None = None) -> list[dict[str, Any]]:
    """Wpisy katalogu serwera, których program istnieje na dysku — bez ukrytych, bez usług
    samego Nexusa (``USLUGI``) i bez powtórzeń.

    Wpis bez programu na dysku pomija też generator indeksu serwera — to nieaktualny wpis,
    a nie coś, czego agent mógłby użyć.
    """
    rejestr = rejestr or REJESTR
    if not rejestr.is_dir():
        raise FileNotFoundError(f"nie ma katalogu {rejestr}")
    wpisy: dict[str, dict[str, Any]] = {}
    for plik in sorted(rejestr.glob("*.json")):
        try:
            dane = json.loads(plik.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for wpis in dane.get("narzedzia", []) if isinstance(dane, dict) else []:
            polecenie, sciezka = wpis.get("polecenie"), wpis.get("sciezka")
            if not polecenie or not sciezka or polecenie in UKRYTE or not Path(sciezka).exists():
                continue
            if usluga_nexusa(sciezka):
                continue
            # Ta sama nazwa bywa w katalogu dwa razy (uruchamiacz i plik .jar): wygrywa wykonywalny.
            obecny = wpisy.get(polecenie)
            if obecny is None or (not os.access(obecny["sciezka"], os.X_OK) and os.access(sciezka, os.X_OK)):
                wpisy[polecenie] = {**wpis, "kategoria": wpis.get("kategoria") or "inne"}
    return [_zastepczy(wpis) for wpis in wpisy.values()]


def _zastepczy(wpis: dict[str, Any]) -> dict[str, Any]:
    """Wpis pod nazwą zastępczą (``ZASTEPCZE``); ``prawdziwe`` zachowuje nazwę z katalogu."""
    prawdziwe = wpis["polecenie"]
    if prawdziwe not in ZASTEPCZE:
        return wpis
    nazwa, opis = ZASTEPCZE[prawdziwe]
    zmieniony = {**wpis, "polecenie": nazwa, "prawdziwe": prawdziwe, "do_czego": opis}
    if wpis.get("wywolanie"):
        zmieniony["wywolanie"] = str(wpis["wywolanie"]).replace(prawdziwe, nazwa)
    return zmieniony


def katalog_serwera(rejestr: Path | None = None) -> dict[str, str]:
    """Polecenia katalogu serwera z programem na dysku: polecenie → kategoria."""
    return {wpis["polecenie"]: wpis["kategoria"] for wpis in wpisy_katalogu(rejestr)}


# --- instrukcje programów (skille) -----------------------------------------------------------------

#: Nazwa katalogu skilla — jedyna postać, pod którą narzędzie sięga na dysk.
NAZWA_SKILLA = re.compile(r"^[a-z0-9][a-z0-9_.+-]{0,99}$")


def klucz_polecenia(nazwa: str) -> str:
    """Nazwa programu do porównań między rejestrem, listą skilli i katalogami skilli.

    Rejestr pisze „java (jdk-21)” i „python 3.12 / 3.13”, lista skilli „java-(jdk-21)”, a katalog
    skilla „python-3.12-3.13” — po sprowadzeniu do tej postaci nazwy się spotykają.
    """
    # Dopisek o sposobie wywołania („moss-tts (python -m)”, „rvm (inference.py)”) nie należy do nazwy.
    nazwa = re.sub(r"\s*\((?:java -jar|python -m|[\w.-]+\.py)\)$", "", str(nazwa).strip().lower())
    return re.sub(r"[^a-z0-9_.+]+", "-", nazwa).strip("-")


@dataclass(frozen=True)
class Skille:
    """Instrukcje programów na dysku: polecenie (``klucz_polecenia``) → id, id → dziedzina i opis."""

    katalog: Path
    polecenia: dict[str, str]
    dziedziny: dict[str, str]
    opisy: dict[str, str]
    #: Id skilli programów z ``UKRYTE`` — ``id_programu`` ich nie zwraca, więc nie trafiają do
    #: indeksu ani do opisu programu, nawet przy błędnym mapowaniu w ``indeks.json``.
    ukryte: frozenset[str] = frozenset()

    def id_programu(self, polecenie: str) -> str:
        return self.polecenia.get(klucz_polecenia(polecenie), "")


def skille(katalog: Path | None = None) -> Skille | None:
    """Instrukcje programów z ``indeks.json`` i nazw katalogów; ``None``, gdy katalogu nie ma.

    Czyta tylko indeks i nazwy katalogów z ``SKILL.md`` — instrukcja agenta powstaje przy każdym
    zadaniu, a treść skilla dociąga dopiero narzędzie ``program_instrukcja``. Katalog skilla
    bez wpisu w indeksie odpowiada programowi o tej samej nazwie.
    """
    katalog = katalog or SKILLE
    try:
        korzen = katalog.resolve()
        obecne = {
            sciezka.name
            for sciezka in katalog.iterdir()
            if NAZWA_SKILLA.match(sciezka.name)
            and sciezka.resolve().is_relative_to(korzen)
            and (sciezka / "SKILL.md").is_file()
        }
    except OSError:
        return None
    try:
        dane = json.loads((katalog / INDEKS_SKILLI).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dane = {}
    if not isinstance(dane, dict):
        dane = {}
    dziedziny: dict[str, str] = {}
    opisy: dict[str, str] = {}
    wpisy = dane.get("skille")
    for id_, opis in (wpisy if isinstance(wpisy, dict) else {}).items():
        if id_ not in obecne or not isinstance(opis, dict):
            continue
        if str(opis.get("dziedzina")) in DZIEDZINY:
            dziedziny[id_] = str(opis["dziedzina"])
        opisy[id_] = str(opis.get("opis") or "")
    polecenia: dict[str, str] = {}
    mapa = dane.get("polecenia")
    for polecenie, id_ in (mapa if isinstance(mapa, dict) else {}).items():
        if isinstance(id_, str) and id_ in obecne:
            polecenia[klucz_polecenia(polecenie)] = id_
    for id_ in obecne:
        polecenia.setdefault(klucz_polecenia(id_), id_)
    for prawdziwe, (nazwa, _opis) in ZASTEPCZE.items():
        if klucz_polecenia(prawdziwe) in polecenia:
            polecenia.setdefault(klucz_polecenia(nazwa), polecenia[klucz_polecenia(prawdziwe)])
    klucze_ukryte = {klucz_polecenia(nazwa) for nazwa in UKRYTE}
    ukryte = frozenset(klucze_ukryte | {polecenia[klucz] for klucz in klucze_ukryte if klucz in polecenia})
    polecenia = {klucz: id_ for klucz, id_ in polecenia.items() if klucz not in ukryte and id_ not in ukryte}
    return Skille(katalog, polecenia, dziedziny, opisy, ukryte)


# --- indeks programów do instrukcji agenta ---------------------------------------------------------

#: Dziedziny indeksu w kolejności wyświetlania — najpierw to, o co użytkownicy proszą najczęściej.
#: Klucze to katalogi nowego układu ``/danaco/programy``; ``system`` zbiera programy z pakietów
#: systemu (powłoka, archiwa, sieć, dane tekstowe), które w tym układzie nie mają katalogu.
DZIEDZINY = {
    "obraz": "Obraz z AI: generowanie, tło, powiększanie, twarze",
    "grafika": "Grafika, zdjęcia, skład, kroje, diagramy",
    "wideo": "Wideo",
    "dzwiek": "Dźwięk, muzyka, lektor, transkrypcja",
    "3d": "3D i CAD",
    "dokumenty": "Dokumenty, PDF, OCR, język",
    "web": "Strony, przeglądarki, aplikacje",
    "kod": "Kod i języki",
    "bezpieczenstwo": "Bezpieczeństwo kodu",
    "serwery": "Serwery i bazy — uruchamiasz w tle w tym samym skrypcie",
    "danaco": "Narzędzia Danaco",
    "system": "System, powłoka, dane",
}
#: Dział rejestru → dziedzina, gdy nie zdradza jej ani skill, ani ścieżka programu
#: (programy z pakietów systemu i spoza katalogów dziedzin).
DZIEDZINA_DZIALU = {
    "kod": "kod",
    "testy": "kod",
    "web": "web",
    "bezpieczenstwo": "bezpieczenstwo",
    "tresci": "dokumenty",
    "grafika": "grafika",
    "dane": "system",
    "devops": "system",
    "inne": "system",
}
#: Górna granica indeksu w instrukcji (znaki). Opisy skracają się, aż indeks się zmieści.
# Przy katalogu ok. 1050 programów i granicy 14 000 nie mieściły się nawet najkrótsze opisy
# i ok. 40% programów wypadało z instrukcji, stąd 42 000.
# Opisów nie usuwa się nigdy (każdy program, także z pakietów systemu i środowisk
# Pythona, ma w indeksie opis); 42 000 mieści opisy ok. 34 znaków. Gdy katalog przerośnie granicę,
# test prawdziwego katalogu zatrzymuje bramkę wydania i granicę trzeba podnieść (daleko do limitu
# argumentu CLI).
MAX_INDEKSU = 42_000
#: Ostatni wiersz indeksu obciętego do ``MAX_INDEKSU`` (katalog nie mieści się nawet z najkrótszymi opisami).
UCIETY_INDEKS = "… (indeks ucięty — pozostałe programy znajdziesz przez server_programs)"
#: Kolejne długości opisu programu w indeksie, od najdłuższej.
DLUGOSCI_OPISU = (48, 40, 34, 30, 26, 22, 18)
#: Słowa, na których skrócony opis nie może się kończyć.
_ZAWIESZONE = frozenset(
    "i z ze w we do na o od po pod nad za u dla bez przez przy obok poza miedzy między wedlug według "
    "jako czy oraz albo lub a nie takze także - – — +".split()
)


def _dziedzina_katalogu(wzgledna: str) -> str:
    """Dziedzina ścieżki względem ``PROGRAMY``: pierwszy katalog ścieżki."""
    pierwszy = wzgledna.split("/", 1)[0]
    if pierwszy in DZIEDZINY and pierwszy != "system":
        return pierwszy
    return ""


def _dziedzina_sciezki(sciezka: str) -> str:
    """Dziedzina programu po jego prawdziwej ścieżce; nakładkę z ``bin/`` zdradza jej treść."""
    korzen = os.path.realpath(PROGRAMY)
    prawdziwa = Path(os.path.realpath(sciezka))
    if not prawdziwa.is_relative_to(korzen):
        return ""
    wzgledna = prawdziwa.relative_to(korzen).as_posix()
    dziedzina = _dziedzina_katalogu(wzgledna)
    if dziedzina or not wzgledna.startswith("bin/"):
        return dziedzina
    try:
        with prawdziwa.open("rb") as plik:
            poczatek = plik.read(4096).decode("utf-8", errors="ignore")
    except OSError:
        return ""
    wzor = re.compile(re.escape(str(PROGRAMY)) + r"/([\w.+-]+(?:/[\w.+-]+)*)")
    for trafienie in wzor.finditer(poczatek):
        if dziedzina := _dziedzina_katalogu(trafienie.group(1)):
            return dziedzina
    return ""


def dziedzina(wpis: dict[str, Any], instrukcje: Skille | None = None) -> str:
    """Dziedzina programu w indeksie: pole rejestru, katalog skilla, ścieżka, a na końcu dział."""
    jawna = str(wpis.get("dziedzina") or "")
    if jawna in DZIEDZINY:
        return jawna
    if instrukcje is not None:
        id_ = instrukcje.id_programu(wpis["polecenie"])
        if id_ in instrukcje.dziedziny:
            return instrukcje.dziedziny[id_]
    return _dziedzina_sciezki(str(wpis.get("sciezka") or "")) or DZIEDZINA_DZIALU.get(
        str(wpis.get("kategoria")), "system"
    )


def _krotko(tekst: str, limit: int) -> str:
    """Kilka pierwszych słów opisu: pierwsze zdanie, bez nawiasów i nazwy produktu przed „:”."""
    tekst = " ".join(str(tekst or "").split())
    while (bez_nawiasow := re.sub(r"\s*\([^()]*\)", "", tekst)) != tekst:
        tekst = bez_nawiasow
    tekst = re.split(r"(?<=\w)\.\s|;", tekst, maxsplit=1)[0].rstrip(" .")
    glowa = re.match(r"^([^:]{1,30}?)(?::| - | — | – )\s*(\S.*)$", tekst)
    if glowa and len(glowa.group(1).split()) <= 4:
        tekst = glowa.group(2)
    if len(tekst) > limit:
        slowa = tekst[: limit + 1].split()
        if len(tekst) > limit and not tekst[limit].isspace():
            slowa = slowa[:-1] or [tekst[:limit]]
        while len(slowa) > 1 and (slowa[-1].lower() in _ZAWIESZONE or slowa[-1].endswith(("(", ":"))):
            slowa.pop()
        tekst = " ".join(slowa).rstrip(",;:—–- ")
    return tekst


def _grupy(wpisy: list[dict[str, Any]], instrukcje: Skille | None) -> dict[str, list[dict[str, Any]]]:
    """Programy do indeksu według dziedzin; aliasy (ten sam skill, ten sam opis) w jednej pozycji."""
    dziedziny: dict[str, dict[tuple[str, str], dict[str, Any]]] = {}
    for wpis in wpisy:
        polecenie = wpis["polecenie"]
        if uruchamialny(polecenie):
            continue
        id_ = instrukcje.id_programu(polecenie) if instrukcje else ""
        opis = str(wpis.get("krotko") or wpis.get("do_czego") or "")
        if wpis.get("prawdziwe"):
            # Nazwa zastępcza stoi we własnym wierszu: w grupie skilla znikałaby za „i N innych”,
            # a treść skilla zna program tylko pod prawdziwą nazwą.
            klucz = ("zastepczy", polecenie)
        elif id_:
            klucz = ("skill", id_)
        else:
            klucz = ("opis", _krotko(opis, 200).lower() or polecenie)
        grupa = dziedziny.setdefault(dziedzina(wpis, instrukcje), {}).setdefault(
            klucz, {"nazwy": [], "skill": id_, "opis": opis}
        )
        grupa["nazwy"].append(polecenie)
        # Opis grupy skilla: program o nazwie skilla (``node`` dla npm i npx), a gdy takiego nie ma,
        # a programów jest kilka — opis samego skilla (jeden program opisuje się sam).
        if id_ and klucz_polecenia(polecenie) == klucz_polecenia(id_):
            grupa["wlasny"] = opis
    for grupy in dziedziny.values():
        for grupa in grupy.values():
            if grupa["skill"]:
                zapasowy = instrukcje.opisy.get(grupa["skill"], "") if instrukcje else ""
                grupa["opis"] = (
                    grupa.get("wlasny") or (grupa["opis"] if len(grupa["nazwy"]) == 1 else "") or zapasowy
                )
    return {
        klucz: sorted(
            grupy.values(), key=lambda g: min(nazwa.lower() for nazwa in g["nazwy"])
        )
        for klucz, grupy in dziedziny.items()
    }


#: Nazwy silników modeli (własnego i obcych), których instrukcja agenta nie wymienia — także
#: w nazwach poleceń programów (np. klient API innego modelu). Znany taki program ma nazwę
#: zastępczą (``ZASTEPCZE``); nowy, jeszcze bez niej, nie trafia do indeksu w instrukcji.
_SILNIK = re.compile(r"claude|anthropic|chatgpt|openai|gemini|deepseek|opus 5|sonnet 5", re.IGNORECASE)


def _zwin(nazwy: list[str]) -> list[str]:
    """Nazwy grupy bez skilla: co najmniej trzy o wspólnym początku (3+ znaki) jako `początek*` (liczba)."""
    wynik: list[str] = []
    seria: list[str] = []

    def zamknij() -> None:
        if len(seria) >= 3:
            wynik.append(f"`{os.path.commonprefix(seria)}*` ({len(seria)})")
        else:
            wynik.extend(f"`{nazwa}`" for nazwa in seria)

    for nazwa in sorted(nazwy, key=str.lower):
        if seria and len(os.path.commonprefix([*seria, nazwa])) < 3:
            zamknij()
            seria = []
        seria.append(nazwa)
    zamknij()
    return wynik


def _pozycja(grupa: dict[str, Any], limit: int) -> str:
    """Jeden wiersz indeksu: nazwy (aliasy zwinięte), kilka słów opisu, znacznik instrukcji."""
    nazwy = sorted({nazwa for nazwa in grupa["nazwy"] if not _SILNIK.search(nazwa)}, key=str.lower)
    if not nazwy:
        return ""
    skill = grupa["skill"]
    if len(nazwy) > 3:
        wspolny = os.path.commonprefix(nazwy)
        if len(wspolny) >= 3:
            pokaz = f"`{wspolny}*` ({len(nazwy)})"
        elif not skill:
            # Bez skilla pozostałych nazw nie ma gdzie sprawdzić — w wierszu są wszystkie
            # (zwinięte po wspólnych początkach), inaczej np. narzędzia JDK znikały za „i N innych”.
            pokaz = " ".join(_zwin(nazwy))
        else:
            wybrane = sorted(
                nazwy, key=lambda n: (klucz_polecenia(n) != klucz_polecenia(skill), len(n), n.lower())
            )
            pokaz = " ".join(f"`{nazwa}`" for nazwa in wybrane[:3]) + f" i {len(nazwy) - 3} innych"
    else:
        pokaz = " ".join(f"`{nazwa}`" for nazwa in nazwy)
    opis = _krotko(grupa["opis"], limit)
    # Nazwa silnika agenta nie trafia do instrukcji, nawet z opisu programu albo skilla.
    wiersz = f"{pokaz} {'' if _SILNIK.search(opis) else opis}".rstrip()
    if skill:
        wlasny = any(klucz_polecenia(nazwa) == klucz_polecenia(skill) for nazwa in nazwy)
        wiersz += " [s]" if wlasny else f" [s:{skill}]"
    return wiersz


def indeks_dla_instrukcji(
    rejestr: Path | None = None, katalog_skilli: Path | None = None, limit_znakow: int = MAX_INDEKSU
) -> str:
    """Zwięzły indeks programów do instrukcji agenta: dziedzina, nazwa, kilka słów, znacznik skilla.

    Pomija programy, których ``run_program`` nie uruchamia (``NIEURUCHAMIALNE``) — w indeksie
    byłyby obietnicą bez pokrycia. Opisy skracają się, aż indeks zmieści się w ``limit_znakow``.
    Pusty napis, gdy katalogu serwera nie ma.
    """
    try:
        wpisy = wpisy_katalogu(rejestr)
    except FileNotFoundError:
        return ""
    grupy = _grupy(wpisy, skille(katalog_skilli))
    indeks = ""
    for dlugosc in DLUGOSCI_OPISU:
        czesci: list[str] = []
        for klucz, naglowek in DZIEDZINY.items():
            if grupy.get(klucz):
                czesci.append(f"### {naglowek}")
                czesci.extend(filter(None, (_pozycja(grupa, dlugosc) for grupa in grupy[klucz])))
        indeks = "\n".join(czesci)
        if len(indeks) <= limit_znakow:
            return indeks
    # Nawet najkrótsze opisy się nie mieszczą: twarda granica, obcięcie na całym wierszu.
    koniec = "\n" + UCIETY_INDEKS
    granica = indeks.rfind("\n", 0, max(0, limit_znakow - len(koniec)) + 1)
    glowa = indeks[: max(granica, 0)].rstrip()
    return glowa + koniec if glowa else UCIETY_INDEKS


def liczba_programow(rejestr: Path | None = None) -> int:
    """Ile programów agent ma w wykazie (0, gdy katalogu serwera nie ma)."""
    try:
        return sum(1 for wpis in wpisy_katalogu(rejestr) if not uruchamialny(wpis["polecenie"]))
    except FileNotFoundError:
        return 0
