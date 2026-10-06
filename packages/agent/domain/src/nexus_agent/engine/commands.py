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

from nexus_agent.account_services import CreditAccounting
from nexus_agent.db import Conversation, Database, Message, Run, ToolCall, utcnow

State = Literal["dozwolone", "zablokowane", "zastapione"]
Group = Literal["praca", "orkiestracja", "skille", "informacje"]

#: Kolejność grup w menu i ich nazwy dla człowieka.
GROUP: dict[str, str] = {
    "praca": "Praca w rozmowie",
    "orkiestracja": "Orkiestracja",
    "skille": "Skille",
    "informacje": "Informacje",
}
CODE_MODE = "code"
#: Kształt polecenia: ukośnik, nazwa (litery, cyfry, myślnik, dwukropek przestrzeni nazw), potem
#: koniec albo biały znak. ``/usr/bin/x`` nie pasuje (po nazwie stoi ukośnik) i idzie jako tekst.
PATTERN = re.compile(r"^/([A-Za-z_][A-Za-z0-9_:-]*)(?:\s+(.*))?$", re.DOTALL)


@dataclass(frozen=True)
class Command:
    """Jedno polecenie „/” i decyzja, co z nim robi Nexus."""

    name: str
    state: State
    group: Group
    #: Opis po polsku dla klienta (etykieta w menu poleceń).
    description: str
    #: Uzasadnienie decyzji (raport, diagnostyka; nie trafia do klienta poza powodem blokady).
    justification: str
    #: Podpowiedź argumentów w menu, np. ``<warunek>``.
    arguments: str = ""
    #: Tryby rozmowy, w których polecenie ma sens; puste = każdy.
    modes: tuple[str, ...] = ()
    aliases: tuple[str, ...] = ()
    #: Polecenie lokalne CLI, które oddaje komunikat zamiast pracy modelu: Nexus podmienia go na ten tekst.
    confirmation: str = ""
    #: Dla ``zablokowane``: zdanie dla klienta, dlaczego polecenia nie ma.
    reason: str = ""


def _d(name: str, group: Group, description: str, justification: str, **rest: Any) -> Command:
    return Command(name, "dozwolone", group, description, justification, **rest)


def _z(name: str, group: Group, description: str, justification: str, **rest: Any) -> Command:
    return Command(name, "zastapione", group, description, justification, **rest)


def _b(name: str, reason: str, justification: str, group: Group = "informacje") -> Command:
    return Command(name, "zablokowane", group, "", justification, reason=reason)


CONFIG = "Ustawienia silnika agenta ustala Nexus — tego polecenia nie ma w rozmowie."
NOT_IN_SERVICE = "To polecenie nie działa w Nexusie."

