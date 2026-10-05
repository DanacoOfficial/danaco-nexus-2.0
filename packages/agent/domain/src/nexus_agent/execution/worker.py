"""Proces roboczy: pobiera zadania z kolejki PostgreSQL i wykonuje przebiegi agenta.

Kolejka korzysta z ``SELECT … FOR UPDATE SKIP LOCKED``, więc może działać
kilka procesów roboczych jednocześnie. Jeden proces wykonuje do
``worker_concurrency`` przebiegów naraz (wiele sesji równolegle); przebiegi
jednej rozmowy są wykonywane kolejno.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import os
import signal
import socket
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import select, text, update

from nexus import incognito, nexus_one_sync
from nexus.agent import piaskownica
from nexus.agent.runner import AgentRunner, usun_zapis_sesji
from nexus.config import Settings, get_settings
from nexus.db import Conversation, Database, Run, utcnow
from nexus.events import QUEUE_CHANNEL, EventBus
from nexus.logging_setup import configure_logging
from nexus.oidc import chmura as oidc_chmura
from nexus.platnosci import kredyty
from nexus.platnosci.grupy import konto_rozliczeniowe
from nexus.platnosci.publikacja import wycofaj_ponad_limit
from nexus.platnosci.zdarzenia import PONAWIANIE_CO_SEKUND, ponow_zdarzenia
from nexus.portal import cykl_zycia, kolejka_poczty
from nexus.portal.zgloszenia import usun_obsluzone
from nexus.skrzynki.uzgodnienie import PRACA_CO_SEKUND, PracaSkrzynek
from nexus.tools import registry
from nexus.usuwanie_konta import sprzataj_przeterminowane, usun_wygasle_konta_probne

logger = logging.getLogger("nexus.worker")

POLL_SECONDS = 1.0
STALE_AFTER = timedelta(minutes=3)
RECOVER_EVERY_SECONDS = 60.0
# Konta próbne żyją dwa dni; sprzątanie co godzinę wystarcza, żeby „znikają razem
# z kontem” było prawdą, a nie obciąża bazy.
SPRZATANIE_GOSCI_CO_SEKUND = 3600.0
# Kolejka poczty (wiadomości ze zdarzeń Stripe, grupy i dostępu) — osobna pętla, żeby zajęte
# miejsca na przebiegi agenta nie wstrzymywały wysyłki.
KOLEJKA_POCZTY_CO_SEKUND = 10.0
# Publikacje stron ponad limit planu: karencja liczy się w dniach, godzina wystarcza.
WYCOFANIE_STRON_CO_SEKUND = 3600.0
# Rozmowy incognito po bezczynności: przy kroku co godzinę rozmowa z limitem 2 h żyłaby do 3 h.
SPRZATANIE_INCOGNITO_CO_SEKUND = 300.0


@dataclass(frozen=True, slots=True)
class PetlaProdukcyjna:
    """Praca w tle procesu roboczego, która zmienia wspólne dane — tylko na produkcji.

    ``krok`` dostaje ustawienia i bazę; wyjątek kroku trafia do dziennika i nie zatrzymuje
    pętli, a następny krok przychodzi po ``co_sekund``.
    """

    nazwa: str
    co_sekund: float
    krok: Callable[[Settings, Database], Awaitable[object]]


#: Pętle tylko dla produkcji. Dopisuje je zadanie, któremu potrzebna jest praca w tle na
#: wspólnej bazie; uruchamia je ``petle_produkcyjne`` wyłącznie przy NEXUS_PETLE_PRODUKCYJNE=1.
PETLE_PRODUKCYJNE: tuple[PetlaProdukcyjna, ...] = (
    # Zdarzenia webhooka Stripe z błędem albo osierocone (proces przerwany w trakcie).
    PetlaProdukcyjna("ponawianie zdarzeń Stripe", PONAWIANIE_CO_SEKUND, ponow_zdarzenia),
    # Publikacje stron ponad limit planu (wygasły albo niższy plan): zapowiedź, po karencji
    # wycofanie. Bez NEXUS_STRONY_LIMITY krok nic nie robi.
    PetlaProdukcyjna("wycofanie stron ponad limit planu", WYCOFANIE_STRON_CO_SEKUND, wycofaj_ponad_limit),
    # Obsłużone zgłoszenia z formularza kontaktowego po okresie przechowywania (CZ-4, D41);
    # bez NEXUS_PORTAL_KONTAKT_PRZECHOWANIE_DNI krok nic nie robi.
    PetlaProdukcyjna("usuwanie obsłużonych zgłoszeń", WYCOFANIE_STRON_CO_SEKUND, usun_obsluzone),
    # Przypomnienia 24 h i 72 h po rejestracji dla kont bez zadania (wiadomości aktywacyjne).
    # Bez NEXUS_PORTAL_POCZTA_AKTYWACYJNA=1 krok nic nie robi.
    PetlaProdukcyjna(
        "przypomnienia o pierwszym zadaniu",
        cykl_zycia.CO_SEKUND,
        cykl_zycia.przypomnienia_o_pierwszym_zadaniu,
    ),
)


def petle_produkcyjne(settings: Settings) -> tuple[PetlaProdukcyjna, ...]:
    """Pętle tylko dla produkcji, które ten proces roboczy ma uruchomić — poza produkcją żadna.

    Przedsionek dzieli z produkcją bazę (i Valkey), więc pętla zmieniająca stan — ponawianie
    zdarzeń Stripe, wycofywanie publikacji — szłaby z dwóch procesów naraz, na dwóch wersjach
    kodu. Przełącznik jest domyślnie wyłączony: brak wpisu w konfiguracji to brak pętli.
    """
    return PETLE_PRODUKCYJNE if settings.petle_produkcyjne else ()

_CLAIM_TEMPLATE = """
UPDATE runs SET status = 'running', worker_id = :worker, started_at = COALESCE(started_at, {now}),
    heartbeat_at = {now}
