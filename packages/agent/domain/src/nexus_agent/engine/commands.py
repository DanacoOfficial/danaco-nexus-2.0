"""Polecenia „/” w rozmowie z agentem: jedna lista dla runnera, API i interfejsu.

Treść wiadomości zaczynająca się od ``/nazwa`` trafia do Claude Code CLI jako polecenie: CLI
wykonuje je u siebie (np. ``/config`` zapisuje ustawienia profilu) albo wstrzykuje instrukcję
skilla. Klient nie może więc wysyłać do CLI dowolnych poleceń. Każde polecenie, które CLI zna
(inwentaryzacja próbą na CLI 2.1.283–2.1.287 w trybie ``-p`` ze ``stream-json``), ma tu jeden
z trzech stanów:

* ``dozwolone`` — działa na pracę agenta albo rozmowę i jest bezpieczne dla klienta; idzie do CLI
  bez zmian (ewentualnie tylko w trybie Kod);
* ``zablokowane`` — zmienia konfigurację albo konto CLI, odsłania jego wnętrze albo w trybie
  usługi nie działa; nic nie trafia do CLI, klient dostaje komunikat z powodem;
* ``zastapione`` — Nexus robi to sam: odpowiada z własnych danych (zużycie, stan, podagenci)
  albo przepisuje polecenie na zwykłą wiadomość (``/btw``, ``/plan``, ``/deep-research``).

Polecenie spoza listy nie trafia do CLI (komunikat z podpowiedzią). Tekst, który tylko zaczyna
się ukośnikiem, ale nie ma kształtu polecenia (np. ścieżka ``/usr/bin/python``), idzie dalej jako
zwykła wiadomość. Menu poleceń w polu wpisywania pokazuje polecenia ``dozwolone``
i ``zastapione`` z tej samej listy (``GET /api/polecenia``).
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any, Literal

from sqlalchemy import func, select

from nexus.db import Conversation, Database, Message, Run, ToolCall, utcnow

Stan = Literal["dozwolone", "zablokowane", "zastapione"]
Grupa = Literal["praca", "orkiestracja", "skille", "informacje"]

#: Kolejność grup w menu i ich nazwy dla człowieka.
GRUPY: dict[str, str] = {
    "praca": "Praca w rozmowie",
    "orkiestracja": "Orkiestracja",
    "skille": "Skille",
    "informacje": "Informacje",
}
TRYB_KOD = "code"
#: Kształt polecenia: ukośnik, nazwa (litery, cyfry, myślnik, dwukropek przestrzeni nazw), potem
#: koniec albo biały znak. ``/usr/bin/x`` nie pasuje (po nazwie stoi ukośnik) i idzie jako tekst.
WZOR = re.compile(r"^/([A-Za-z_][A-Za-z0-9_:-]*)(?:\s+(.*))?$", re.DOTALL)


@dataclass(frozen=True)
class Polecenie:
    """Jedno polecenie „/” i decyzja, co z nim robi Nexus."""

    nazwa: str
    stan: Stan
    grupa: Grupa
    #: Opis po polsku dla klienta (etykieta w menu poleceń).
    opis: str
    #: Uzasadnienie decyzji (raport, diagnostyka; nie trafia do klienta poza powodem blokady).
    uzasadnienie: str
    #: Podpowiedź argumentów w menu, np. ``<warunek>``.
    argumenty: str = ""
    #: Tryby rozmowy, w których polecenie ma sens; puste = każdy.
    tryby: tuple[str, ...] = ()
    aliasy: tuple[str, ...] = ()
    #: Polecenie lokalne CLI, które oddaje komunikat zamiast pracy modelu: Nexus podmienia go na ten tekst.
    potwierdzenie: str = ""
    #: Dla ``zablokowane``: zdanie dla klienta, dlaczego polecenia nie ma.
    powod: str = ""


def _d(nazwa: str, grupa: Grupa, opis: str, uzasadnienie: str, **reszta: Any) -> Polecenie:
    return Polecenie(nazwa, "dozwolone", grupa, opis, uzasadnienie, **reszta)


def _z(nazwa: str, grupa: Grupa, opis: str, uzasadnienie: str, **reszta: Any) -> Polecenie:
    return Polecenie(nazwa, "zastapione", grupa, opis, uzasadnienie, **reszta)


def _b(nazwa: str, powod: str, uzasadnienie: str, grupa: Grupa = "informacje") -> Polecenie:
    return Polecenie(nazwa, "zablokowane", grupa, "", uzasadnienie, powod=powod)


KONFIGURACJA = "Ustawienia silnika agenta ustala Nexus — tego polecenia nie ma w rozmowie."
NIE_W_USLUDZE = "To polecenie nie działa w Nexusie."

POLECENIA: tuple[Polecenie, ...] = (
    # --- praca w rozmowie -----------------------------------------------------------------
    _d(
        "compact",
        "praca",
        "Streszcza dotychczasową rozmowę, żeby zwolnić miejsce w kontekście agenta.",
        "Polecenie lokalne CLI działające na kontekst tej sesji; bez wpływu na konfigurację.",
        argumenty="[na czym się skupić]",
        potwierdzenie="Streściłem dotychczasową rozmowę — kontekst jest lżejszy, wątek zostaje.",
    ),
    _d(
        "recap",
        "praca",
        "Krótkie podsumowanie tego, co zrobiliśmy dotąd w tej rozmowie.",
        "Polecenie lokalne CLI: streszczenie bieżącej sesji; tylko odczyt.",
    ),
    _z(
        "btw",
        "praca",
        "Wtrącenie w trakcie pracy agenta — uwaga albo pytanie bez przerywania zadania.",
        "W trybie -p CLI odpowiada „isn't available”; Nexus ma dopiski z czasu pracy, więc treść "
        "po /btw idzie do agenta jako zwykły dopisek.",
        argumenty="<treść>",
    ),
    _z(
        "plan",
        "praca",
        "Agent najpierw przygotowuje plan wykonania i czeka na Twoją akceptację.",
        "Tryb planowania CLI wymaga hosta uprawnień i w -p nie działa; Nexus przepisuje polecenie "
        "na prośbę o plan bez wykonywania zmian.",
        argumenty="<zadanie>",
    ),
    _z(
        "rename",
        "praca",
        "Zmienia tytuł tej rozmowy.",
        "W CLI zmienia nazwę sesji silnika, niewidoczną w Nexusie; Nexus zmienia tytuł rozmowy.",
        argumenty="<nowy tytuł>",
    ),
    _z(
        "clear",
        "praca",
        "Czysta karta: podpowiada, jak zacząć nową rozmowę (ta zostaje bez zmian).",
        "W CLI czyści kontekst sesji, której historia w Nexusie by została — rozjazd historii "
        "i kontekstu; odpowiednikiem jest nowa rozmowa.",
    ),
    # --- orkiestracja ---------------------------------------------------------------------
    _d(
        "goal",
        "orkiestracja",
        "Cel z warunkiem końca: agent pracuje, dopóki warunek nie zostanie spełniony.",
        "Działa w -p (hook Stop oceniany modelem); dotyczy wyłącznie tej sesji.",
        argumenty="<warunek ukończenia>",
    ),
    _z(
        "agents",
        "orkiestracja",
        "Podagenci dostępni w rozmowie, Twoi zapisani agenci i podagenci pracujący teraz.",
        "W CLI kreator usunięty; lista wbudowanych typów Anthropic nie dotyczy Nexusa.",
        aliasy=("list-agents",),
    ),
    _z(
        "tasks",
        "orkiestracja",
        "Zadania w toku na Twoim koncie i prace w tle w tej rozmowie.",
        "W -p „isn't available”; Nexus zna zadania i podagentów z własnej bazy.",
    ),
    _z(
        "deep-research",
        "orkiestracja",
        "Pogłębione badanie tematu z wieloma źródłami i sprawdzeniem ustaleń.",
        "Skill CLI uruchamia workflow (wyłączony w Nexusie); Nexus przepisuje polecenie na zlecenie "
        "badania wykonywane narzędziami sieci i podagentami.",
        argumenty="<temat>",
    ),
    # --- skille ---------------------------------------------------------------------------
    _d(
        "simplify",
        "skille",
        "Przegląd zmienionego kodu: uproszczenia, powtórzenia, wydajność — i poprawki.",
        "Skill wbudowany; pracuje na projekcie sesji Kod.",
        tryby=(TRYB_KOD,),
    ),
    _d(
        "code-review",
        "skille",
        "Przegląd zmian w kodzie pod kątem błędów, z listą ustaleń.",
        "Skill wbudowany (alias /review); tylko odczyt projektu.",
        tryby=(TRYB_KOD,),
        aliasy=("review",),
        argumenty="[zakres]",
    ),
    _d(
        "security-review",
        "skille",
        "Przegląd bezpieczeństwa zmian w projekcie.",
        "Skill wbudowany; tylko odczyt projektu.",
        tryby=(TRYB_KOD,),
    ),
    _d(
        "verify",
        "skille",
        "Sprawdza zmianę w działającej aplikacji: uruchomienie i obserwacja wyniku.",
        "Skill wbudowany; działa w piaskownicy sesji Kod.",
        tryby=(TRYB_KOD,),
    ),
    _d(
        "run",
        "skille",
        "Uruchamia aplikację projektu i sprawdza, czy działa.",
        "Skill wbudowany; działa w piaskownicy sesji Kod.",
        tryby=(TRYB_KOD,),
    ),
    _d(
        "init",
        "skille",
        "Analizuje projekt i zapisuje w repozytorium jego opis dla asystentów kodu.",
        "Skill wbudowany; zapisuje jeden plik w projekcie sesji Kod.",
        tryby=(TRYB_KOD,),
    ),
    _d(
        "dataviz",
        "skille",
        "Zasady dobrego wykresu i wizualizacji danych przy tworzeniu grafiki.",
        "Skill wbudowany z wiedzą; bez skutków ubocznych.",
    ),
    _d(
        "claude-api",
        "skille",
        "Wiedza o budowie aplikacji korzystających z API modeli językowych Anthropic.",
        "Skill wbudowany z dokumentacją SDK; przydatny przy kodzie klienta.",
        tryby=(TRYB_KOD,),
    ),
    # --- informacje -----------------------------------------------------------------------
    _z(
        "help",
        "informacje",
        "Lista poleceń dostępnych w rozmowie.",
        "W -p „isn't available”; Nexus pokazuje własną listę.",
        aliasy=("skills",),
    ),
    _z(
        "context",
        "informacje",
        "Ile kontekstu zajmuje ta rozmowa.",
        "CLI liczy kontekst dodatkowymi wywołaniami i podaje nazwę modelu; Nexus liczy z danych "
        "zużycia ostatniego zadania.",
    ),
    _z(
        "usage",
        "informacje",
        "Zużycie tej rozmowy: zadania, tokeny i kredyty.",
        "CLI pokazuje koszt w dolarach i dane silnika; Nexus — zużycie i kredyty rozmowy.",
        aliasy=("cost", "stats"),
    ),
    _z(
        "status",
        "informacje",
        "Stan rozmowy: tryb, projekt, zadanie w toku.",
        "W -p „isn't available”; Nexus zna stan rozmowy z bazy.",
    ),
    _z(
        "insights",
        "informacje",
        "Podsumowanie Twojej pracy z agentem z ostatnich 30 dni.",
        "CLI czyta historię profilu silnika (wspólnego dla usługi) i wysyła ją do modelu; Nexus "
        "liczy z danych konta.",
    ),
    # --- zablokowane: konfiguracja i konto CLI --------------------------------------------
    _b(
        "config",
        KONFIGURACJA,
        "Zapisuje ustawienia w settings.json profilu CLI (próba: /config model=haiku).",
    ),
    _b("model", KONFIGURACJA, "Zmienia model sesji poza kontrolą Nexusa (koszt, limity kont)."),
    _b("effort", KONFIGURACJA, "Zmienia effort sesji (koszt); effort ustala Nexus według trybu."),
    _b("fast", KONFIGURACJA, "Tryb szybki zmienia koszt i cache; w Agent SDK niedostępny."),
    _b("autocompact", KONFIGURACJA, "Zapisuje autoCompactWindow w settings.json profilu CLI."),
    _b("output-style", KONFIGURACJA, "Styl odpowiedzi to konfiguracja CLI."),
    _b("color", KONFIGURACJA, "Kolor sesji terminala — bez znaczenia w Nexusie."),
    _b("mcp", KONFIGURACJA, "Włącza i wyłącza serwery MCP (np. narzędzia Nexusa)."),
    _b("reload-plugins", KONFIGURACJA, "Przeładowuje wtyczki z profilu CLI."),
    _b("reload-skills", KONFIGURACJA, "Przeładowuje skille z profilu CLI."),
    _b("permissions", KONFIGURACJA, "Reguły uprawnień CLI; w -p niedostępne."),
    _b("hooks", KONFIGURACJA, "Hooki CLI; w -p niedostępne."),
    _b("plugin", KONFIGURACJA, "Instalacja wtyczek CLI; w -p niedostępne."),
    _b("sandbox", KONFIGURACJA, "Piaskownica CLI; w -p niedostępne."),
    _b("add-dir", KONFIGURACJA, "Dodaje katalog roboczy CLI; w -p niedostępne."),
    _b("memory", KONFIGURACJA, "Edycja plików pamięci CLI (CLAUDE.md) w profilu; w -p niedostępne."),
    _b("update-config", KONFIGURACJA, "Skill edytujący settings.json."),
    _b("fewer-permission-prompts", KONFIGURACJA, "Skill dopisujący reguły allow do ustawień projektu."),
    _b("auto-mode-setup", KONFIGURACJA, "Konfiguracja trybu auto (klasyfikator), wyłączonego w Nexusie."),
    _b("login", KONFIGURACJA, "Logowanie konta silnika."),
    _b("logout", KONFIGURACJA, "Wylogowanie konta silnika."),
    _b("upgrade", KONFIGURACJA, "Plan konta silnika."),
    _b("extra-usage", KONFIGURACJA, "Limity konta silnika."),
    _b("privacy-settings", KONFIGURACJA, "Ustawienia prywatności konta silnika."),
    _b("theme", KONFIGURACJA, "Wygląd terminala."),
    _b("keybindings", KONFIGURACJA, "Skróty klawiszowe terminala."),
    _b("terminal-setup", KONFIGURACJA, "Konfiguracja terminala."),
    _b("statusline", KONFIGURACJA, "Pasek stanu terminala."),
    _b("vim", KONFIGURACJA, "Tryb edycji terminala."),
    _b("ide", KONFIGURACJA, "Integracja z edytorem na komputerze."),
    _b("install-github-app", KONFIGURACJA, "Instalacja aplikacji GitHub na koncie silnika."),
    _b("remote-control", KONFIGURACJA, "Zdalne sterowanie sesją silnika z claude.ai."),
    # --- zablokowane: wnętrze CLI i bezpieczeństwo ----------------------------------------
    _b("heapdump", NIE_W_USLUDZE, "Zrzut pamięci procesu CLI do pliku — w pamięci jest token konta."),
    _b("debug", NIE_W_USLUDZE, "Skill włącza dziennik debugowania CLI i odsyła do plików profilu silnika."),
    _b("doctor", NIE_W_USLUDZE, "Skill diagnozy instalacji CLI (44 tys. znaków o konfiguracji silnika)."),
    _b("team-onboarding", NIE_W_USLUDZE, "Skill o wdrażaniu zespołu w CLI; czyta historię profilu silnika."),
    _b(
        "run-skill-generator",
        NIE_W_USLUDZE,
        'Tworzy skille CLI, których Nexus nie wczytuje (--setting-sources "").',
    ),
    _b("plugin-authoring", NIE_W_USLUDZE, "Tworzenie wtyczek CLI (od 2.1.287)."),
    _b("workflow-authoring", NIE_W_USLUDZE, "Workflowy CLI są w Nexusie wyłączone."),
    _b("__remote-workflow", NIE_W_USLUDZE, "Polecenie wewnętrzne sesji zdalnej CCR."),
    _b("workflow-launch-exec", NIE_W_USLUDZE, "Polecenie wewnętrzne workflowów."),
    _b("workflows", NIE_W_USLUDZE, "Workflowy CLI są wyłączone; w -p „isn't available”."),
    _b(
        "batch",
        "Równoległe zmiany w osobnych drzewach roboczych nie są dostępne — zleć zadanie zwykłą wiadomością.",
        "Skill wymaga izolacji podagentów w worktree (deny Agent(isolation:*)) i repozytorium git w cwd.",
    ),
    _b(
        "loop",
        "Zadania cykliczne nie są jeszcze dostępne w Nexusie.",
        "Skill planuje zadania narzędziem CronCreate (wyłączonym); harmonogram żyje tylko w procesie CLI, "
        "który Nexus kończy po wyniku. Wymaga harmonogramu po stronie Nexusa (propozycja: moduł Agenci).",
    ),
    _b(
        "schedule",
        "Zadania cykliczne nie są jeszcze dostępne w Nexusie.",
        "Skill zakłada zadania w chmurze na koncie silnika (RemoteTrigger) — działałby na cudzym koncie.",
    ),
    _b("focus", NIE_W_USLUDZE, "W -p: „/focus isn't available here yet”."),
    _b(
        "rewind",
        "Cofanie rozmowy do wcześniejszego miejsca nie jest jeszcze dostępne w Nexusie.",
        "W -p „isn't available”; wymaga obcięcia historii Nexusa i sesji CLI (propozycja).",
    ),
    _b(
        "fork",
        "Rozgałęzienie rozmowy nie jest jeszcze dostępne w Nexusie.",
        "W -p „isn't available”; odpowiednik: nowa rozmowa z --resume --fork-session (propozycja).",
    ),
    _b("ultrareview", NIE_W_USLUDZE, "Przegląd w chmurze silnika; w -p niedostępny."),
    _b("resume", NIE_W_USLUDZE, "Wznawianie sesji prowadzi Nexus."),
    _b("export", NIE_W_USLUDZE, "Eksport transkryptu CLI; w -p niedostępny."),
    _b("exit", NIE_W_USLUDZE, "Koniec sesji terminala."),
    _b("bug", NIE_W_USLUDZE, "Zgłoszenie błędu do dostawcy silnika."),
    _b("release-notes", NIE_W_USLUDZE, "Zmiany wersji silnika."),
    _b("bashes", NIE_W_USLUDZE, "Polecenia w tle terminala; w -p niedostępne."),
    _b("copy", NIE_W_USLUDZE, "Schowek terminala."),
    _b("branch", NIE_W_USLUDZE, "W -p niedostępne."),
    _b("advisor", NIE_W_USLUDZE, "Narzędzie doradcy wyłączone w Nexusie."),
)

_INDEKS: dict[str, Polecenie] = {}
for _pol in POLECENIA:
    for _klucz in (_pol.nazwa, *_pol.aliasy):
        if _klucz in _INDEKS:
            raise RuntimeError(f"polecenie /{_klucz} zdefiniowane dwa razy")
        _INDEKS[_klucz] = _pol


def polecenie(nazwa: str) -> Polecenie | None:
    """Polecenie po nazwie albo aliasie (bez ukośnika, wielkość liter bez znaczenia)."""
    return _INDEKS.get(nazwa.lower())


def dla_menu(tryb: str | None = None) -> list[dict[str, Any]]:
    """Polecenia, które klient może wpisać (dozwolone i zastąpione), w kolejności grup."""
    kolejnosc = list(GRUPY)
    wynik = [
        {
            "nazwa": pol.nazwa,
            "grupa": pol.grupa,
            "grupa_nazwa": GRUPY[pol.grupa],
            "opis": pol.opis,
            "argumenty": pol.argumenty,
            "tryby": list(pol.tryby),
            "aliasy": list(pol.aliasy),
        }
        for pol in POLECENIA
        if pol.stan != "zablokowane" and (tryb is None or not pol.tryby or tryb in pol.tryby)
    ]
    return sorted(wynik, key=lambda w: (kolejnosc.index(w["grupa"]), w["nazwa"]))


@dataclass
class Decyzja:
    """Co zrobić z jedną wiadomością klienta."""

    #: Tekst dla CLI (bez zmian albo przepisany); ``None`` — nic nie trafia do CLI.
    do_cli: str | None
    #: Rozpoznane polecenie (``None`` dla zwykłej wiadomości).
    polecenie: Polecenie | None = None
    #: Nazwa wpisana przez klienta (także nieznana).
    nazwa: str = ""
    argumenty: str = ""
    #: Gotowa odpowiedź dla klienta (blokada, nieznane polecenie, zły tryb).
    odpowiedz: str = ""
    #: Odpowiedź liczy Nexus z danych rozmowy (``odpowiedz_lokalna``).
    lokalne: bool = False
    meta: dict[str, Any] = field(default_factory=dict)


def rozpoznaj(tekst: str, tryb: str = "chat") -> Decyzja:
    """Decyzja dla treści wiadomości: zwykły tekst, polecenie do CLI albo odpowiedź Nexusa."""
    proba = tekst.lstrip()
    dopasowanie = WZOR.match(proba)
    if not dopasowanie:
        # Zwykły tekst (także ścieżka zaczynająca się od ukośnika) — bez zmian.
        return Decyzja(do_cli=tekst)
    nazwa = dopasowanie.group(1)
    argumenty = (dopasowanie.group(2) or "").strip()
    pol = polecenie(nazwa)
    if pol is None:
        return Decyzja(
            do_cli=None,
            nazwa=nazwa,
            argumenty=argumenty,
            odpowiedz=(
                f"Nie znam polecenia /{nazwa}. Listę poleceń zobaczysz po wpisaniu „/” w polu "
                "wiadomości albo poleceniem /help."
            ),
        )
    if pol.stan == "zablokowane":
        return Decyzja(do_cli=None, polecenie=pol, nazwa=nazwa, argumenty=argumenty, odpowiedz=pol.powod)
    if pol.tryby and tryb not in pol.tryby:
        return Decyzja(
            do_cli=None,
            polecenie=pol,
            nazwa=nazwa,
            argumenty=argumenty,
            odpowiedz=f"Polecenie /{pol.nazwa} działa w sesji modułu Kod — otwórz projekt i wpisz je tam.",
        )
    if pol.stan == "dozwolone":
        # Alias idzie pod nazwą kanoniczną: CLI zna ją we wszystkich wersjach.
        return Decyzja(
            do_cli=f"/{pol.nazwa}" + (f" {argumenty}" if argumenty else ""),
            polecenie=pol,
            nazwa=nazwa,
            argumenty=argumenty,
        )
    przepisane = przepisz(pol, argumenty)
    if przepisane is not None:
        return Decyzja(do_cli=przepisane, polecenie=pol, nazwa=nazwa, argumenty=argumenty)
    if pol.nazwa in ("btw", "plan", "deep-research"):
        return Decyzja(
            do_cli=None,
            polecenie=pol,
            nazwa=nazwa,
            argumenty=argumenty,
            odpowiedz=f"Po /{pol.nazwa} wpisz treść, np. /{pol.nazwa} {pol.argumenty}.",
        )
    return Decyzja(do_cli=None, polecenie=pol, nazwa=nazwa, argumenty=argumenty, lokalne=True)


def przepisz(pol: Polecenie, argumenty: str) -> str | None:
    """Polecenie zastąpione zwykłą wiadomością dla agenta (``None``, gdy odpowiada Nexus)."""
    if not argumenty:
        return None
    if pol.nazwa == "btw":
        return argumenty
    if pol.nazwa == "plan":
        return (
            "Przygotuj plan wykonania poniższego zadania: kroki, pliki albo materiały, ryzyka i sposób "
            "sprawdzenia wyniku. Nie wykonuj jeszcze żadnych zmian ani działań — przedstaw plan "
            "i poczekaj na moją akceptację.\n\n" + argumenty
        )
    if pol.nazwa == "deep-research":
        return (
            "Przeprowadź pogłębione badanie tematu poniżej: wiele niezależnych źródeł, sprawdzenie "
            "kluczowych ustaleń w drugim źródle, sprzeczności opisane wprost. Niezależne wątki zlecaj "
            "równolegle podagentom. Na końcu raport z wnioskami i listą źródeł (adresy).\n\nTemat: "
            + argumenty
        )
    return None


# --- odpowiedzi liczone przez Nexusa -------------------------------------------------------


def _tys(liczba: int | float) -> str:
    return f"{liczba / 1000:.1f} tys.".replace(".", ",") if liczba >= 1000 else str(int(liczba))


async def odpowiedz_lokalna(
    database: Database,
    decyzja: Decyzja,
    conversation_id: uuid.UUID,
    owner_id: uuid.UUID,
    tryb: str,
    biezacy: uuid.UUID | None = None,
) -> str:
    """Odpowiedź Nexusa na polecenie zastąpione (Markdown po polsku).

    ``biezacy`` to przebieg, który odpowiada na polecenie — nie liczy się do zadań w toku.
    """
    pol = decyzja.polecenie
    assert pol is not None
    if pol.nazwa == "help":
        return pomoc(tryb)
    if pol.nazwa == "clear":
        return (
            "Ta rozmowa zostaje bez zmian. Żeby zacząć od czystej karty, otwórz nową rozmowę "
            "(przycisk „Nowa rozmowa”). Gdy chcesz tylko odciążyć kontekst i zostać w wątku, "
            "wpisz /compact."
        )
    if pol.nazwa == "rename":
        return await _zmien_tytul(database, conversation_id, decyzja.argumenty)
    if pol.nazwa == "context":
        return await _kontekst(database, conversation_id)
    if pol.nazwa == "usage":
        return await _zuzycie(database, conversation_id)
    if pol.nazwa == "status":
        return await _stan(database, conversation_id, owner_id, biezacy)
    if pol.nazwa == "agents":
        return await _agenci(database, conversation_id, owner_id)
    if pol.nazwa == "tasks":
        return await _zadania(database, conversation_id, owner_id, biezacy)
    if pol.nazwa == "insights":
        return await _podsumowanie_konta(database, owner_id)
    return NIE_W_USLUDZE


def pomoc(tryb: str) -> str:
    wiersze = ["Polecenia dostępne w rozmowie (wpisz „/”, żeby wybrać z listy):", ""]
    for grupa, nazwa_grupy in GRUPY.items():
        pozycje = [p for p in dla_menu() if p["grupa"] == grupa]
        if not pozycje:
            continue
        wiersze.append(f"**{nazwa_grupy}**")
        for p in pozycje:
            uwaga = " _(sesja Kod)_" if p["tryby"] and tryb not in p["tryby"] else ""
            arg = f" {p['argumenty']}" if p["argumenty"] else ""
            wiersze.append(f"- `/{p['nazwa']}{arg}` — {p['opis']}{uwaga}")
        wiersze.append("")
    return "\n".join(wiersze).strip()


async def _zmien_tytul(database: Database, conversation_id: uuid.UUID, tytul: str) -> str:
    tytul = " ".join(tytul.split())[:200]
    if not tytul:
        return "Podaj nowy tytuł, np. /rename Oferta dla klienta."
    async with database.session() as session:
        rozmowa = await session.get(Conversation, conversation_id)
        if rozmowa is None:
            return "Nie znalazłem tej rozmowy."
        if rozmowa.incognito:
            return "Rozmowa incognito nie ma tytułu."
        rozmowa.title = tytul
    return f"Tytuł rozmowy: „{tytul}”."


async def _ostatnie_zadania(database: Database, conversation_id: uuid.UUID, ile: int = 50) -> list[Run]:
    async with database.session() as session:
        return list(
            (
                await session.scalars(
                    select(Run)
                    .where(Run.conversation_id == conversation_id, Run.finished_at.is_not(None))
                    .order_by(Run.finished_at.desc())
                    .limit(ile)
                )
            ).all()
        )


async def _kontekst(database: Database, conversation_id: uuid.UUID) -> str:
    for run in await _ostatnie_zadania(database, conversation_id, 20):
        kontekst = int((run.usage or {}).get("kontekst_tokenow") or 0)
        if kontekst:
            return (
                f"Kontekst rozmowy po ostatnim zadaniu: ok. **{_tys(kontekst)} tokenów** "
                "(instrukcja, narzędzia, historia i wyniki narzędzi). Gdy robi się ciasno, agent "
                "streszcza starszą część sam; możesz też wpisać /compact."
            )
    return "Ta rozmowa nie ma jeszcze zakończonego zadania z pomiarem kontekstu."


async def _zuzycie(database: Database, conversation_id: uuid.UUID) -> str:
    from nexus.platnosci.kredyty import RuchKredytow

    async with database.session() as session:
        runy = list((await session.scalars(select(Run).where(Run.conversation_id == conversation_id))).all())
        identyfikatory = [run.id for run in runy]
        kredyty = 0
        if identyfikatory:
            kredyty = -int(
                await session.scalar(
                    select(func.coalesce(func.sum(RuchKredytow.zmiana), 0)).where(
                        RuchKredytow.run_id.in_(identyfikatory), RuchKredytow.zmiana < 0
                    )
                )
                or 0
            )
    # Zadania, w których pracował agent (odpowiedzi Nexusa na polecenia nie zużywają niczego).
    runy = [
        run for run in runy if (run.usage or {}).get("input_tokens") or (run.usage or {}).get("output_tokens")
    ]
    suma: dict[str, int] = {}
    for run in runy:
        for klucz in (
            "input_tokens",
            "output_tokens",
            "cache_read_input_tokens",
            "cache_creation_input_tokens",
        ):
            suma[klucz] = suma.get(klucz, 0) + int((run.usage or {}).get(klucz) or 0)
    wejscie = (
        suma.get("input_tokens", 0)
        + suma.get("cache_read_input_tokens", 0)
        + suma.get("cache_creation_input_tokens", 0)
    )
    z_cache = suma.get("cache_read_input_tokens", 0)
    return "\n".join(
        [
            "Zużycie tej rozmowy:",
            "",
            f"- zadania: {len(runy)}",
            f"- tokeny wejścia: {_tys(wejscie)} (z pamięci podręcznej: {_tys(z_cache)})",
            f"- tokeny odpowiedzi: {_tys(suma.get('output_tokens', 0))}",
            f"- kredyty: {kredyty}",
        ]
    )


async def _w_toku(
    database: Database, owner_id: uuid.UUID, biezacy: uuid.UUID | None = None
) -> list[tuple[Run, Conversation]]:
    async with database.session() as session:
        return [
            (run, rozmowa)
            for run, rozmowa in (
                await session.execute(
                    select(Run, Conversation)
                    .join(Conversation, Conversation.id == Run.conversation_id)
                    .where(
                        Conversation.owner_id == owner_id,
                        Run.status.in_(("queued", "running")),
                        Run.id != (biezacy or uuid.UUID(int=0)),
                    )
                    .order_by(Run.created_at)
                )
            ).all()
        ]


async def _podagenci_w_toku(database: Database, conversation_id: uuid.UUID) -> list[ToolCall]:
    async with database.session() as session:
        return list(
            (
                await session.scalars(
                    select(ToolCall)
                    .join(Run, Run.id == ToolCall.run_id)
                    .where(
                        Run.conversation_id == conversation_id,
                        Run.status.in_(("queued", "running")),
                        ToolCall.name == "podagent",
                        ToolCall.status == "running",
                    )
                )
            ).all()
        )


def _tytul(rozmowa: Conversation) -> str:
    return "rozmowa incognito" if rozmowa.incognito else (rozmowa.title or "Nowa rozmowa")


async def _stan(
    database: Database, conversation_id: uuid.UUID, owner_id: uuid.UUID, biezacy: uuid.UUID | None = None
) -> str:
    from nexus.agent.runner import conversation_mode

    nazwy_trybow = {"chat": "rozmowa", "research": "Research", "code": "Kod", "strona": "Strony"}
    async with database.session() as session:
        rozmowa = await session.get(Conversation, conversation_id)
        wiadomosci = await session.scalar(
            select(func.count()).select_from(Message).where(Message.conversation_id == conversation_id)
        )
    if rozmowa is None:
        return "Nie znalazłem tej rozmowy."
    meta = rozmowa.meta or {}
    tryb = conversation_mode(meta)
    wiersze = [f"Rozmowa: **{_tytul(rozmowa)}**", "", f"- tryb: {nazwy_trybow.get(tryb, tryb)}"]
    if tryb == "code" and meta.get("workspace"):
        wiersze.append(f"- projekt: {meta['workspace']}")
    wiersze.append(f"- wpisy w historii: {wiadomosci or 0}")
    trwajace = [
        run for run, _ in await _w_toku(database, owner_id, biezacy) if run.conversation_id == conversation_id
    ]
    wiersze.append(f"- zadania w toku w tej rozmowie: {len(trwajace)}")
    ostatnie = await _ostatnie_zadania(database, conversation_id, 1)
    if ostatnie:
        nazwy = {"done": "zakończone", "failed": "nieudane", "cancelled": "anulowane"}
        wiersze.append(f"- ostatnie zadanie: {nazwy.get(ostatnie[0].status, ostatnie[0].status)}")
    return "\n".join(wiersze)


async def _agenci(database: Database, conversation_id: uuid.UUID, owner_id: uuid.UUID) -> str:
    from nexus.models.agenci import AgentUzytkownika

    async with database.session() as session:
        wlasni = list(
            (
                await session.scalars(
                    select(AgentUzytkownika)
                    .where(AgentUzytkownika.owner_id == owner_id)
                    .order_by(AgentUzytkownika.uruchomienia.desc(), AgentUzytkownika.nazwa)
                    .limit(30)
                )
            ).all()
        )
    wiersze = [
        "**Podagenci w rozmowie** — agent sam zleca im niezależne części zadania (możesz o to poprosić, "
        "np. „rozdziel to na 5 podagentów”):",
        "- `pomocnik` — praca na plikach narzędziami Nexusa, analiza, wyszukiwanie w sieci; w sesji Kod "
        "także zmiany w kodzie.",
        "",
    ]
    if wlasni:
        wiersze.append("**Twoi agenci** (moduł Agenci):")
        wiersze += [f"- {agent.nazwa}" + (f" — {agent.opis}" if agent.opis else "") for agent in wlasni]
        wiersze.append("")
    teraz = await _podagenci_w_toku(database, conversation_id)
    if teraz:
        wiersze.append(f"**Pracują teraz w tej rozmowie:** {len(teraz)}")
        wiersze += [f"- {str((call.input or {}).get('description') or 'podagent')[:120]}" for call in teraz]
    else:
        wiersze.append("Teraz w tej rozmowie nie pracuje żaden podagent.")
    return "\n".join(wiersze)


async def _zadania(
    database: Database, conversation_id: uuid.UUID, owner_id: uuid.UUID, biezacy: uuid.UUID | None = None
) -> str:
    trwajace = await _w_toku(database, owner_id, biezacy)
    wiersze = [
        "**Zadania w toku na Twoim koncie:**" if trwajace else "Na Twoim koncie nie trwa żadne zadanie."
    ]
    teraz = utcnow()
    for run, rozmowa in trwajace:
        od = run.started_at or run.created_at
        minuty = int((teraz - od).total_seconds() // 60) if od else 0
        stan = "czeka w kolejce" if run.status == "queued" else f"pracuje od {minuty} min"
        tutaj = " (ta rozmowa)" if rozmowa.id == conversation_id else ""
        wiersze.append(f"- {_tytul(rozmowa)}{tutaj} — {stan}")
    podagenci = await _podagenci_w_toku(database, conversation_id)
    if podagenci:
        wiersze += ["", f"**Podagenci w tej rozmowie:** {len(podagenci)} w pracy."]
    return "\n".join(wiersze)


async def _podsumowanie_konta(database: Database, owner_id: uuid.UUID) -> str:
    od = utcnow() - timedelta(days=30)
    async with database.session() as session:
        rozmowy = await session.scalar(
            select(func.count(func.distinct(Run.conversation_id)))
            .join(Conversation, Conversation.id == Run.conversation_id)
            .where(Conversation.owner_id == owner_id, Run.created_at >= od)
        )
        zadania = await session.scalar(
            select(func.count())
            .select_from(Run)
            .join(Conversation, Conversation.id == Run.conversation_id)
            .where(Conversation.owner_id == owner_id, Run.created_at >= od)
        )
        narzedzia = (
            await session.execute(
                select(ToolCall.name, func.count())
                .join(Run, Run.id == ToolCall.run_id)
                .join(Conversation, Conversation.id == Run.conversation_id)
                .where(Conversation.owner_id == owner_id, Run.created_at >= od)
                .group_by(ToolCall.name)
                .order_by(func.count().desc())
                .limit(8)
            )
        ).all()
    wiersze = [
        "Twoja praca z agentem w ostatnich 30 dniach:",
        "",
        f"- rozmowy z zadaniami: {rozmowy or 0}",
        f"- zadania: {zadania or 0}",
    ]
    if narzedzia:
        wiersze.append("- najczęściej używane narzędzia: " + ", ".join(f"{n} ({c})" for n, c in narzedzia))
    return "\n".join(wiersze)