COMMANDS: tuple[Command, ...] = (
    # --- praca w rozmowie -----------------------------------------------------------------
    _d(
        "compact",
        "praca",
        "Streszcza dotychczasową rozmowę, żeby zwolnić miejsce w kontekście agenta.",
        "Polecenie lokalne CLI działające na kontekst tej sesji; bez wpływu na konfigurację.",
        arguments="[na czym się skupić]",
        confirmation="Streściłem dotychczasową rozmowę — kontekst jest lżejszy, wątek zostaje.",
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
        arguments="<treść>",
    ),
    _z(
        "plan",
        "praca",
        "Agent najpierw przygotowuje plan wykonania i czeka na Twoją akceptację.",
        "Tryb planowania CLI wymaga hosta uprawnień i w -p nie działa; Nexus przepisuje polecenie "
        "na prośbę o plan bez wykonywania zmian.",
        arguments="<zadanie>",
    ),
    _z(
        "rename",
        "praca",
        "Zmienia tytuł tej rozmowy.",
        "W CLI zmienia nazwę sesji silnika, niewidoczną w Nexusie; Nexus zmienia tytuł rozmowy.",
        arguments="<nowy tytuł>",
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
        arguments="<warunek ukończenia>",
    ),
    _z(
        "agents",
        "orkiestracja",
        "Podagenci dostępni w rozmowie, Twoi zapisani agenci i podagenci pracujący teraz.",
        "W CLI kreator usunięty; lista wbudowanych typów Anthropic nie dotyczy Nexusa.",
        aliases=("list-agents",),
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
        arguments="<temat>",
    ),
    # --- skille ---------------------------------------------------------------------------
    _d(
        "simplify",
        "skille",
        "Przegląd zmienionego kodu: uproszczenia, powtórzenia, wydajność — i poprawki.",
        "Skill wbudowany; pracuje na projekcie sesji Kod.",
        modes=(CODE_MODE,),
    ),
    _d(
        "code-review",
        "skille",
        "Przegląd zmian w kodzie pod kątem błędów, z listą ustaleń.",
        "Skill wbudowany (alias /review); tylko odczyt projektu.",
        modes=(CODE_MODE,),
        aliases=("review",),
        arguments="[zakres]",
    ),
    _d(
        "security-review",
        "skille",
        "Przegląd bezpieczeństwa zmian w projekcie.",
        "Skill wbudowany; tylko odczyt projektu.",
        modes=(CODE_MODE,),
    ),
    _d(
        "verify",
        "skille",
        "Sprawdza zmianę w działającej aplikacji: uruchomienie i obserwacja wyniku.",
        "Skill wbudowany; działa w piaskownicy sesji Kod.",
        modes=(CODE_MODE,),
    ),
    _d(
        "run",
        "skille",
        "Uruchamia aplikację projektu i sprawdza, czy działa.",
        "Skill wbudowany; działa w piaskownicy sesji Kod.",
        modes=(CODE_MODE,),
    ),
    _d(
        "init",
        "skille",
        "Analizuje projekt i zapisuje w repozytorium jego opis dla asystentów kodu.",
        "Skill wbudowany; zapisuje jeden plik w projekcie sesji Kod.",
        modes=(CODE_MODE,),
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
        modes=(CODE_MODE,),
    ),
    # --- informacje -----------------------------------------------------------------------
    _z(
        "help",
        "informacje",
        "Lista poleceń dostępnych w rozmowie.",
        "W -p „isn't available”; Nexus pokazuje własną listę.",
        aliases=("skills",),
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
        aliases=("cost", "stats"),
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
        CONFIG,
        "Zapisuje ustawienia w settings.json profilu CLI (próba: /config model=haiku).",
    ),
    _b("model", CONFIG, "Zmienia model sesji poza kontrolą Nexusa (koszt, limity kont)."),
    _b("effort", CONFIG, "Zmienia effort sesji (koszt); effort ustala Nexus według trybu."),
    _b("fast", CONFIG, "Tryb szybki zmienia koszt i cache; w Agent SDK niedostępny."),
    _b("autocompact", CONFIG, "Zapisuje autoCompactWindow w settings.json profilu CLI."),
    _b("output-style", CONFIG, "Styl odpowiedzi to konfiguracja CLI."),
    _b("color", CONFIG, "Kolor sesji terminala — bez znaczenia w Nexusie."),
    _b("mcp", CONFIG, "Włącza i wyłącza serwery MCP (np. narzędzia Nexusa)."),
    _b("reload-plugins", CONFIG, "Przeładowuje wtyczki z profilu CLI."),
    _b("reload-skills", CONFIG, "Przeładowuje skille z profilu CLI."),
    _b("permissions", CONFIG, "Reguły uprawnień CLI; w -p niedostępne."),
    _b("hooks", CONFIG, "Hooki CLI; w -p niedostępne."),
    _b("plugin", CONFIG, "Instalacja wtyczek CLI; w -p niedostępne."),
    _b("sandbox", CONFIG, "Piaskownica CLI; w -p niedostępne."),
    _b("add-dir", CONFIG, "Dodaje katalog roboczy CLI; w -p niedostępne."),
    _b("memory", CONFIG, "Edycja plików pamięci CLI (CLAUDE.md) w profilu; w -p niedostępne."),
    _b("update-config", CONFIG, "Skill edytujący settings.json."),
    _b("fewer-permission-prompts", CONFIG, "Skill dopisujący reguły allow do ustawień projektu."),
    _b("auto-mode-setup", CONFIG, "Konfiguracja trybu auto (klasyfikator), wyłączonego w Nexusie."),
    _b("login", CONFIG, "Logowanie konta silnika."),
    _b("logout", CONFIG, "Wylogowanie konta silnika."),
    _b("upgrade", CONFIG, "Plan konta silnika."),
    _b("extra-usage", CONFIG, "Limity konta silnika."),
    _b("privacy-settings", CONFIG, "Ustawienia prywatności konta silnika."),
    _b("theme", CONFIG, "Wygląd terminala."),
    _b("keybindings", CONFIG, "Skróty klawiszowe terminala."),
    _b("terminal-setup", CONFIG, "Konfiguracja terminala."),
    _b("statusline", CONFIG, "Pasek stanu terminala."),
    _b("vim", CONFIG, "Tryb edycji terminala."),
    _b("ide", CONFIG, "Integracja z edytorem na komputerze."),
    _b("install-github-app", CONFIG, "Instalacja aplikacji GitHub na koncie silnika."),
    _b("remote-control", CONFIG, "Zdalne sterowanie sesją silnika z claude.ai."),
    # --- zablokowane: wnętrze CLI i bezpieczeństwo ----------------------------------------
    _b("heapdump", NOT_IN_SERVICE, "Zrzut pamięci procesu CLI do pliku — w pamięci jest token konta."),
    _b("debug", NOT_IN_SERVICE, "Skill włącza dziennik debugowania CLI i odsyła do plików profilu silnika."),
    _b("doctor", NOT_IN_SERVICE, "Skill diagnozy instalacji CLI (44 tys. znaków o konfiguracji silnika)."),
    _b("team-onboarding", NOT_IN_SERVICE, "Skill o wdrażaniu zespołu w CLI; czyta historię profilu silnika."),
    _b(
        "run-skill-generator",
        NOT_IN_SERVICE,
        'Tworzy skille CLI, których Nexus nie wczytuje (--setting-sources "").',
    ),
    _b("plugin-authoring", NOT_IN_SERVICE, "Tworzenie wtyczek CLI (od 2.1.287)."),
    _b("workflow-authoring", NOT_IN_SERVICE, "Workflowy CLI są w Nexusie wyłączone."),
    _b("__remote-workflow", NOT_IN_SERVICE, "Polecenie wewnętrzne sesji zdalnej CCR."),
    _b("workflow-launch-exec", NOT_IN_SERVICE, "Polecenie wewnętrzne workflowów."),
    _b("workflows", NOT_IN_SERVICE, "Workflowy CLI są wyłączone; w -p „isn't available”."),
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
    _b("focus", NOT_IN_SERVICE, "W -p: „/focus isn't available here yet”."),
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
    _b("ultrareview", NOT_IN_SERVICE, "Przegląd w chmurze silnika; w -p niedostępny."),
    _b("resume", NOT_IN_SERVICE, "Wznawianie sesji prowadzi Nexus."),
    _b("export", NOT_IN_SERVICE, "Eksport transkryptu CLI; w -p niedostępny."),
    _b("exit", NOT_IN_SERVICE, "Koniec sesji terminala."),
    _b("bug", NOT_IN_SERVICE, "Zgłoszenie błędu do dostawcy silnika."),
    _b("release-notes", NOT_IN_SERVICE, "Zmiany wersji silnika."),
    _b("bashes", NOT_IN_SERVICE, "Polecenia w tle terminala; w -p niedostępne."),
    _b("copy", NOT_IN_SERVICE, "Schowek terminala."),
    _b("branch", NOT_IN_SERVICE, "W -p niedostępne."),
    _b("advisor", NOT_IN_SERVICE, "Narzędzie doradcy wyłączone w Nexusie."),
)

