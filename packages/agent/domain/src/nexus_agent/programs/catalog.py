"""Programy serwera a agent: katalog ``/danaco/programy`` i droga do każdego programu.

Na serwerze stoi ponad tysiąc programów. Agent, który widzi tylko programy z własnym narzędziem
w ``nexus.tools``, nie wie o reszcie — odpowiada wtedy, że czegoś nie umie (np. tworzyć muzyki),
choć program do tego stoi na serwerze. Dlatego Nexus ma do użycia wszystkie programy serwera,
a agent nie dostaje gotowców robiących pracę za model: sam z nich korzysta przez ``run_program``.

Wiedza o programach przychodzi warstwami, jak w sesjach serwera (serwer MCP ``danaco-programy``):

1. na starcie — drzewo dziedzin katalogu z opisem zawartości każdej (``dziedziny_dla_instrukcji``),
   w instrukcji serwera narzędzi, a nie w instrukcji systemowej; wykazu programów na starcie nie ma;
2. na żądanie — wszystkie programy otwartej dziedziny z krótkim opisem (``programy_dziedziny``,
   narzędzie ``server_programs``);
3. przed pierwszym użyciem w zadaniu — opis szczegółowy i instrukcja programu (skill z
   ``katalog/skille``, narzędzie ``program_instrukcja``); ``run_program`` odrzuca program,
   którego opisu agent w tym zadaniu nie pobrał.

Wszystko powstaje z katalogu serwera (``katalog/rejestr/*.json``, ``katalog/dzialy.json``) przy
każdym zadaniu, więc program dopisany do katalogu agent widzi od razu — bez zmian w kodzie Nexusa.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nexus_agent.programs import paths as program_paths

REJESTR = Path(os.environ.get("NEXUS_REJESTR_PROGRAMOW", "/danaco/programy/katalog/rejestr"))
#: Instrukcje programów (skille): ``<id>/SKILL.md`` z ``references/`` i ``scripts/`` oraz mapa
#: polecenie → id w ``indeks.json`` (``deploy/serwer/indeks-skilli.py``). Na starym serwerze
#: katalogu nie ma — indeks instrukcji nie ma wtedy znaczników, a narzędzie mówi to wprost.
SKILLE = Path(os.environ.get("NEXUS_SKILLE_PROGRAMOW", "/danaco/programy/katalog/skille"))
INDEKS_SKILLI = "indeks.json"
#: Katalog programów serwera — rozpoznawanie dziedziny programu po jego ścieżce.
PROGRAMY = program_paths.PROGRAMY

#: Programy, których agent nie widzi w spisie i nie uruchamia: silnik samego agenta
#: (jego nazwa nie wychodzi do użytkownika), obsługa kosza serwera i serwer poczty Stalwart
#: z jego narzędziem administracyjnym — to obsługa serwera, nie narzędzie do pracy użytkownika.
UKRYTE = frozenset({"claude", "danaco-kosz-fuse", "kosz-fuse (zrodlo)", "stalwart", "stalwart-cli"})

#: Programy, których nazwa zawiera nazwę innego silnika modeli, pod nazwą zastępczą: zasada
#: tożsamości nie dopuszcza takich nazw do tego, co czyta agent, a bez nazwy w wykazie model o programie
#: nie wiedział. Nazwa zastępcza z opisem bez nazw silników zastępuje prawdziwą w wykazie dziedziny
#: i u ``program_instrukcja``, a ``run_program`` wystawia ją w piaskownicy jako dowiązanie.
#: Katalog serwera nie ma dziś takich programów, więc wykaz jest pusty. Program o takiej nazwie
#: bez wpisu tutaj nie trafia do wykazu dziedziny (``_SILNIK``).
ZASTEPCZE: dict[str, tuple[str, str]] = {}

#: Usługi, na których działa sam Nexus: nie są narzędziami agenta, więc wpis katalogu
#: z programem w tym katalogu — wprost albo przez dowiązanie — pomijamy bez względu na nazwę.
USLUGI = program_paths.USLUGI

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
        if not isinstance(dane, dict):
            continue
        for wpis in dane.get("narzedzia", []):
            polecenie, sciezka = wpis.get("polecenie"), wpis.get("sciezka")
            if not polecenie or not sciezka or polecenie in UKRYTE or not Path(sciezka).exists():
                continue
            if usluga_nexusa(sciezka):
                continue
            # Ta sama nazwa bywa w katalogu dwa razy (uruchamiacz i plik .jar): wygrywa wykonywalny.
            obecny = wpisy.get(polecenie)
            if obecny is None or (not os.access(obecny["sciezka"], os.X_OK) and os.access(sciezka, os.X_OK)):
                wpisy[polecenie] = {**wpis, "dzial": str(wpis.get("dzial") or dane.get("dzial") or "inne")}
    return [_zastepczy(wpis) for wpis in wpisy.values()]


def _zastepczy(wpis: dict[str, Any]) -> dict[str, Any]:
    """Wpis pod nazwą zastępczą (``ZASTEPCZE``); ``prawdziwe`` zachowuje nazwę z katalogu."""
    prawdziwe = wpis["polecenie"]
    if prawdziwe not in ZASTEPCZE:
        return wpis
    nazwa, opis = ZASTEPCZE[prawdziwe]
    # Opisy z rejestru mogą wymieniać silnik — wszystkie zastępuje opis bez jego nazwy.
    zmieniony = {**wpis, "polecenie": nazwa, "prawdziwe": prawdziwe, "do_czego": opis, "krotki_opis": opis}
    zmieniony.pop("opis_szczegolowy", None)
    if wpis.get("wywolanie"):
        zmieniony["wywolanie"] = str(wpis["wywolanie"]).replace(prawdziwe, nazwa)
    return zmieniony


def katalog_serwera(rejestr: Path | None = None) -> dict[str, str]:
    """Polecenia katalogu serwera z programem na dysku: polecenie → dziedzina."""
    return {wpis["polecenie"]: wpis["dzial"] for wpis in wpisy_katalogu(rejestr)}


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
    """Instrukcje programów na dysku: polecenie (``klucz_polecenia``) → id katalogu skilla."""

    katalog: Path
    polecenia: dict[str, str]
    #: Id skilli programów z ``UKRYTE`` — ``id_programu`` ich nie zwraca, więc nie trafiają
    #: do opisu programu, nawet przy błędnym mapowaniu w ``indeks.json``.
    ukryte: frozenset[str] = frozenset()

    def id_programu(self, polecenie: str) -> str:
        return self.polecenia.get(klucz_polecenia(polecenie), "")


def skille(katalog: Path | None = None) -> Skille | None:
    """Instrukcje programów z ``indeks.json`` i nazw katalogów; ``None``, gdy katalogu nie ma.

    Czyta tylko indeks i nazwy katalogów z ``SKILL.md`` — treść skilla dociąga dopiero narzędzie
    ``program_instrukcja``. Katalog skilla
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
    return Skille(katalog, polecenia, ukryte)