WHERE id = (
    SELECT r.id FROM runs r
    WHERE r.status = 'queued'
      AND NOT EXISTS (SELECT 1 FROM runs o WHERE o.conversation_id = r.conversation_id
                      AND o.status = 'running')
    ORDER BY r.created_at
    {lock}
    LIMIT 1
)
RETURNING id
"""
CLAIM_SQL = text(_CLAIM_TEMPLATE.format(now="now()", lock="FOR UPDATE SKIP LOCKED"))
# SQLite (testy, rozwój) nie zna blokad wierszy – zapisy i tak są szeregowane przez bazę.
CLAIM_SQL_SQLITE = text(_CLAIM_TEMPLATE.format(now="CURRENT_TIMESTAMP", lock=""))


async def claim_next(database: Database, worker_id: str) -> uuid.UUID | None:
    """Pobiera najstarsze oczekujące zadanie (lub ``None``)."""
    sqlite = database.engine.dialect.name == "sqlite"
    async with database.session() as session:
        value = await session.scalar(CLAIM_SQL_SQLITE if sqlite else CLAIM_SQL, {"worker": worker_id})
    if value is None or isinstance(value, uuid.UUID):
        return value
    return uuid.UUID(str(value))


async def recover_stale_runs(database: Database, worker_id: str = "", wznowien: int = 0) -> int:
    """Zadania, których proces roboczy przestał działać: wracają do kolejki albo są przerwane.

    Przebieg „running” bez sygnału życia od ``STALE_AFTER`` należał do procesu, który padł.
    Wraca do kolejki i kontynuuje ten sam zapis sesji CLI — najwyżej ``wznowien`` razy,
    potem jest oznaczany jako przerwany. Przebiegi procesu ``worker_id`` są pomijane: żyją,
    a spóźniony sygnał życia nie może skończyć się drugim wykonaniem tego samego przebiegu.
    """
    stare = [Run.status == "running", Run.heartbeat_at < utcnow() - STALE_AFTER]
    if worker_id:
        stare.append(Run.worker_id != worker_id)
    async with database.session() as session:
        wznowione = await session.execute(
            update(Run)
            .where(*stare, Run.wznowienia < wznowien)
            .values(status="queued", worker_id="", heartbeat_at=utcnow(), wznowienia=Run.wznowienia + 1)
        )
        przerwane = await session.execute(
            update(Run)
            .where(*stare)
            .values(
                status="failed", error="Zadanie przerwane (restart procesu roboczego).", finished_at=utcnow()
            )
        )
        return (wznowione.rowcount or 0) + (przerwane.rowcount or 0)


async def zwolnij_sesje_bez_kredytow(settings: Settings, database: Database) -> int:
    """Kasuje stan pracy rozmów zatrzymanych z braku kredytów, gdy konta nie doładowano.

    Zatrzymana rozmowa czeka ``sesja_po_kredytach_h`` godzin: doładowanie i nowa wiadomość
    wznawiają pracę z pełnym kontekstem. Potem znika zapis sesji CLI; rozmowa, wiadomości
    i pliki zostają, a kolejna praca zaczyna się od streszczenia rozmowy. Zwraca liczbę
    rozmów, którym skasowano zapis.
    """
    granica = utcnow() - timedelta(hours=settings.sesja_po_kredytach_h)
    async with database.session() as session:
        zatrzymane = (
            await session.execute(
                select(Run.id, Run.conversation_id, Run.finished_at).where(
                    Run.powod_konca == "kredyty", Run.finished_at < granica
                )
            )
        ).all()
    skasowane = 0
    for run_id, conversation_id, finished_at in zatrzymane:
        async with database.session() as session:
            rozmowa = await session.get(Conversation, conversation_id)
            kontynuowana = await session.scalar(
                select(Run.id)
                .where(Run.conversation_id == conversation_id, Run.created_at > finished_at)
                .limit(1)
            )
        wynik = "kredyty_doladowane"
        if rozmowa is not None and kontynuowana is None:
            konto = await konto_rozliczeniowe(database, rozmowa.owner_id)
            if (await kredyty.stan(database, konto)).saldo < kredyty.PROG_ZLECENIA:
                if rozmowa.claude_session_id:
                    usun_zapis_sesji(settings.claude_profile_dir, rozmowa.claude_session_id)
                wynik = "kredyty_sesja_usunieta"
                skasowane += 1
        async with database.session() as session:
            await session.execute(update(Run).where(Run.id == run_id).values(powod_konca=wynik))
    return skasowane


class Worker:
    """Pętla pobierania zadań z ograniczeniem liczby równoległych przebiegów."""

    def __init__(self, settings: Settings, database: Database | None = None) -> None:
        self._settings = settings
        self._database = database or Database(settings.database_url)
        self._events = EventBus(settings.redis_url)
        self._runner = AgentRunner(settings, self._database, self._events)
        self._worker_id = f"{socket.gethostname()}:{os.getpid()}"
        self._concurrency = max(1, settings.worker_concurrency)
        self._slots = asyncio.Semaphore(self._concurrency)
        self._stopping = asyncio.Event()
        self._tasks: set[asyncio.Task[None]] = set()
        # Skrzynki w domenie Nexusa: bez ustawień serwera poczty ``krok`` nic nie robi.
        self._skrzynki = PracaSkrzynek(settings, self._database)

    @property
    def active(self) -> int:
        """Liczba trwających przebiegów."""
        return len(self._tasks)

    def stop(self) -> None:
        """Kończy pobieranie nowych zadań (bieżące są dokańczane w czasie ``worker_stop_grace_s``)."""
        self._stopping.set()

    async def run(self) -> None:
        """Główna pętla procesu roboczego."""
        await self._database.create_schema()
        # Sprawdzenie bwrap i lista sekretów łańcucha w tle, zanim ruszą przebiegi (też wznowione).
        asyncio.get_running_loop().run_in_executor(None, piaskownica.przygotuj)
        recovered = await recover_stale_runs(
            self._database, self._worker_id, self._settings.run_resume_max
        )
        if recovered:
            logger.warning(
                "Zadania przerwane awarią procesu roboczego: %d (wznowione albo zamknięte).", recovered
            )
        logger.info(
            "Proces roboczy %s gotowy (CLI: %s, model: %s, równoległe przebiegi: %d, narzędzia: %d: %s)",
            self._worker_id,
            self._settings.claude_bin,
            self._settings.claude_model,
            self._concurrency,
            len(registry.agent_names()),
            ", ".join(registry.agent_names()),
        )
        last_recover = time.monotonic()
        poczta = asyncio.create_task(self._petla_poczty())
        petle = petle_produkcyjne(self._settings)
        if PETLE_PRODUKCYJNE and not petle:
            logger.info(
                "Pętle tylko dla produkcji wyłączone (NEXUS_PETLE_PRODUKCYJNE nie jest ustawione): %s",
                ", ".join(petla.nazwa for petla in PETLE_PRODUKCYJNE),
            )
        produkcyjne = [asyncio.create_task(self._petla_produkcyjna(petla)) for petla in petle]
        ostatnie_sprzatanie = 0.0
        sprzatanie: asyncio.Task[None] | None = None
        ostatnie_skrzynki = 0.0
        skrzynki: asyncio.Task[None] | None = None
        ostatnie_incognito = 0.0
        sprzatanie_incognito: asyncio.Task[None] | None = None
        # Powiadomienie o nowym zadaniu (Redis) budzi pętlę od razu; baza jest i tak
        # odpytywana co POLL_SECONDS (zadania z innych źródeł, brak Redisa).
        async with self._events.listener(QUEUE_CHANNEL) as wait:
            while not self._stopping.is_set():
                if time.monotonic() - last_recover >= RECOVER_EVERY_SECONDS:
                    # Zadania innych (zatrzymanych awaryjnie) procesów roboczych blokowałyby rozmowy.
                    last_recover = time.monotonic()
                    try:
                        recovered = await recover_stale_runs(
                            self._database, self._worker_id, self._settings.run_resume_max
                        )
                        if recovered:
                            logger.warning(
                                "Zadania przerwane awarią procesu roboczego: %d (wznowione albo zamknięte).",
                                recovered,
                            )
                    except Exception:  # noqa: BLE001
                        logger.exception("Błąd odzyskiwania przerwanych zadań")
                # Sprzątanie idzie obok kolejki: pierwsze po wdrożeniu obejmuje dziesiątki kont
                # i każde pyta chmurę, a zadania agenta nie mogą w tym czasie stać.
                if (
                    time.monotonic() - ostatnie_sprzatanie >= SPRZATANIE_GOSCI_CO_SEKUND
                    and (sprzatanie is None or sprzatanie.done())
                ):
                    ostatnie_sprzatanie = time.monotonic()
                    sprzatanie = asyncio.create_task(self._sprzataj_konta_probne())
                if time.monotonic() - ostatnie_skrzynki >= PRACA_CO_SEKUND and (
                    skrzynki is None or skrzynki.done()
                ):
                    ostatnie_skrzynki = time.monotonic()
                    skrzynki = asyncio.create_task(self._praca_skrzynek())
                if time.monotonic() - ostatnie_incognito >= SPRZATANIE_INCOGNITO_CO_SEKUND and (
                    sprzatanie_incognito is None or sprzatanie_incognito.done()
                ):
                    ostatnie_incognito = time.monotonic()
                    sprzatanie_incognito = asyncio.create_task(self._sprzataj_incognito())
                if not await self._acquire_slot():
                    continue
                run_id = None
                try:
                    run_id = await claim_next(self._database, self._worker_id)
                except Exception:  # noqa: BLE001 - chwilowa niedostępność bazy nie zatrzymuje procesu
                    logger.exception("Błąd pobierania zadania z kolejki")
                if run_id is None:
                    self._slots.release()
                    await wait(POLL_SECONDS)
                    continue
                task = asyncio.create_task(self._execute(run_id))
                self._tasks.add(task)
                task.add_done_callback(self._tasks.discard)
        # Wysyłka poczty kończy bieżącą wiadomość (reszta paczki wraca do kolejki) — przerwana
        # w połowie wyszłaby drugi raz po odzyskaniu zawieszonych wierszy.
        with contextlib.suppress(TimeoutError, asyncio.CancelledError):
            await asyncio.wait_for(poczta, max(1, self._settings.worker_stop_grace_s))
        # Pętla produkcyjna kończy bieżący krok tak jak poczta: przerwana w połowie zostawiłaby
        # wpis w stanie przejściowym, który i tak wróci przy następnym przebiegu.
        for zadanie in produkcyjne:
            with contextlib.suppress(TimeoutError, asyncio.CancelledError):
                await asyncio.wait_for(zadanie, max(1, self._settings.worker_stop_grace_s))
        # Sprzątanie przerwane w połowie wraca przy następnym starcie — nic nie ginie, a baza
        # nie może zostać zamknięta pod pracującym zadaniem.
        for zadanie in (sprzatanie, skrzynki, sprzatanie_incognito):
            if zadanie is not None and not zadanie.done():
                zadanie.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await zadanie
        await self._drain()
        await self._events.close()
        await self._database.close()

    async def _sprzataj_konta_probne(self) -> None:
        try:
            await usun_wygasle_konta_probne(self._settings, self._database)
            usuniete = await sprzataj_przeterminowane(self._database)
            if any(usuniete.values()):
                logger.info("Sprzątanie przeterminowanych wpisów: %s", usuniete)
        except Exception:  # noqa: BLE001 - sprzątanie nie może zatrzymać procesu roboczego
            logger.exception("Błąd sprzątania wygasłych kont próbnych")
        try:
            ponowione = await nexus_one_sync.ponow_oczekujace(self._settings, self._database)
            if ponowione["wykonane"]:
                logger.info("Usuwanie danych synchronizacji Nexus One: %s", ponowione)
        except Exception:  # noqa: BLE001 - sprzątanie nie może zatrzymać procesu roboczego
            logger.exception("Błąd ponawiania usunięć danych synchronizacji Nexus One")
        try:
            hasla = await oidc_chmura.cofnij_oznaczone(self._settings, self._database)
            if any(hasla.values()):
                logger.info("Hasła aplikacji chmury Nexus One: %s", hasla)
        except Exception:  # noqa: BLE001 - sprzątanie nie może zatrzymać procesu roboczego
            logger.exception("Błąd usuwania haseł aplikacji chmury Nexus One")
        try:
            skasowane = await zwolnij_sesje_bez_kredytow(self._settings, self._database)
            if skasowane:
                logger.info("Skasowano stan pracy %d rozmów bez doładowania kredytów", skasowane)
        except Exception:  # noqa: BLE001 - sprzątanie nie może zatrzymać procesu roboczego
            logger.exception("Błąd kasowania stanu pracy rozmów bez kredytów")

    async def _sprzataj_incognito(self) -> None:
        try:
            usuniete = await incognito.sprzataj_bezczynne(self._settings, self._database)
            if usuniete:
                logger.info("Usunięto bezczynne rozmowy incognito: %d", usuniete)
        except Exception:  # noqa: BLE001 - sprzątanie nie może zatrzymać procesu roboczego
            logger.exception("Błąd sprzątania rozmów incognito")

    async def _petla_poczty(self) -> None:
        while not self._stopping.is_set():
            try:
                wynik = await kolejka_poczty.wyslij_oczekujace(
                    self._settings, self._database, zatrzymaj=self._stopping
                )
                if wynik:
                    logger.info("Kolejka poczty: %s", wynik)
            except Exception:  # noqa: BLE001 - awaria poczty nie może zatrzymać procesu roboczego
                logger.exception("Błąd wysyłki kolejki poczty")
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._stopping.wait(), KOLEJKA_POCZTY_CO_SEKUND)

    async def _petla_produkcyjna(self, petla: PetlaProdukcyjna) -> None:
        logger.info("Pętla tylko dla produkcji: %s (co %.0f s)", petla.nazwa, petla.co_sekund)
        while not self._stopping.is_set():
            try:
                await petla.krok(self._settings, self._database)
            except Exception:  # noqa: BLE001 - błąd pętli nie może zatrzymać procesu roboczego
                logger.exception("Błąd pętli „%s”", petla.nazwa)
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._stopping.wait(), petla.co_sekund)

    async def _praca_skrzynek(self) -> None:
        try:
            await self._skrzynki.krok()
        except Exception:  # noqa: BLE001 - uzgodnienie skrzynek nie może zatrzymać procesu roboczego
            logger.exception("Błąd uzgodnienia skrzynek pocztowych")

    async def _acquire_slot(self) -> bool:
        """Czeka na wolne miejsce; ``False``, gdy w międzyczasie zażądano zatrzymania."""
        acquire = asyncio.create_task(self._slots.acquire())
        stopping = asyncio.create_task(self._stopping.wait())
        done, _ = await asyncio.wait({acquire, stopping}, return_when=asyncio.FIRST_COMPLETED)
        stopping.cancel()
        if acquire in done:
            if self._stopping.is_set():
                self._slots.release()
                return False
            return True
        acquire.cancel()
        return False

    async def _drain(self) -> None:
        """Dokańcza bieżące przebiegi; po czasie ``worker_stop_grace_s`` przerywa pozostałe."""
        if not self._tasks:
            return
        logger.info("Oczekiwanie na zakończenie %d zadań…", len(self._tasks))
        _, pending = await asyncio.wait(set(self._tasks), timeout=max(0, self._settings.worker_stop_grace_s))
        if pending:
            logger.warning("Przerywanie %d niezakończonych zadań.", len(pending))
            self._runner.interrupt_all()
            await asyncio.gather(*pending, return_exceptions=True)

    async def _execute(self, run_id: uuid.UUID) -> None:
        try:
            logger.info("Start przebiegu %s (trwające: %d/%d)", run_id, len(self._tasks), self._concurrency)
            await self._runner.execute(run_id)
        finally:
            self._slots.release()


async def main() -> None:
    """Uruchamia proces roboczy z obsługą sygnałów zakończenia."""
    settings = get_settings()
    configure_logging(settings.logi_dir, "worker")
    worker = Worker(settings)
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(signum, worker.stop)
        except NotImplementedError:
            pass
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