_INDEX: dict[str, Command] = {}
for _pol in COMMANDS:
    for _key in (_pol.name, *_pol.aliases):
        if _key in _INDEX:
            raise RuntimeError(f"polecenie /{_key} zdefiniowane dwa razy")
        _INDEX[_key] = _pol


def command(name: str) -> Command | None:
    """Polecenie po nazwie albo aliasie (bez ukośnika, wielkość liter bez znaczenia)."""
    return _INDEX.get(name.lower())


def for_menu(mode: str | None = None) -> list[dict[str, Any]]:
    """Polecenia, które klient może wpisać (dozwolone i zastąpione), w kolejności grup."""
    order = list(GROUP)
    result = [
        {
            "nazwa": pol.name,
            "grupa": pol.group,
            "grupa_nazwa": GROUP[pol.group],
            "opis": pol.description,
            "argumenty": pol.arguments,
            "tryby": list(pol.modes),
            "aliasy": list(pol.aliases),
        }
        for pol in COMMANDS
        if pol.state != "zablokowane" and (mode is None or not pol.modes or mode in pol.modes)
    ]
    return sorted(result, key=lambda w: (order.index(w["grupa"]), w["nazwa"]))


@dataclass
class Decision:
    """Co zrobić z jedną wiadomością klienta."""

    #: Tekst dla CLI (bez zmian albo przepisany); ``None`` — nic nie trafia do CLI.
    to_cli: str | None
    #: Rozpoznane polecenie (``None`` dla zwykłej wiadomości).
    command: Command | None = None
    #: Nazwa wpisana przez klienta (także nieznana).
    name: str = ""
    arguments: str = ""
    #: Gotowa odpowiedź dla klienta (blokada, nieznane polecenie, zły tryb).
    response: str = ""
    #: Odpowiedź liczy Nexus z danych rozmowy (``odpowiedz_lokalna``).
    local: bool = False
    meta: dict[str, Any] = field(default_factory=dict)