# --- dziedziny i programy dziedziny ----------------------------------------------------------------

#: Opisy dziedzin katalogu (klucz = pole ``dzial`` rejestru) — obok katalogu ``rejestr``.
OPISY_DZIALOW = "dzialy.json"

#: Nazwy silników modeli (własnego i obcych), których instrukcja agenta nie wymienia — także
#: w nazwach poleceń programów (np. klient API innego modelu). Znany taki program ma nazwę
#: zastępczą (``ZASTEPCZE``); nowy, jeszcze bez niej, nie trafia do wykazu dziedziny.
_SILNIK = re.compile(r"claude|anthropic|chatgpt|openai|gemini|deepseek|opus 5|sonnet 5", re.IGNORECASE)

WSTEP_DZIEDZIN = """Programy serwera tworzą drzewo dziedzin. Poniżej są wszystkie dziedziny z opisem \
zawartości (w nawiasie liczba programów). Gdy zadanie dotyczy dziedziny, otwórz ją: \
server_programs z polem dziedzina podaje wszystkie jej programy z krótkim opisem. Przed pierwszym \
użyciem programu w zadaniu obowiązkowo pobierz program_instrukcja (opis szczegółowy, wywołanie \
i instrukcja programu) — run_program odrzuca program, którego opisu w tym zadaniu nie pobrano. \
Zanim powiesz, że czegoś nie umiesz, otwórz właściwą dziedzinę."""