def recognize(text: str, mode: str = "chat") -> Decision:
    """Decyzja dla treści wiadomości: zwykły tekst, polecenie do CLI albo odpowiedź Nexusa."""
    trial = text.lstrip()
    match = PATTERN.match(trial)
    if not match:
        # Zwykły tekst (także ścieżka zaczynająca się od ukośnika) — bez zmian.
        return Decision(to_cli=text)
    name = match.group(1)
    arguments = (match.group(2) or "").strip()
    pol = command(name)
    if pol is None:
        return Decision(
            to_cli=None,
            name=name,
            arguments=arguments,
            response=(
                f"Nie znam polecenia /{name}. Listę poleceń zobaczysz po wpisaniu „/” w polu "
                "wiadomości albo poleceniem /help."
            ),
        )
    if pol.state == "zablokowane":
        return Decision(to_cli=None, command=pol, name=name, arguments=arguments, response=pol.reason)
    if pol.modes and mode not in pol.modes:
        return Decision(
            to_cli=None,
            command=pol,
            name=name,
            arguments=arguments,
            response=f"Polecenie /{pol.name} działa w sesji modułu Kod — otwórz projekt i wpisz je tam.",
        )
    if pol.state == "dozwolone":
        # Alias idzie pod nazwą kanoniczną: CLI zna ją we wszystkich wersjach.
        return Decision(
            to_cli=f"/{pol.name}" + (f" {arguments}" if arguments else ""),
            command=pol,
            name=name,
            arguments=arguments,
        )
    rewritten = rewrite(pol, arguments)
    if rewritten is not None:
        return Decision(to_cli=rewritten, command=pol, name=name, arguments=arguments)
    if pol.name in ("btw", "plan", "deep-research"):
        return Decision(
            to_cli=None,
            command=pol,
            name=name,
            arguments=arguments,
            response=f"Po /{pol.name} wpisz treść, np. /{pol.name} {pol.arguments}.",
        )
    return Decision(to_cli=None, command=pol, name=name, arguments=arguments, local=True)