def widoczny(polecenie: str) -> bool:
    """Czy program trafia do wykazów agenta: ``run_program`` go uruchomi, a nazwa nie zdradza silnika."""
    return not uruchamialny(polecenie) and not _SILNIK.search(polecenie)


def krotki_opis(wpis: dict[str, Any]) -> str:
    """Jedno zdanie o programie z rejestru (``krotki_opis``); opis z nazwą silnika agenta jest pusty."""
    opis = " ".join(str(wpis.get("krotki_opis") or wpis.get("do_czego") or "").split())
    return "" if _SILNIK.search(opis) else opis


def _bez_silnika(opis: str) -> str:
    """Opis dziedziny bez pozycji wyliczenia z nazwą silnika agenta.

    Opisy dziedzin to wyliczenia („…, Hugging Face, Claude Code i serwery MCP.”), więc odpada sama
    pozycja z nazwą, a reszta zdania zostaje. Przecinki w nawiasach nie dzielą pozycji.
    """
    czesci: list[str] = []
    glebokosc = 0
    poczatek = 0
    for numer, znak in enumerate(opis):
        glebokosc += (znak == "(") - (znak == ")")
        if glebokosc:
            continue
        if znak == "," or opis.startswith((" i ", " oraz "), numer):
            czesci.append(opis[poczatek:numer])
            poczatek = numer
    czesci.append(opis[poczatek:])
    zostaja = [czesc for czesc in czesci if not _SILNIK.search(czesc)]
    if zostaja and zostaja[0] is not czesci[0]:
        # Odpadł początek zdania: separator następnej pozycji nie może otwierać opisu.
        zostaja[0] = re.sub(r"^(?:,| i | oraz )\s*", "", zostaja[0])
    wynik = "".join(zostaja).strip()
    # Odpadła ostatnia pozycja: kropka kończąca opis zostaje.
    if opis.rstrip().endswith(".") and wynik and not wynik.endswith("."):
        wynik += "."
    return wynik


def opisy_dzialow(rejestr: Path | None = None) -> dict[str, str]:
    """Opisy dziedzin z ``dzialy.json`` obok rejestru; pusty słownik, gdy pliku nie ma."""
    try:
        dane = json.loads(((rejestr or REJESTR).parent / OPISY_DZIALOW).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(klucz): str(opis) for klucz, opis in dane.items()} if isinstance(dane, dict) else {}


def dziedziny(rejestr: Path | None = None) -> dict[str, tuple[str, int]]:
    """Dziedziny z programami dla agenta: klucz → (opis bez nazw silników, liczba programów).

    Kolejność z ``dzialy.json``; dziedzina z rejestru bez opisu stoi na końcu. Dziedziny bez
    żadnego programu, który ``run_program`` uruchomi, nie ma.
    """
    liczby: dict[str, int] = {}
    for wpis in wpisy_katalogu(rejestr):
        if widoczny(wpis["polecenie"]):
            liczby[wpis["dzial"]] = liczby.get(wpis["dzial"], 0) + 1
    opisy = opisy_dzialow(rejestr)
    kolejnosc = [klucz for klucz in opisy if klucz in liczby] + sorted(set(liczby) - set(opisy))
    return {klucz: (_bez_silnika(opisy.get(klucz, "")), liczby[klucz]) for klucz in kolejnosc}


def programy_dziedziny(dzial: str, rejestr: Path | None = None) -> list[tuple[str, str]]:
    """Wszystkie programy dziedziny dla agenta: (polecenie, krótki opis), według nazwy."""
    return sorted(
        (
            (wpis["polecenie"], krotki_opis(wpis))
            for wpis in wpisy_katalogu(rejestr)
            if wpis["dzial"] == dzial and widoczny(wpis["polecenie"])
        ),
        key=lambda para: para[0].lower(),
    )


def dziedziny_dla_instrukcji(rejestr: Path | None = None) -> str:
    """Drzewo dziedzin dla agenta: zasady i każda dziedzina z opisem zawartości, bez nazw programów.

    Trafia do instrukcji serwera narzędzi (``nexus.mcp_server``), nie do instrukcji systemowej:
    wykazu programów nie ma na starcie wcale — dziedzinę otwiera ``server_programs``. Pusty napis,
    gdy katalogu serwera nie ma.
    """
    try:
        wykaz = dziedziny(rejestr)
    except FileNotFoundError:
        return ""
    if not wykaz:
        return ""
    razem = sum(liczba for _opis, liczba in wykaz.values())
    wiersze = [WSTEP_DZIEDZIN, "", f"Dziedziny ({len(wykaz)}, razem {razem} programów):"]
    wiersze += [f"- {klucz} ({liczba}): {opis}".rstrip(": ") for klucz, (opis, liczba) in wykaz.items()]
    return "\n".join(wiersze)


def programy_agenta(rejestr: Path | None = None) -> dict[str, dict[str, Any]]:
    """Programy z wykazów agenta pod nazwą i pod każdym aliasem z rejestru (``python3.13`` → ``python3``).

    Nazwa główna wygrywa z aliasem innego programu. Pusty słownik, gdy katalogu serwera nie ma.
    """
    try:
        wpisy = [wpis for wpis in wpisy_katalogu(rejestr) if widoczny(wpis["polecenie"])]
    except FileNotFoundError:
        return {}
    wynik: dict[str, dict[str, Any]] = {}
    for wpis in wpisy:
        aliasy = wpis.get("aliasy")
        for alias in aliasy if isinstance(aliasy, list) else []:
            if isinstance(alias, str) and alias and not _SILNIK.search(alias):
                wynik.setdefault(alias, wpis)
    wynik.update({wpis["polecenie"]: wpis for wpis in wpisy})
    return wynik


def wiedza_dla_instrukcji(rejestr: Path | None = None) -> str:
    """Instrukcja serwera narzędzi: drzewo dziedzin programów i wykaz maszyn (strefy środowisk)."""
    return "\n\n".join(
        czesc for czesc in (dziedziny_dla_instrukcji(rejestr), maszyny_dla_instrukcji()) if czesc
    )


# --- maszyny (strefy środowisk) --------------------------------------------------------------------

#: Wykaz maszyn stref środowisk generowany przez ``zbuduj_indeks.py`` katalogu serwera z konfiguracji
#: usługi stref, ``WZORZEC-NARZEDZIA.md`` i frontmattera skilli maszyn — jedno źródło prawdy dla sesji
#: kont serwera (serwer MCP ``danaco-programy``) i dla Nexusa.
MASZYNY = Path(os.environ.get("NEXUS_MASZYNY", "/danaco/programy/katalog/maszyny.json"))
#: Role usługi stref, w których pracuje Nexus (produkcja i przedsionek) — tylko ich limity widzi agent.
ROLE_NEXUSA = {"nexus": "produkcja", "przedsionek": "przedsionek"}

WSTEP_MASZYN = """Maszyny (narzędzie srodowisko): prawdziwe systemy do budowy i testów aplikacji. Każda \
sesja startuje z czystego systemu i po operacji koniec znika cała — wyniki pobierasz wcześniej \
(pobierz). Szczegóły maszyny (programy w systemie i czego brakuje, dostęp, limity) daje srodowisko \
z operacją wykaz. Przed wejściem na maszynę (start i każda operacja poza stan, wykaz i instrukcja) \
obowiązkowo pobierz w tym zadaniu jej instrukcję: srodowisko z operacją instrukcja — bez niej \
srodowisko odrzuca operację."""