def rewrite(pol: Command, arguments: str) -> str | None:
    """Polecenie zastąpione zwykłą wiadomością dla agenta (``None``, gdy odpowiada Nexus)."""
    if not arguments:
        return None
    if pol.name == "btw":
        return arguments
    if pol.name == "plan":
        return (
            "Przygotuj plan wykonania poniższego zadania: kroki, pliki albo materiały, ryzyka i sposób "
            "sprawdzenia wyniku. Nie wykonuj jeszcze żadnych zmian ani działań — przedstaw plan "
            "i poczekaj na moją akceptację.\n\n" + arguments
        )
    if pol.name == "deep-research":
        return (
            "Przeprowadź pogłębione badanie tematu poniżej: wiele niezależnych źródeł, sprawdzenie "
            "kluczowych ustaleń w drugim źródle, sprzeczności opisane wprost. Niezależne wątki zlecaj "
            "równolegle podagentom. Na końcu raport z wnioskami i listą źródeł (adresy).\n\nTemat: "
            + arguments
        )
    return None


# --- odpowiedzi liczone przez Nexusa -------------------------------------------------------


def _thousand(count: int | float) -> str:
    return f"{count / 1000:.1f} tys.".replace(".", ",") if count >= 1000 else str(int(count))


async def local_response(
    database: Database,
    decision: Decision,
    conversation_id: uuid.UUID,
    owner_id: uuid.UUID,
    mode: str,
    credits: CreditAccounting,
    current: uuid.UUID | None = None,
) -> str:
    """Odpowiedź Nexusa na polecenie zastąpione (Markdown po polsku).

    ``biezacy`` to przebieg, który odpowiada na polecenie — nie liczy się do zadań w toku.
    """
    pol = decision.command
    assert pol is not None
    if pol.name == "help":
        return help_(mode)
    if pol.name == "clear":
        return (
            "Ta rozmowa zostaje bez zmian. Żeby zacząć od czystej karty, otwórz nową rozmowę "
            "(przycisk „Nowa rozmowa”). Gdy chcesz tylko odciążyć kontekst i zostać w wątku, "
            "wpisz /compact."
        )
    if pol.name == "rename":
        return await _change_title(database, conversation_id, decision.arguments)
    if pol.name == "context":
        return await _context(database, conversation_id)
    if pol.name == "usage":
        return await _usage(database, conversation_id, credits)
    if pol.name == "status":
        return await _state(database, conversation_id, owner_id, current)
    if pol.name == "agents":
        return await _agents(database, conversation_id)
    if pol.name == "tasks":
        return await _tasks(database, conversation_id, owner_id, current)
    if pol.name == "insights":
        return await _account_summary(database, owner_id)
    return NOT_IN_SERVICE


def help_(mode: str) -> str:
    rows = ["Polecenia dostępne w rozmowie (wpisz „/”, żeby wybrać z listy):", ""]
    for group, group_name in GROUP.items():
        positions = [p for p in for_menu() if p["grupa"] == group]
        if not positions:
            continue
        rows.append(f"**{group_name}**")
        for p in positions:
            note = " _(sesja Kod)_" if p["tryby"] and mode not in p["tryby"] else ""
            arg = f" {p['argumenty']}" if p["argumenty"] else ""
            rows.append(f"- `/{p['nazwa']}{arg}` — {p['opis']}{note}")
        rows.append("")
    return "\n".join(rows).strip()


async def _change_title(database: Database, conversation_id: uuid.UUID, title: str) -> str:
    title = " ".join(title.split())[:200]
    if not title:
        return "Podaj nowy tytuł, np. /rename Oferta dla klienta."
    async with database.session() as session:
        conversation = await session.get(Conversation, conversation_id)
        if conversation is None:
            return "Nie znalazłem tej rozmowy."
        if conversation.incognito:
            return "Rozmowa incognito nie ma tytułu."
        conversation.title = title
    return f"Tytuł rozmowy: „{title}”."