def maszyny(plik: Path | None = None) -> dict[str, dict[str, Any]]:
    """Maszyny z ``maszyny.json``: strefa → opis; pusty słownik, gdy wykazu nie ma albo jest nieczytelny."""
    try:
        dane = json.loads((plik or MASZYNY).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    wykaz = dane.get("maszyny") if isinstance(dane, dict) else None
    if not isinstance(wykaz, dict):
        return {}
    return {str(s): m for s, m in wykaz.items() if isinstance(m, dict) and not _SILNIK.search(json.dumps(m))}


def maszyny_dla_instrukcji(plik: Path | None = None) -> str:
    """Wykaz maszyn dla agenta: zasady wejścia i każda maszyna z jednym zdaniem opisu."""
    wykaz = maszyny(plik)
    if not wykaz:
        return ""
    wiersze = [WSTEP_MASZYN, "", f"Maszyny ({len(wykaz)}):"]
    wiersze += [
        f"- {strefa} — {m.get('system', '')}, {m.get('gniazda', '?')} maszyny: {m.get('opis', '')}".rstrip(
            ": "
        )
        for strefa, m in wykaz.items()
    ]
    return "\n".join(wiersze)


def _czas(sekundy: Any) -> str:
    if not isinstance(sekundy, int) or isinstance(sekundy, bool):
        return "?"
    if sekundy % 3600 == 0:
        return f"{sekundy // 3600} h"
    return f"{sekundy // 60} min" if sekundy % 60 == 0 else f"{sekundy} s"


def wykaz_maszyny(strefa: str, plik: Path | None = None) -> dict[str, Any] | None:
    """Szczegóły maszyny dla agenta: system, opis, dostęp, uprawnienia, limity Nexusa, programy i braki.

    Z opisu wzorca agent dostaje tabele (programy i ich stan), bez notatek administratora o odtwarzaniu
    wzorca. ``None``, gdy maszyny nie ma w wykazie.
    """
    m = maszyny(plik).get(strefa)
    if m is None:
        return None
    limity = m.get("limity") if isinstance(m.get("limity"), dict) else {}
    role = m.get("limity_rol") if isinstance(m.get("limity_rol"), dict) else {}
    wzorzec = m.get("wzorzec") if isinstance(m.get("wzorzec"), dict) else {}
    tabele = "\n".join(
        w for w in str(wzorzec.get("narzedzia") or "").splitlines() if w.lstrip().startswith("|")
    )
    return {
        "strefa": strefa,
        "system": m.get("system", ""),
        "opis": m.get("opis", ""),
        "dostep": f"narzędzie srodowisko ze strefą {strefa}; przed wejściem srodowisko z operacją instrukcja",
        "maszyn": m.get("gniazda"),
        "pamiec": (m.get("zasoby") or {}).get("ram") if isinstance(m.get("zasoby"), dict) else None,
        "uprawnienia": m.get("uprawnienia") or "",
        "limity": {
            "polecenie": _czas(limity.get("polecenie_maks_s")),
            "przeslanie_mb": limity.get("przeslanie_maks_mb"),
            "wyniki_mb": limity.get("wyniki_maks_mb"),
            "program_mb": limity.get("program_maks_mb"),
            **{
                f"sesja_{nazwa}": (
                    f"{_czas(r.get('sesja_maks_s'))}, bezczynność {_czas(r.get('bezczynnosc_s'))}"
                )
                for rola, nazwa in ROLE_NEXUSA.items()
                if isinstance(r := role.get(rola), dict)
            },
        },
        "programy_w_systemie": tabele,
    }


def instrukcja_maszyny(
    strefa: str, plik: Path | None = None, skille_katalog: Path | None = None
) -> tuple[str, str]:
    """(id skilla, treść ``SKILL.md``) maszyny; pusty id, gdy maszyny albo instrukcji nie ma."""
    m = maszyny(plik).get(strefa)
    id_ = str((m or {}).get("skill") or "")
    if not id_ or not NAZWA_SKILLA.match(id_):
        return "", ""
    katalog = skille_katalog or SKILLE
    sciezka = katalog / id_ / "SKILL.md"
    try:
        if not sciezka.resolve().is_relative_to(katalog.resolve()):
            return "", ""
        return id_, sciezka.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "", ""


def strefa_instrukcji(id_skilla: str, plik: Path | None = None) -> str:
    """Strefa, której instrukcją jest skill ``id_skilla`` — ``program_instrukcja`` też zalicza maszynę."""
    return next((s for s, m in maszyny(plik).items() if m.get("skill") == id_skilla), "")


def liczba_programow(rejestr: Path | None = None) -> int:
    """Ile programów agent ma w dziedzinach (0, gdy katalogu serwera nie ma)."""
    try:
        return sum(1 for wpis in wpisy_katalogu(rejestr) if widoczny(wpis["polecenie"]))
    except FileNotFoundError:
        return 0