async def _last_tasks(database: Database, conversation_id: uuid.UUID, ile: int = 50) -> list[Run]:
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


async def _context(database: Database, conversation_id: uuid.UUID) -> str:
    for run in await _last_tasks(database, conversation_id, 20):
        context = int((run.usage or {}).get("kontekst_tokenow") or 0)
        if context:
            return (
                f"Kontekst rozmowy po ostatnim zadaniu: ok. **{_thousand(context)} tokenów** "
                "(instrukcja, narzędzia, historia i wyniki narzędzi). Gdy robi się ciasno, agent "
                "streszcza starszą część sam; możesz też wpisać /compact."
            )
    return "Ta rozmowa nie ma jeszcze zakończonego zadania z pomiarem kontekstu."


async def _usage(database: Database, conversation_id: uuid.UUID, credits: CreditAccounting) -> str:
    async with database.session() as session:
        runs = list((await session.scalars(select(Run).where(Run.conversation_id == conversation_id))).all())
        tools: dict[uuid.UUID, list[str]] = {}
        if runs:
            rows = await session.execute(
                select(ToolCall.run_id, ToolCall.name).where(ToolCall.run_id.in_([run.id for run in runs]))
            )
            for run_id, name in rows.all():
                tools.setdefault(run_id, []).append(name)
    credits_ = sum(credits.run_cost(run.usage, tools.get(run.id, ())) for run in runs if run.usage)
    # Zadania, w których pracował agent — także nieudane; odpowiedzi Nexusa na polecenia mają puste zużycie.
    runs = [run for run in runs if run.usage]
    sum_: dict[str, int] = {}
    for run in runs:
        for key in (
            "input_tokens",
            "output_tokens",
            "cache_read_input_tokens",
            "cache_creation_input_tokens",
        ):
            sum_[key] = sum_.get(key, 0) + int((run.usage or {}).get(key) or 0)
    input_ = (
        sum_.get("input_tokens", 0)
        + sum_.get("cache_read_input_tokens", 0)
        + sum_.get("cache_creation_input_tokens", 0)
    )
    from_cache = sum_.get("cache_read_input_tokens", 0)
    return "\n".join(
        [
            "Zużycie tej rozmowy:",
            "",
            f"- zadania: {len(runs)}",
            f"- tokeny wejścia: {_thousand(input_)} (z pamięci podręcznej: {_thousand(from_cache)})",
            f"- tokeny odpowiedzi: {_thousand(sum_.get('output_tokens', 0))}",
            f"- kredyty: {credits_}",
        ]
    )


async def _in_progress(
    database: Database, owner_id: uuid.UUID, current: uuid.UUID | None = None
) -> list[tuple[Run, Conversation]]:
    async with database.session() as session:
        return [
            (run, conversation)
            for run, conversation in (
                await session.execute(
                    select(Run, Conversation)
                    .join(Conversation, Conversation.id == Run.conversation_id)
                    .where(
                        Conversation.owner_id == owner_id,
                        Run.status.in_(("queued", "running")),
                        Run.id != (current or uuid.UUID(int=0)),
                    )
                    .order_by(Run.created_at)
                )
            ).all()
        ]


async def _subagents_in_progress(database: Database, conversation_id: uuid.UUID) -> list[ToolCall]:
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


def _title(conversation: Conversation) -> str:
    return "rozmowa incognito" if conversation.incognito else (conversation.title or "Nowa rozmowa")


async def _state(
    database: Database, conversation_id: uuid.UUID, owner_id: uuid.UUID, current: uuid.UUID | None = None
) -> str:
    from nexus_agent.engine.run_files import conversation_mode

    mode_names = {"chat": "rozmowa", "research": "Research", "code": "Kod", "site": "Strony"}
    async with database.session() as session:
        conversation = await session.get(Conversation, conversation_id)
        messages = await session.scalar(
            select(func.count()).select_from(Message).where(Message.conversation_id == conversation_id)
        )
    if conversation is None:
        return "Nie znalazłem tej rozmowy."
    meta = conversation.meta or {}
    mode = conversation_mode(meta)
    rows = [f"Rozmowa: **{_title(conversation)}**", "", f"- tryb: {mode_names.get(mode, mode)}"]
    if mode == "code" and meta.get("workspace"):
        rows.append(f"- projekt: {meta['workspace']}")
    rows.append(f"- wpisy w historii: {messages or 0}")
    trwajace = [
        run
        for run, _ in await _in_progress(database, owner_id, current)
        if run.conversation_id == conversation_id
    ]
    rows.append(f"- zadania w toku w tej rozmowie: {len(trwajace)}")
    last = await _last_tasks(database, conversation_id, 1)
    if last:
        names = {"done": "zakończone", "failed": "nieudane", "cancelled": "anulowane"}
        rows.append(f"- ostatnie zadanie: {names.get(last[0].status, last[0].status)}")
    return "\n".join(rows)


async def _agents(database: Database, conversation_id: uuid.UUID) -> str:
    rows = [
        "**Podagenci w rozmowie** — agent sam zleca im niezależne części zadania (możesz o to poprosić, "
        "np. „rozdziel to na 5 podagentów”):",
        "- `pomocnik` — praca na plikach narzędziami Nexusa, analiza, wyszukiwanie w sieci; w sesji Kod "
        "także zmiany w kodzie.",
        "",
    ]
    teraz = await _subagents_in_progress(database, conversation_id)
    if teraz:
        rows.append(f"**Pracują teraz w tej rozmowie:** {len(teraz)}")
        rows += [f"- {str((call.input or {}).get('description') or 'podagent')[:120]}" for call in teraz]
    else:
        rows.append("Teraz w tej rozmowie nie pracuje żaden podagent.")
    return "\n".join(rows)


async def _tasks(
    database: Database, conversation_id: uuid.UUID, owner_id: uuid.UUID, current: uuid.UUID | None = None
) -> str:
    trwajace = await _in_progress(database, owner_id, current)
    rows = ["**Zadania w toku na Twoim koncie:**" if trwajace else "Na Twoim koncie nie trwa żadne zadanie."]
    teraz = utcnow()
    for run, conversation in trwajace:
        od = run.started_at or run.created_at
        minutes = int((teraz - od).total_seconds() // 60) if od else 0
        state = "czeka w kolejce" if run.status == "queued" else f"pracuje od {minutes} min"
        here = " (ta rozmowa)" if conversation.id == conversation_id else ""
        rows.append(f"- {_title(conversation)}{here} — {state}")
    subagents = await _subagents_in_progress(database, conversation_id)
    if subagents:
        rows += ["", f"**Podagenci w tej rozmowie:** {len(subagents)} w pracy."]
    return "\n".join(rows)


async def _account_summary(database: Database, owner_id: uuid.UUID) -> str:
    od = utcnow() - timedelta(days=30)
    async with database.session() as session:
        conversations = await session.scalar(
            select(func.count(func.distinct(Run.conversation_id)))
            .join(Conversation, Conversation.id == Run.conversation_id)
            .where(Conversation.owner_id == owner_id, Run.created_at >= od)
        )
        tasks = await session.scalar(
            select(func.count())
            .select_from(Run)
            .join(Conversation, Conversation.id == Run.conversation_id)
            .where(Conversation.owner_id == owner_id, Run.created_at >= od)
        )
        tools = (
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
    rows = [
        "Twoja praca z agentem w ostatnich 30 dniach:",
        "",
        f"- rozmowy z zadaniami: {conversations or 0}",
        f"- zadania: {tasks or 0}",
    ]
    if tools:
        rows.append("- najczęściej używane narzędzia: " + ", ".join(f"{n} ({c})" for n, c in tools))
    return "\n".join(rows)
